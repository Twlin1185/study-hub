"""URL 다운로드·SSRF 가드 — 잎 모듈(stage-71 V3-07 PR-B). `convert_service.py`에서 옮겨 왔다(본문 무변 — 호출 접두만 바뀜).
"""
from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import List, Tuple

from exceptions import ValidationAppError
from services import net_safety, storage_paths


# ---------------------------------------------------------------------------
# SSRF 안전 URL 다운로드 (F35 1단계, 설계 §4.11)
# ---------------------------------------------------------------------------
MAX_DOWNLOAD_BYTES = 50 * 1024 * 1024  # 50MB 상한
DOWNLOAD_TIMEOUT_SECONDS = 30
MAX_REDIRECTS = 5
_ALLOWED_CONTENT_TYPES = {
    "application/pdf": "pdf",
    "text/html": "html",
    "application/xhtml+xml": "html",
    "text/markdown": "md",
    "text/plain": "md",
    "image/png": "image",
    "image/jpeg": "image",
    "image/gif": "image",
    "image/webp": "image",
    # S16(F42) — 설계 §4.18 ⑦ D2-⑤ 확정 5종. octet-stream은 계속 미허용(YAGNI, 파일 반입
    # 폴백이 항상 살아 있다). 다운로드 성공 후에도 ①②③ 판별 계층을 동일하게 통과한다
    # (content-type은 수신 허용 게이트일 뿐 판별 근거가 아니다 — 매직 바이트 우선).
    "application/xml": "xml",
    "text/xml": "xml",
    "text/csv": "csv",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
}


def _assert_public_host(host: str) -> None:
    """SSRF 검증 — 공용 `net_safety.assert_public_host`를 이 모듈의 ValidationAppError로 감싼다."""
    try:
        net_safety.assert_public_host(host)
    except net_safety.HostResolveError as exc:
        raise ValidationAppError(f"URL 호스트를 확인할 수 없습니다: {host}") from exc
    except net_safety.UnsafeHostError as exc:
        raise ValidationAppError(
            "사설·루프백·링크로컬 등 로컬 네트워크 주소로의 반입은 허용되지 않습니다(SSRF 방지)",
            detail={"host": host, "ip": exc.ip},
        ) from exc


def _filename_from_url(url: str, content_type: str) -> str:
    parsed = urllib.parse.urlparse(url)
    name = Path(urllib.parse.unquote(parsed.path)).name
    if not name or "." not in name:
        ext_map = {
            "pdf": "pdf",
            "html": "html",
            "md": "md",
            "image": "png",
            "xml": "xml",
            "csv": "csv",
            "docx": "docx",
            "xlsx": "xlsx",
        }
        kind = _ALLOWED_CONTENT_TYPES.get(content_type, "bin")
        name = f"download.{ext_map.get(kind, 'bin')}"
    return storage_paths._safe_name(name)


def _download_source_url(url: str, *, on_activity=None) -> Tuple[str, bytes, str]:
    """안전장치: http/https만 허용, 매 리다이렉트 hop마다 호스트 DNS 재검증, 사설/루프백/
    링크로컬 IP 차단, content-type 화이트리스트(pdf/html/이미지/md), 크기 상한(50MB), 타임아웃."""
    current_url = url
    opener = urllib.request.build_opener(net_safety.NoRedirectHandler(), net_safety.https_handler())

    for _hop in range(MAX_REDIRECTS + 1):
        parsed = urllib.parse.urlparse(current_url)
        if parsed.scheme not in ("http", "https"):
            raise ValidationAppError("http/https URL만 허용됩니다", detail={"url": current_url})
        host = parsed.hostname
        if not host:
            raise ValidationAppError("URL에 호스트가 없습니다", detail={"url": current_url})
        _assert_public_host(host)

        req = urllib.request.Request(current_url, headers={"User-Agent": "StudyHub-Import/1.0"})
        try:
            resp = opener.open(req, timeout=DOWNLOAD_TIMEOUT_SECONDS)
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                location = exc.headers.get("Location") if exc.headers else None
                if not location:
                    raise ValidationAppError(
                        "리다이렉트 대상 URL이 없습니다", detail={"url": current_url}
                    ) from exc
                current_url = urllib.parse.urljoin(current_url, location)
                if on_activity:
                    on_activity()
                continue
            raise ValidationAppError(
                f"다운로드에 실패했습니다(HTTP {exc.code})", detail={"url": current_url}
            ) from exc
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            raise ValidationAppError(
                f"다운로드 중 오류가 발생했습니다: {exc}", detail={"url": current_url}
            ) from exc

        with resp:
            content_type_raw = resp.headers.get("Content-Type", "")
            content_type = content_type_raw.split(";")[0].strip().lower()
            if content_type not in _ALLOWED_CONTENT_TYPES:
                raise ValidationAppError(
                    "허용되지 않는 파일 형식입니다(pdf·html·이미지·md·xml·csv·docx·xlsx만 허용)",
                    detail={"content_type": content_type_raw or None},
                )
            length_header = resp.headers.get("Content-Length")
            if length_header:
                try:
                    if int(length_header) > MAX_DOWNLOAD_BYTES:
                        raise ValidationAppError(
                            "파일 크기가 상한(50MB)을 초과합니다",
                            detail={"content_length": length_header},
                        )
                except ValueError:
                    pass

            chunks: List[bytes] = []
            total = 0
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD_BYTES:
                    raise ValidationAppError(
                        "파일 크기가 상한(50MB)을 초과합니다", detail={"limit_bytes": MAX_DOWNLOAD_BYTES}
                    )
                chunks.append(chunk)
                if on_activity:
                    on_activity()
            data = b"".join(chunks)

        if not data:
            raise ValidationAppError("다운로드한 파일 내용이 비어 있습니다", detail={"url": current_url})

        return _filename_from_url(current_url, content_type), data, content_type

    raise ValidationAppError("리다이렉트가 너무 많습니다(5회 초과)", detail={"url": url})
