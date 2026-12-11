"""stage-58 보안 신뢰 경계 회귀 (FB-37) — 경로 id 가드 · Host/Origin 미들웨어 · 업로드 상한 ·
claude CLI 인자. LLM 0 · 실 study.db/improve/backups 무접촉(임시 디렉터리 monkeypatch)."""
from __future__ import annotations

import socket
import sqlite3

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import database
import main
from database import Base, get_db
from exceptions import NotFoundError
from services import backup_service, improve_service, split_service, upload_service
from services import claude_cli_adapter, fetch_source

client = TestClient(main.app)


class _EngineStub:
    def dispose(self) -> None:
        pass

_BAD_IDS = [
    "..%5C..%5Cx",
    "%2E%2E%2Fx",
    "C:%5CWindows%5Cwin",
    "..",
    "a.b",
]


def _routable(bad: str) -> bool:
    """HTTP 계층에서 라우트 세그먼트까지 도달하는 id만(`%2F`·`..`은 URL 정규화/라우팅에서 이미
    걸러짐 — 서비스 계층 가드는 직접 호출로 검증)."""
    return "%2F" not in bad.upper() and bad != ".."


# ---------------------------------------------------------------------------
# ⓐ 경로 탈출 — 전 지점 404 + 대상 디렉터리 밖 파일 무접촉
# ---------------------------------------------------------------------------
@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    cases = tmp_path / "improve" / "cases"
    proposals = tmp_path / "improve" / "proposals"
    cases.mkdir(parents=True)
    proposals.mkdir(parents=True)
    monkeypatch.setattr(improve_service, "CASES_DIR", cases)
    monkeypatch.setattr(improve_service, "PROPOSALS_DIR", proposals)
    backups = tmp_path / "backups"
    backups.mkdir()
    monkeypatch.setattr(backup_service, "BACKUPS_DIR", backups)
    # 가드가 회귀해 복원이 끝까지 진행되더라도 실 study.db·sources/를 건드리지 않게 복원 대상
    # 전부를 임시 경로로 돌린다(검토 중요 1 — "실 데이터 무접촉"이 가드 정상일 때만 성립하던 문제).
    sandbox_db = tmp_path / "study.db"
    conn = sqlite3.connect(str(sandbox_db))
    conn.execute("CREATE TABLE t (v TEXT)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(backup_service, "DB_PATH", sandbox_db)
    monkeypatch.setattr(backup_service, "SOURCES_DIR", tmp_path / "sources")
    monkeypatch.setattr(database, "engine", _EngineStub())
    split_dir = tmp_path / "split"
    split_dir.mkdir()
    monkeypatch.setattr(split_service, "SPLIT_DIR", split_dir)
    # 대상 디렉터리 밖 파일들(탈출 시 읽히거나 지워질 수 있는 것)
    outside = {
        tmp_path / "improve" / "x.json": '{"case_id": "x"}',
        tmp_path / "x.json": '{"split_id": "x"}',
        tmp_path / "x.db": "db",
    }
    for path, text in outside.items():
        path.write_text(text, encoding="utf-8")
    yield tmp_path
    for path, text in outside.items():
        assert path.exists() and path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("bad", _BAD_IDS)
def test_improve_case_and_proposal_paths_reject_bad_ids(sandbox, bad):
    from urllib.parse import unquote

    raw = unquote(bad)
    for fn in (
        improve_service._case_path,
        improve_service._case_output_path,
        improve_service._proposal_path,
    ):
        with pytest.raises(NotFoundError):
            fn(raw)
    if _routable(bad):
        assert client.get(f"/api/improve/cases/{bad}").status_code == 404
        assert client.delete(f"/api/improve/cases/{bad}").status_code == 404
        assert client.get(f"/api/improve/proposals/{bad}").status_code == 404


def test_improve_require_case_bad_id_stays_422(sandbox):
    """본문 `case_ids` 경로(gen·regression prepare)는 형식 불일치도 부재와 같은 422(§4.22 ②)."""
    from exceptions import ValidationAppError

    with pytest.raises(ValidationAppError):
        improve_service._require_case("../x")


def test_improve_valid_ids_still_resolve(sandbox):
    assert improve_service._case_path("fc_abc123").name == "fc_abc123.json"
    assert improve_service._proposal_path("pr_abc123").name == "pr_abc123.json"


@pytest.mark.parametrize("bad", _BAD_IDS)
def test_backup_restore_rejects_bad_ids(sandbox, bad):
    from urllib.parse import unquote

    with pytest.raises(NotFoundError):
        backup_service.restore_backup(unquote(bad), "RESTORE")
    if _routable(bad):
        resp = client.post(f"/api/backups/{bad}/restore", json={"confirm": "RESTORE"})
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.parametrize("bad", _BAD_IDS)
def test_split_state_rejects_bad_ids(sandbox, bad):
    from urllib.parse import unquote

    assert split_service._load_state_from_disk(unquote(bad)) is None
    if _routable(bad):
        assert client.get(f"/api/import/split/{bad}").status_code == 404


# ---------------------------------------------------------------------------
# ⓑ~ⓓ Host / Origin 미들웨어
# ---------------------------------------------------------------------------
def _get(host: str):
    return client.get("/api/app-version", headers={"Host": host})


@pytest.mark.parametrize(
    "host",
    [
        "localhost:8000",
        "192.168.0.5:8000",
        "[::1]:8000",
        socket.gethostname(),
        socket.gethostname().upper() + ":8000",
        socket.gethostname() + ".local",
        "testserver",  # conftest의 STUDY_HUB_ALLOWED_HOSTS
    ],
)
def test_host_allowed(host):
    assert _get(host).status_code == 200


def test_host_rejected_evil_example():
    resp = _get("evil.example")
    assert resp.status_code == 403
    body = resp.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert body["detail"] == {"reason": "host_not_allowed"}


def test_host_env_extra_is_monkeypatchable(monkeypatch):
    assert _get("my-pc.lan").status_code == 403
    monkeypatch.setattr(main, "_EXTRA_ALLOWED_HOSTS", {"my-pc.lan"})
    assert _get("my-pc.lan:8000").status_code == 200


_RESTORE = "/api/backups/zz/restore"


def _post(origin: str | None, host: str = "localhost:8000"):
    headers = {"Host": host}
    if origin is not None:
        headers["Origin"] = origin
    return client.post(_RESTORE, json={"confirm": "nope"}, headers=headers)


@pytest.mark.parametrize("origin", ["http://evil.example", "http://localhost:5173", "null"])
def test_origin_mismatch_rejected(origin):
    resp = _post(origin)
    assert resp.status_code == 403
    assert resp.json()["error"]["detail"] == {"reason": "origin_mismatch"}


def test_origin_same_host_missing_and_get_pass():
    assert _post("http://localhost:8000").status_code == 422  # 확인 문구 오류 = 가드 통과
    assert _post("http://LOCALHOST:8000").status_code == 422
    assert _post(None).status_code == 422
    resp = client.get(
        "/api/app-version", headers={"Host": "localhost:8000", "Origin": "http://evil.example"}
    )
    assert resp.status_code == 200  # GET은 Origin 검사 0


# ---------------------------------------------------------------------------
# ⓔ 업로드 상한
# ---------------------------------------------------------------------------
@pytest.fixture()
def mem_db_override():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def _override():
        s = factory()
        try:
            yield s
        finally:
            s.close()

    main.app.dependency_overrides[get_db] = _override
    yield
    main.app.dependency_overrides.pop(get_db, None)
    engine.dispose()


@pytest.mark.parametrize("size", [150, 20_000])  # 150 = 스트리밍 차단 · 20000 = Content-Length 1차 차단
def test_upload_limit_three_routes(monkeypatch, mem_db_override, size):
    monkeypatch.setattr(fetch_source, "MAX_DOWNLOAD_BYTES", 100)
    data = b"a" * size

    for url in ("/api/convert", "/api/import/split"):
        resp = client.post(url, files={"file": ("big.txt", data, "text/plain")})
        assert resp.status_code == 422, url
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        assert err["detail"]["reason"] == "upload_too_large"

    resp = client.post("/api/import/preview", files={"file": ("big.json", data, "application/json")})
    assert resp.status_code == 422
    assert resp.json()["error"]["detail"]["reason"] == "upload_too_large"

    resp = client.post(
        "/api/import/answer-key",
        files={"file": ("k.txt", data, "text/plain")},
        data={"category_id": "1"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["detail"]["reason"] == "upload_too_large"


def test_upload_helpers_under_limit_pass():
    mini = FastAPI()

    @mini.post("/form")
    async def form_route(request: Request):
        form = await upload_service.parse_form_limited(request, 100)
        return {"n": len(await form["file"].read()), "k": form.get("k")}

    @mini.post("/up")
    async def up_route(request: Request):
        form = await request.form()
        data = await upload_service.read_upload_limited(form["file"], 100)
        return {"n": len(data)}

    mc = TestClient(mini)
    ok = mc.post("/form", files={"file": ("a.txt", b"x" * 100, "text/plain")}, data={"k": "v"})
    assert ok.status_code == 200 and ok.json() == {"n": 100, "k": "v"}
    assert mc.post("/up", files={"file": ("a.txt", b"x" * 100, "text/plain")}).json() == {"n": 100}


def test_read_upload_limited_without_size_reads_chunks():
    class _Fake:
        size = None

        def __init__(self, n: int) -> None:
            self._left = n

        async def read(self, n: int = -1) -> bytes:
            take = self._left if n < 0 else min(n, self._left)
            self._left -= take
            return b"x" * take

    import asyncio

    assert len(asyncio.run(upload_service.read_upload_limited(_Fake(50), 100))) == 50
    with pytest.raises(Exception) as ei:
        asyncio.run(upload_service.read_upload_limited(_Fake(101), 100))
    assert getattr(ei.value, "detail", {}).get("reason") == "upload_too_large"


# ---------------------------------------------------------------------------
# ⓕ claude CLI 인자
# ---------------------------------------------------------------------------
def test_claude_cli_args_read_only_and_no_bypass():
    args = claude_cli_adapter.stream_args("claude.exe", None)
    assert args[0] == "claude.exe"
    assert "bypassPermissions" not in args
    assert "--permission-mode" not in args
    assert args[args.index("--tools") + 1] == "Read"
    assert args[args.index("--allowedTools") + 1] == "Read"
    assert "--strict-mcp-config" in args and "--mcp-config" not in args
    assert "--model" not in args


def test_claude_cli_args_model_branch():
    args = claude_cli_adapter.stream_args("claude.exe", "opus")
    assert args[-2:] == ["--model", "opus"]


# ---------------------------------------------------------------------------
# ⓕ' 진단 ping 인자 (stage-67 B-6 · FB-40 ⓑ · R49 ①) — 실행기와 같은 도구 제한
# ---------------------------------------------------------------------------
def test_ping_args_read_only_and_no_bypass():
    from services import claude_cli_adapter

    args = claude_cli_adapter.ping_args("claude.exe")
    assert args[0] == "claude.exe"
    assert args[args.index("--tools") + 1] == "Read"
    assert args[args.index("--allowedTools") + 1] == "Read"
    assert "--strict-mcp-config" in args
    assert "bypassPermissions" not in args
    assert "--permission-mode" not in args
    assert "--mcp-config" not in args


def test_ping_args_positional_ping_precedes_variadic_tools():
    from services import claude_cli_adapter

    args = claude_cli_adapter.ping_args("claude.exe")
    assert args.index("ping") < args.index("--tools")


def test_check_claude_cli_login_passes_ping_args_to_subprocess(monkeypatch):
    from services import claude_cli_adapter, llm_engine_service

    captured: dict = {}

    class _Proc:
        returncode = 0
        stdout = '{"is_error": false, "result": "pong"}'
        stderr = ""

    def _fake_run(args, **kwargs):
        captured["args"] = args
        return _Proc()

    monkeypatch.setattr(claude_cli_adapter, "find_executable", lambda: "claude-fake.exe")
    monkeypatch.setattr(llm_engine_service.subprocess, "run", _fake_run)

    assert llm_engine_service._check_claude_cli_login() == (True, None)
    assert captured["args"] == claude_cli_adapter.ping_args("claude-fake.exe")


def test_stream_and_ping_args_share_tool_restriction_constant():
    from services import claude_cli_adapter

    restriction = list(claude_cli_adapter.TOOL_RESTRICTION_ARGS)

    def _contains_run(args: list) -> bool:
        n = len(restriction)
        return any(args[i : i + n] == restriction for i in range(len(args) - n + 1))

    assert _contains_run(claude_cli_adapter.stream_args("claude.exe", None))
    assert _contains_run(claude_cli_adapter.ping_args("claude.exe"))


# ---------------------------------------------------------------------------
# [S74] 본문 해석 실패 = 422 bad_body · urlencoded 64KB 상한
# ---------------------------------------------------------------------------
_BROKEN_MULTIPART = {"content-type": "multipart/form-data; boundary=XX"}


@pytest.mark.parametrize(
    "url", ["/api/import/preview", "/api/import/answer-key", "/api/convert", "/api/import/split"]
)
def test_s74_broken_multipart_is_422_bad_body(mem_db_override, url):
    resp = client.post(url, content=b"this is not multipart at all", headers=_BROKEN_MULTIPART)
    assert resp.status_code == 422, (url, resp.text)
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["detail"] == {"reason": "bad_body"}
    assert "전송 형식 오류" in err["message"]


def test_s76_image_upload_missing_boundary_is_422_bad_body(mem_db_override):
    # boundary 없는 multipart = starlette MultiPartException 경로 — [S76] 다른 입구와 같은 bad_body
    resp = client.post(
        "/api/uploads", content=b"x", headers={"content-type": "multipart/form-data"}
    )
    assert resp.status_code == 422, resp.text
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["detail"] == {"reason": "bad_body"}
    assert "전송 형식 오류" in err["message"]


# ---------------------------------------------------------------------------
# [S76] JSON 본문 해석 실패 · 이미지 업로드 깨진 multipart = 422 bad_body
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("url", ["/api/convert", "/api/import/split"])
@pytest.mark.parametrize("body", [b"{not json", b"", b'{"url": "\xff"}'], ids=["broken", "empty", "non_utf8"])
def test_s76_broken_json_is_422_bad_body(mem_db_override, url, body):
    resp = client.post(url, content=body, headers={"content-type": "application/json"})
    assert resp.status_code == 422, (url, resp.text)
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["detail"] == {"reason": "bad_body"}
    assert "전송 형식 오류" in err["message"]
    assert "Expecting" not in resp.text and "codec" not in resp.text


def test_s76_image_upload_broken_multipart_is_422_bad_body(mem_db_override):
    resp = client.post(
        "/api/uploads", content=b"this is not multipart at all", headers=_BROKEN_MULTIPART
    )
    assert resp.status_code == 422, resp.text
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["detail"] == {"reason": "bad_body"}
    assert "Expected boundary" not in resp.text


_URLENC = {"content-type": "application/x-www-form-urlencoded"}


def test_s74_urlencoded_over_64kb_rejected_with_content_length(mem_db_override):
    body = b"url=" + b"a" * (upload_service.MAX_FORM_BODY_BYTES + 1)
    resp = client.post("/api/convert", content=body, headers=_URLENC)
    assert resp.status_code == 422
    assert resp.json()["error"]["detail"] == {"reason": "body_too_large"}


def test_s74_urlencoded_over_64kb_rejected_when_chunked(mem_db_override):
    def gen():
        yield b"url="
        for _ in range(3):
            yield b"a" * (30 * 1024)

    resp = client.post("/api/convert", content=gen(), headers=_URLENC)
    assert resp.status_code == 422, resp.text
    assert resp.json()["error"]["detail"] == {"reason": "body_too_large"}


def test_s74_urlencoded_under_limit_still_parses(mem_db_override):
    # 파싱 통과 확인 — engine이 잘못된 값이라 잡 시작 전 422(engine 문구)로 끝난다(다운로드 0).
    resp = client.post(
        "/api/convert", content=b"url=https%3A%2F%2Fexample.com%2Fa&engine=bogus", headers=_URLENC
    )
    assert resp.status_code == 422
    err = resp.json()["error"]
    assert "engine" in err["message"]
    assert (err["detail"] or {}).get("reason") != "body_too_large"

    mini = FastAPI()

    @mini.post("/form")
    async def _form(request: Request):
        form = await upload_service.parse_form_limited(request, 100)
        return {"url": form.get("url")}

    r = TestClient(mini).post("/form", content=b"url=" + b"a" * 60_000, headers=_URLENC)
    assert r.status_code == 200 and len(r.json()["url"]) == 60_000
