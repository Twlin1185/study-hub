"""OpenAPI 계약 스냅숏 테스트 [S77 · V3-13] — DB 불필요(앱 import만).

스냅숏(`frontend/openapi.json`)이 현 앱과 일치하는지, JSON 라우트가 response_model을 선언했는지,
세션 응답 스키마에 정답·해설 필드가 없는지(불변 규칙 1) 고정한다.
"""
import json
import re
from pathlib import Path

from fastapi.routing import APIRoute

from main import app
from openapi_export import SNAPSHOT_PATH, canonical_openapi

REGEN_HELP = (
    "스냅숏이 낡았다. 재생성: `python backend/scripts/dump_openapi.py` (임베디드: "
    "`python-embed\\python.exe backend\\scripts\\dump_openapi.py`) → `cd frontend && npm run gen:api`"
)

# response_model 없이 파일·CSV를 직접 반환하는 라우트 — (METHOD, 전체 경로). 함수 이름은 중복될 수 있다(get_status ×2)
ALLOWED_DIRECT_RESPONSE = {
    ("GET", "/api/stats/export"),
    ("GET", "/api/import/preview/{preview_id}/json"),
}
# response_model은 일부러 없고(직렬화 경로 불변) `responses={200: {"model": ...}}`로 스키마만 문서화한 라우트
DOCUMENTED_VIA_RESPONSES = {("GET", "/api/categories/tree")}

SESSION_ROUTES = (("/api/quiz/session", "post"), ("/api/exam/session", "post"))
# test_core_api_smoke의 FORBIDDEN_KEYS·FORBIDDEN_PREFIXES와 같은 규칙(이 앱의 정답 필드 이름은 `answer`)
FORBIDDEN_KEYS = {"answer", "explanation", "explanation_extra"}
FORBIDDEN_PREFIXES = ("answer", "explanation")


def _forbidden(keys):
    return {k for k in keys if k in FORBIDDEN_KEYS or k.startswith(FORBIDDEN_PREFIXES)}


def _api_routes(routes):
    """app.routes를 펼쳐 APIRoute를 모은다 — FastAPI 0.139는 include_router를 _IncludedRouter로 지연 감싼다."""
    for route in routes:
        inner = getattr(route, "original_router", None)
        if inner is not None:
            yield from _api_routes(inner.routes)
        elif isinstance(route, APIRoute):
            yield route


def _route_pairs(route):
    return {(m, route.path) for m in route.methods if m != "HEAD"}


def _snapshot_text():
    return SNAPSHOT_PATH.read_bytes().decode("utf-8").replace("\r\n", "\n")


def test_s77_openapi_snapshot_is_current():
    assert canonical_openapi(app) == _snapshot_text(), REGEN_HELP


def test_s77_json_routes_declare_response_model():
    routes = [r for r in _api_routes(app.routes) if r.include_in_schema]
    assert len(routes) > 100  # 펼치기가 실제로 라우터 안까지 내려갔는지
    pairs = set().union(*(_route_pairs(r) for r in routes))
    allowed = ALLOWED_DIRECT_RESPONSE | DOCUMENTED_VIA_RESPONSES
    missing = allowed - pairs
    assert not missing, f"허용 목록이 낡았다(라우트 없음): {sorted(missing)}"
    bad = [
        f"{sorted(r.methods)} {r.path} ({r.endpoint.__name__})"
        for r in routes
        if r.response_model is None and r.status_code != 204 and not (_route_pairs(r) <= allowed)
    ]
    assert not bad, f"response_model 미선언 라우트: {bad}"
    spec = json.loads(_snapshot_text())
    for method, path in DOCUMENTED_VIA_RESPONSES:
        schema = spec["paths"][path][method.lower()]["responses"]["200"]["content"]["application/json"]["schema"]
        assert schema, f"{method} {path}: 200 응답 스키마가 스냅숏에 없다"


def _collect_schema_property_names(spec, root):
    """root 스키마에서 $ref를 재귀 추적해 (방문 스키마 이름 집합, properties 키 집합)을 반환."""
    schemas = spec["components"]["schemas"]
    seen: set[str] = set()
    keys: set[str] = set()

    def visit(node):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                name = ref.rsplit("/", 1)[-1]
                if name not in seen:
                    seen.add(name)
                    visit(schemas[name])
            props = node.get("properties")
            if isinstance(props, dict):
                keys.update(props.keys())
            for key, value in node.items():
                if key != "properties":
                    visit(value)
            if isinstance(props, dict):
                for value in props.values():
                    visit(value)
        elif isinstance(node, list):
            for item in node:
                visit(item)

    visit(root)
    return seen, keys


def test_s77_session_schemas_have_no_answer_fields():
    spec = json.loads(_snapshot_text())
    for path, method in SESSION_ROUTES:
        op = spec["paths"][path][method]
        schema = op["responses"]["200"]["content"]["application/json"]["schema"]
        seen, keys = _collect_schema_property_names(spec, schema)
        assert len(seen) > 1, f"{path}: 문항 스키마까지 추적되지 않음(공허 통과 방지)"
        leaked = _forbidden(keys)
        assert not leaked, f"{path} 응답 스키마에 정답·해설 필드: {sorted(leaked)}"


def _doc_key_paths(node, path=""):
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("description", "summary") and not isinstance(value, (dict, list)):
                found.append(f"{path}/{key}")
            elif key == "properties" and isinstance(value, dict):
                for name, sub in value.items():  # 맵 키는 필드 이름 — 값만 검사
                    found += _doc_key_paths(sub, f"{path}/properties/{name}")
            else:
                found += _doc_key_paths(value, f"{path}/{key}")
    elif isinstance(node, list):
        for i, item in enumerate(node):
            found += _doc_key_paths(item, f"{path}/{i}")
    return found


def test_s77_snapshot_has_no_doc_keys():
    spec = json.loads(_snapshot_text())
    assert _doc_key_paths(spec) == []
    before = json.dumps(app.openapi(), sort_keys=True)
    assert '"description"' in before  # 원본에는 주석 키가 있어야 한다
    canonical_openapi(app)
    assert json.dumps(app.openapi(), sort_keys=True) == before  # deep copy — 원본 캐시 오염 0


# --- T-2: 응답 전용 스키마는 모든 속성이 항상 직렬화된다는 전제 고정 -------------------------
SERIALIZATION_OPTION_ALLOWLIST = {
    ("GET", "/api/documents/batch"),  # response_model_exclude (documents.py)
    ("GET", "/api/srs/summary"),  # exclude_none (srs.py)
    ("GET", "/api/stats/heatmap"),  # exclude_none (stats.py)
}
PREMISE_MSG = "응답 전용 필수화 전제(§2 C) 변경 — 허용 목록·`types.ts` ⓕ overlay를 같은 PR에서 갱신"

_SCHEMA_BANNED = re.compile(r"exclude\s*=\s*True|model_serializer|field_serializer|exclude_if")
_RESPONSE_CTOR = re.compile(
    r"\b(JSONResponse|ORJSONResponse|StreamingResponse|FileResponse|PlainTextResponse|HTMLResponse|Response)\s*\("
)
# 라우터가 Response 계열을 직접 만드는 현행 2곳 — (파일 이름, 생성자)
ALLOWED_DIRECT_CTORS = {("stats.py", "Response"), ("imports.py", "FileResponse")}


def _code_lines(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("#", "import ", "from ")):
            continue
        yield line


def _direct_response_hits(root):
    hits = set()
    for path in root.rglob("*.py"):
        for line in _code_lines(path):
            for m in _RESPONSE_CTOR.finditer(line):
                hits.add((path.name, m.group(1)))
    return hits


def test_s77_response_fields_always_serialized():
    routes = [r for r in _api_routes(app.routes) if r.include_in_schema]
    found = set()
    for r in routes:
        if (
            r.response_model_include
            or r.response_model_exclude
            or r.response_model_exclude_unset
            or r.response_model_exclude_defaults
            or r.response_model_exclude_none
        ):
            found |= _route_pairs(r)
    assert found == SERIALIZATION_OPTION_ALLOWLIST, PREMISE_MSG
    assert SERIALIZATION_OPTION_ALLOWLIST <= set().union(*(_route_pairs(r) for r in routes)), PREMISE_MSG

    backend = Path(__file__).resolve().parent.parent
    for path in (backend / "schemas").rglob("*.py"):
        for line in _code_lines(path):
            assert not _SCHEMA_BANNED.search(line), f"{path.name}: {line.strip()} — {PREMISE_MSG}"
    assert _direct_response_hits(backend / "routers") == ALLOWED_DIRECT_CTORS, PREMISE_MSG
