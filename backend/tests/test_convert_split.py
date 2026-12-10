"""stage-71 V-2(PR-H) — 동승 정비의 **새 동작** 테스트(기존 테스트 파일 수정 0 — 추가만).

- FB-56 ⓐ(의도된 변경 ①): fetch 파일 모드에서 형식 판별이 예외를 내도 그 잡의 임시 파일이 잡 종료 때 지워진다 ·
  실패 수집이 받는 원본(`tmp_path`)은 종전 그대로(없음) · 성공 경로의 파일도 0.
- FB-40 ⓒ(의도된 변경 ②): preview id 검증이 문자열 전체 일치(`fullmatch`) — 끝에 개행이 붙은 id는 무효. HTTP 응답은 종전에도
  "없는 id"와 같은 404 `NOT_FOUND`(무변 — 바뀐 것은 검증 함수의 반환값과 `save()`의 경고 로그 소멸).
- FB-55 ⓔ: 원본 출처 블록 머리 상수 1곳.
- 단계 ⑤: `_safe_name` 통합 — 정의는 `storage_paths` 1곳.

실 LLM·네트워크·서버 구동 0 — 가짜 어댑터·가짜 LLM 호출 · 격리 디렉터리(conftest 자동 격리 + `sources/` 패치).
"""
from __future__ import annotations

import inspect
import logging

import pytest

from services import (
    import_service,
    improve_service,
    job_runner,
    llm_runner,
    preview_store,
    storage_paths,
)
from services.fetchers import registry as fetch_registry
from services.fetchers.base import Adapter, FetchedFile
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting
from services.jobs import explain as explain_job
from services.jobs import regenerate as regenerate_job


# ===========================================================================
# FB-56 ⓐ — fetch 파일 모드 임시 파일 누수
# ===========================================================================
class _FileAdapter(Adapter):
    id = "fake"
    name = "fake"

    def __init__(self, fetched: FetchedFile) -> None:
        self._fetched = fetched

    def is_available(self, client):
        return True, None

    def fetch_exam(self, cert_ref, exam_ref, client, on_activity=None):
        return self._fetched


class _FakePreview:
    preview_id = "imp_fake_h"


@pytest.fixture()
def fetch_env(monkeypatch, tmp_path):
    monkeypatch.setattr(import_service, "SOURCES_DIR", tmp_path / "sources")  # 판별 거부 시 원본 보존이 실 sources/를 건드리지 않게
    monkeypatch.setattr(fetch_registry, "new_client", lambda on_activity=None: object())
    captured: list = []

    def subscriber(event, snap):
        captured.append((event, dict(snap)))

    job_runner.on_event(subscriber)
    job_runner.reset_registry()
    yield captured
    job_runner._SUBSCRIBERS.remove(subscriber)
    job_runner.reset_registry()


def _run_fetch(monkeypatch, fetched: FetchedFile, job_id: str) -> dict:
    adapter = _FileAdapter(fetched)
    monkeypatch.setattr(fetch_registry, "get_adapter", lambda aid: adapter)
    job = jobs_base._new_job_base("fetch", resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
    job.update(
        {"_adapter_id": "fake", "_cert_ref": "c", "_exam_ref": "e", "_timeout": 5, "_fetch_source_url": None,
         "_exam_key_override": None}
    )
    assert job_runner.restore_record(job_id, job)  # 레지스트리 등록(큐 투입 0)
    job_runner.process_job(job_id)  # 워커가 하는 일을 이 스레드에서 1회(핸들러 → 종료 확정 → 임시 파일 정리)
    return job_runner.JOBS[job_id]


def _tmp_dir_files():
    return sorted(p.name for p in storage_paths.CONVERT_TMP_DIR.iterdir()) if storage_paths.CONVERT_TMP_DIR.exists() else []


def test_fetch_file_mode_detection_failure_leaves_no_tmp_file(monkeypatch, fetch_env):
    fetched = FetchedFile(filename="x.bin", data=b"\x00\x01\x02 not a document at all")
    job = _run_fetch(monkeypatch, fetched, "ftc_h_fail")
    assert job["status"] == "error"
    assert _tmp_dir_files() == []  # 종전 = 1개 잔류(다음 기동 청소까지)
    assert job["_tmp_path"] is None  # 기록 시점(판별 성공 뒤)은 그대로


def test_fetch_file_mode_detection_failure_failure_collection_input_is_unchanged(monkeypatch, fetch_env):
    fetched = FetchedFile(filename="x.bin", data=b"\x00\x01\x02 not a document at all")
    _run_fetch(monkeypatch, fetched, "ftc_h_fail2")
    failed = [snap for event, snap in fetch_env if event == "failed"]
    assert len(failed) == 1
    assert not failed[0]["tmp_path"]  # 실패 수집이 받는 원본 = 종전 그대로(없음) — 정리 목록은 `_extra_tmp_paths`


def test_fetch_file_mode_failure_registers_the_file_in_the_cleanup_list_before_detection(monkeypatch, fetch_env):
    fetched = FetchedFile(filename="x.bin", data=b"\x00\x01\x02 not a document at all")
    job = _run_fetch(monkeypatch, fetched, "ftc_h_fail3")
    assert len(job["_extra_tmp_paths"]) == 1
    assert job["_extra_tmp_paths"][0].startswith(str(storage_paths.CONVERT_TMP_DIR))


def test_fetch_file_mode_success_path_also_leaves_no_tmp_file(monkeypatch, fetch_env):
    monkeypatch.setattr(llm_runner, "_run_llm_with_fallback", lambda job_id, job, build_prompt, **kw: '{"format_version": 1, "documents": []}')
    monkeypatch.setattr(import_service, "create_preview", lambda *a, **k: _FakePreview())
    fetched = FetchedFile(
        filename="a.txt", data="간단한 텍스트 원본".encode("utf-8"), content_type="text/plain",
        cert_name="테스트자격증", exam_key="2024-1", exam_label="2024년 1회", level_hint="필기",
    )
    job = _run_fetch(monkeypatch, fetched, "ftc_h_ok")
    assert job["status"] == "done" and job["result"] == {"result_preview_id": "imp_fake_h"}
    assert job["_tmp_path"]  # 성공 경로는 종전처럼 판별 뒤 기록
    assert job["_tmp_path"] not in job["_extra_tmp_paths"]  # [S75] FB-58 ⓓ — 판별 성공 시 정리 목록이 `_tmp_path`로 옮겨진다(중복 0)
    assert _tmp_dir_files() == []
    assert job_runner._PENDING_TMP == []  # 중복 삭제가 재시도 목록에 쌓이지 않는다


def test_fetch_file_mode_success_cleanup_callback_gets_each_path_once(monkeypatch, fetch_env):
    monkeypatch.setattr(llm_runner, "_run_llm_with_fallback", lambda job_id, job, build_prompt, **kw: '{"format_version": 1, "documents": []}')
    monkeypatch.setattr(import_service, "create_preview", lambda *a, **k: _FakePreview())
    original_cleanup = job_runner._CLEANUP
    received: list = []

    def recording_cleanup(paths):
        received.append(list(paths))
        return original_cleanup(paths)

    monkeypatch.setattr(job_runner, "_CLEANUP", recording_cleanup)
    fetched = FetchedFile(
        filename="a.txt", data="간단한 텍스트 원본".encode("utf-8"), content_type="text/plain",
        cert_name="테스트자격증", exam_key="2024-1", exam_label="2024년 1회", level_hint="필기",
    )
    job = _run_fetch(monkeypatch, fetched, "ftc_h_once")
    assert job["status"] == "done"
    tmp = job["_tmp_path"]
    assert tmp
    all_paths = [p for call in received for p in call]
    assert all_paths.count(tmp) == 1  # 임시 파일 경로가 정확히 1회
    for call in received:
        assert len(call) == len(set(call))
    assert _tmp_dir_files() == []


def test_cleanup_with_duplicate_paths_is_harmless(tmp_path):
    storage_paths.CONVERT_TMP_DIR.mkdir(parents=True, exist_ok=True)
    f = storage_paths.CONVERT_TMP_DIR / "zz_dup.bin"
    f.write_bytes(b"x")
    assert jobs_base._cleanup_job_tmp([str(f), str(f)]) == []
    assert not f.exists()


# ===========================================================================
# FB-40 ⓒ — preview id fullmatch
# ===========================================================================
@pytest.mark.parametrize("preview_id", ["pvabc123", "a", "A_b-9", "x" * 64])
def test_preview_id_valid_ids_still_pass(preview_id):
    assert preview_store.is_valid_preview_id(preview_id) is True


@pytest.mark.parametrize("preview_id", ["pvabc123\n", "pv\n\n", "\n", "", None, "x" * 65, "a/b", "a b", "../x", "pv\r\n"])
def test_preview_id_rejects_trailing_newline_and_malformed(preview_id):
    assert preview_store.is_valid_preview_id(preview_id) is False


def test_preview_id_with_trailing_newline_is_not_found_and_save_skips_without_warning(caplog):
    with caplog.at_level(logging.WARNING, logger=preview_store.__name__):
        assert preview_store.save("pvnl\n", b"{}", source_filename="b.json") is None
    assert "반입 JSON 보존 실패" not in caplog.text  # 종전 = 파일명에 개행을 만들다 OSError → 경고 로그
    assert preview_store.find("pvnl\n") is None


def test_trailing_newline_id_request_has_the_same_404_as_an_unknown_id(client):
    unknown = client.get("/api/import/preview/nopesuchid")
    newline = client.get("/api/import/preview/nopesuchid%0A")
    assert unknown.status_code == newline.status_code == 404
    assert unknown.json()["error"]["code"] == newline.json()["error"]["code"] == "NOT_FOUND"
    assert unknown.json()["error"]["message"] == newline.json()["error"]["message"]


# ===========================================================================
# FB-55 ⓔ — 원본 출처 블록 머리 상수 1곳
# ===========================================================================
def test_source_block_header_is_one_constant_used_by_both_builders():
    assert prompting.SOURCE_BLOCK_HEADER == "\n\n## 원본 출처\n"
    for module in (regenerate_job, explain_job):
        src = inspect.getsource(module)
        assert "prompting.SOURCE_BLOCK_HEADER" in src
        assert "## 원본 출처" not in src  # 리터럴은 `_prompting` 1곳뿐


# ===========================================================================
# 단계 ⑤ — `_safe_name` 통합(정의 1곳 = storage_paths)
# ===========================================================================
@pytest.mark.parametrize(
    "raw, expected",
    [
        ("a.pdf", "a.pdf"),
        ("../../etc/passwd", "passwd"),
        ("dir\\sub\\file.txt", "file.txt"),
        ("  spaced name.txt  ", "spaced name.txt"),
        ("", "source"),
        ("/", "source"),
        ("...", "..."),
    ],
)
def test_safe_name_single_definition_behaviour(raw, expected):
    assert storage_paths._safe_name(raw) == expected


def test_safe_name_is_defined_only_in_storage_paths():
    assert not hasattr(import_service, "_safe_name")
    assert not hasattr(improve_service, "_safe_name")
    assert hasattr(storage_paths, "_safe_name")
