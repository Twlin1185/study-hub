"""OpenAPI 계약 스냅숏 테스트 [S77 · V3-13] — DB 불필요(앱 import만).

스냅숏(`frontend/openapi.json`)이 현 앱과 일치하는지, JSON 라우트가 response_model을 선언했는지,
세션 응답 스키마에 정답·해설 필드가 없는지(불변 규칙 1) 고정한다.
"""
import json

from fastapi.routing import APIRoute

from main import app
from openapi_export import SNAPSHOT_PATH, canonical_openapi

REGEN_HELP = (
    "스냅숏이 낡았다. 재생성: `python backend/scripts/dump_openapi.py` (임베디드: "
    "`python-embed\\python.exe backend\\scripts\\dump_openapi.py`) → `cd frontend && npm run gen:api`"
)

# response_model 없이 파일·CSV를 직접 반환하는 라우트(엔드포인트 함수 이름)
NON_JSON_ENDPOINTS = {"export_stats", "download_preview_json"}
# response_model은 일부러 없고(직렬화 경로 불변) `responses={200: {"model": ...}}`로 스키마만 문서화한 라우트
DOCUMENTED_VIA_RESPONSES = {"get_tree"}

SESSION_ROUTES = (("/api/quiz/session", "post"), ("/api/exam/session", "post"))
FORBIDDEN_FIELDS = {"correct_answer", "explanation"}


def _api_routes(routes):
    """app.routes를 펼쳐 APIRoute를 모은다 — FastAPI 0.139는 include_router를 _IncludedRouter로 지연 감싼다."""
    for route in routes:
        inner = getattr(route, "original_router", None)
        if inner is not None:
            yield from _api_routes(inner.routes)
        elif isinstance(route, APIRoute):
            yield route


def _snapshot_text():
    return SNAPSHOT_PATH.read_bytes().decode("utf-8").replace("\r\n", "\n")


def test_s77_openapi_snapshot_is_current():
    assert canonical_openapi(app) == _snapshot_text(), REGEN_HELP


def test_s77_json_routes_declare_response_model():
    routes = [r for r in _api_routes(app.routes) if r.include_in_schema]
    assert len(routes) > 100  # 펼치기가 실제로 라우터 안까지 내려갔는지
    names = {r.endpoint.__name__ for r in routes}
    missing = (NON_JSON_ENDPOINTS | DOCUMENTED_VIA_RESPONSES) - names
    assert not missing, f"허용 목록이 낡았다(라우트 없음): {sorted(missing)}"
    bad = [
        f"{sorted(r.methods)} {r.path} ({r.endpoint.__name__})"
        for r in routes
        if r.response_model is None
        and r.status_code != 204
        and r.endpoint.__name__ not in NON_JSON_ENDPOINTS | DOCUMENTED_VIA_RESPONSES
    ]
    assert not bad, f"response_model 미선언 라우트: {bad}"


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
        leaked = keys & FORBIDDEN_FIELDS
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
SERIALIZATION_OPTION_ALLOWLIST = {"get_documents_batch", "get_summary", "get_heatmap"}
PREMISE_MSG = "응답 전용 필수화 전제(§2 C) 변경 — 허용 목록·`types.ts` ⓕ overlay를 같은 PR에서 갱신"


def _code_lines(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("#"):
            yield line


def test_s77_response_fields_always_serialized():
    from pathlib import Path

    routes = [r for r in _api_routes(app.routes) if r.include_in_schema]
    found = {
        r.endpoint.__name__
        for r in routes
        if r.response_model_include
        or r.response_model_exclude
        or r.response_model_exclude_unset
        or r.response_model_exclude_defaults
        or r.response_model_exclude_none
    }
    assert found == SERIALIZATION_OPTION_ALLOWLIST, PREMISE_MSG
    assert SERIALIZATION_OPTION_ALLOWLIST <= {r.endpoint.__name__ for r in routes}, PREMISE_MSG

    backend = Path(__file__).resolve().parent.parent
    banned = ("exclude=True", "model_serializer", "field_serializer", "exclude_if")
    for path in (backend / "schemas").rglob("*.py"):
        for line in _code_lines(path):
            assert not any(b in line for b in banned), f"{path.name}: {line.strip()} — {PREMISE_MSG}"
    for path in (backend / "routers").rglob("*.py"):
        for line in _code_lines(path):
            assert "JSONResponse" not in line, f"{path.name}: {line.strip()} — {PREMISE_MSG}"
