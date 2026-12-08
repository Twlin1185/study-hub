"""반입 파일 판별 계층 — 잎 모듈(stage-71 V3-07 PR-B). `convert_service.py`에서 옮겨 왔다(본문 무변).

원본 보존(`import_service.save_source_file`)을 위해 `import_service`를 최상위로 import한다(§7.3 P4 — 순환 없음:
`import_service`는 이 모듈을 import하지 않는다).
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from services import doc_extract, import_service
from services.fetchers.base import UnsupportedFormatError


# ---------------------------------------------------------------------------
# 반입 파일 판별 계층 (S16 — F42, 설계 §4.18 ①②③) — phase='preparing', LLM 호출 전 비용 0
#
# 우선순위: **매직 바이트 > 텍스트성 > 인코딩 > 확장자**(content-type은 URL 수신 허용
# 게이트일 뿐 판별 근거가 아니다 — 사칭 방어). 미지원·판별 불가는 원본을 sources/에 저장한
# 뒤 UnsupportedFormatError로 종료한다(조용한 스킵 금지 — qnet `_unsupported_message` 전례
# 그대로 재사용). 판별을 거치지 않은 바이트가 API 엔진의 utf-8 강제 디코드 폴백에 닿는
# 경로는 0이어야 한다 — 이 함수를 통과한 결과(ImportDetection)만 프롬프트 조립에 쓴다.
# ---------------------------------------------------------------------------
_PDF_MAGIC = b"%PDF"
_ZIP_MAGIC = b"PK\x03\x04"
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

_TEXT_FILE_TYPE_MAP = {
    "md": "md",
    "markdown": "md",
    "txt": "txt",
    "html": "html",
    "htm": "html",
    "xhtml": "html",
    "xml": "xml",
    "csv": "csv",
}

# §4.18 ⑥ 확정 문안 — (message, action 뒷부분). action 앞머리 "원본은 sources/에
# 저장했습니다."는 _unsupported_error가 고정으로 붙인다.
_UNSUPPORTED_MESSAGES: Dict[str, Tuple[str, str]] = {
    "hwp": ("한글(HWP) 문서는 자동 변환할 수 없습니다", "한글에서 PDF로 저장한 뒤 다시 반입하세요."),
    "zip": ("압축 파일(ZIP)은 자동 변환할 수 없습니다", "압축을 풀어 PDF·이미지·문서 파일을 하나씩 반입하세요."),
    "doc": ("구버전 워드(doc) 문서는 지원하지 않습니다", "워드에서 docx로 저장한 뒤 다시 반입하세요."),
    "xls": ("구버전 엑셀(xls) 문서는 지원하지 않습니다", "엑셀에서 xlsx로 저장한 뒤 다시 반입하세요."),
    "ole_unknown": ("구버전 오피스·한글 계열 문서로 보입니다", "PDF 또는 docx/xlsx로 저장한 뒤 다시 반입하세요."),
    "undetected": (
        "파일 형식을 판별할 수 없습니다(지원하지 않는 바이너리 또는 인코딩)",
        "PDF·이미지 또는 UTF-8 텍스트로 저장한 뒤 다시 반입하세요.",
    ),
}


class TooLargeError(Exception):
    """추출·디코드 텍스트가 200,000자 상한을 초과(D2-⑥, §4.18 ⑤) — `error_info.kind`에
    **`'too_large'` 신설**. LLM 호출 전 실행 전 종료(비용 0). `fallback_available=False`
    (엔진을 바꿔도 같다). xlsx 시트/행/열 구조 상한 초과도 같은 kind다.

    S23(F49 ㉲·㉳, §4.25): 원본은 이 예외로 종료할 때도 sources/에 저장한다(호출부
    `_too_large_error`가 저장 후 이 예외를 만든다 — unsupported_format·parse_failed와
    대칭). convert 잡 발생분은 `alternatives=['split_import']`([분할 반입] 버튼), fetch
    잡 발생분은 기존대로 빈 배열."""

    def __init__(self, message: str, *, action: Optional[str] = None) -> None:
        super().__init__(message)
        self.public_message = message
        self.action = action or "원본을 과목·회차 단위로 나눠 개별 파일로 반입해 주세요."


_DOC_PARSE_FAILED_ACTION = "원본은 sources/에 저장했습니다. 암호를 해제하거나 PDF로 저장한 뒤 다시 반입하세요."


class DocParseFailedError(Exception):
    """B군(docx/xlsx) 파서 예외 — 판별이 docx/xlsx로 **확정된 뒤**의 추출 실패(암호·손상·
    구조 위장). `error_info.kind`는 신규 없이 기존 `'parse_failed'`를 재사용한다(§4.18 ④
    경계 규칙). 판별 자체가 미지원이면 `UnsupportedFormatError`(kind='unsupported_format').

    **원본 저장은 `unsupported_format`과 대칭(설계 v1.19 확정)**: 이 예외로 종료할 때도
    원본을 `sources/`에 저장한 뒤 종료한다 — action 앞머리 "원본은 sources/에 저장했습니다."
    고정(호출부가 저장 후 이 예외를 만든다 — 아래 `action` 기본값이 그 문안)."""

    def __init__(self, message: str, *, action: Optional[str] = None) -> None:
        super().__init__(message)
        self.public_message = message
        self.action = action or _DOC_PARSE_FAILED_ACTION


@dataclass
class ImportDetection:
    """반입 파일 판별 결과 — `group`에 따라 프롬프트 조립 방식이 갈린다.

    - `pdf`·`image`: 기존 경로 그대로(엔진별 기존 함수가 처리 — 이 판별 계층은 조기 분류만).
    - `text`(A군 md·txt·html·xml·csv): `encoding`으로 디코드한 `text` — CLI는 utf-8 계열은
      원본 tmp 그대로, cp949는 재인코딩 tmp로 전달(③). codex·api는 `text`를 프롬프트에 직접 삽입.
    - `docx`·`xlsx`(B군): `text`(추출 결과)를 **3엔진 공통**으로 프롬프트에 직접 삽입.
    """

    group: str  # 'pdf' | 'image' | 'text' | 'docx' | 'xlsx'
    file_type: str  # sources.file_type 값(자유 텍스트)
    encoding: Optional[str] = None  # group == 'text'일 때만('utf-8-sig'|'utf-8'|'cp949')
    text: Optional[str] = None  # group in ('text','docx','xlsx')일 때 디코드·추출 텍스트
    notes: List[str] = field(default_factory=list)  # 잡 notes에 붙일 소표기(§4.18 ④)


def _ext_of(filename: Optional[str]) -> str:
    name = Path(filename or "").name
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def _detect_image_magic(data: bytes) -> Optional[str]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _is_hwpx(zf: zipfile.ZipFile, names: set) -> bool:
    """hwpx 식별(§4.18 ② 확정 — S16 검토 적발 수정) — hwpx도 zip이라 내부 마커로만
    구분한다: `mimetype` 엔트리가 `application/hwp+zip`이거나 `Contents/` 최상위 구조가
    있으면 hwpx. 둘 다 표준 라이브러리 `zipfile`만 사용(신규 의존 아님)."""
    if "mimetype" in names:
        try:
            mimetype = zf.read("mimetype").decode("ascii", errors="ignore").strip()
        except Exception:  # noqa: BLE001 - 판별 실패는 그냥 hwpx 아님으로 흡수
            mimetype = ""
        if mimetype == "application/hwp+zip":
            return True
    return any(name.startswith("Contents/") for name in names)


def _detect_zip_kind(data: bytes) -> str:
    """zip `PK\\x03\\x04` 내부 판별 — docx(`word/document.xml`)·xlsx(`xl/workbook.xml`)·
    hwpx(§4.18 ②, `_is_hwpx`)·그 외는 'zip'(표준 zipfile만 사용, 신규 의존 아님)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
            if "word/document.xml" in names:
                return "docx"
            if "xl/workbook.xml" in names:
                return "xlsx"
            if _is_hwpx(zf, names):
                return "hwpx"
            return "zip"
    except zipfile.BadZipFile:
        return "zip"


def _detect_text_encoding(data: bytes) -> Optional[str]:
    """D2-② 확정: utf-8 BOM(utf-8-sig) → utf-8(strict) → cp949(strict). 전부 실패하면
    None(판별 불가) — chardet류 추론 라이브러리는 도입하지 않는다."""
    if data.startswith(b"\xef\xbb\xbf"):
        try:
            data.decode("utf-8-sig")
            return "utf-8-sig"
        except UnicodeDecodeError:
            return None
    try:
        data.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass
    try:
        data.decode("cp949")
        return "cp949"
    except UnicodeDecodeError:
        return None


def _unsupported_error(filename: str, data: bytes, reason: str) -> UnsupportedFormatError:
    """C군 판별 — 원본을 sources/에 저장한 뒤 반환한다(호출부가 raise). 조용한 스킵 금지
    (qnet과 동일 정책, §4.18 ⑥). action 앞머리는 항상 "원본은 sources/에 저장했습니다." 고정."""
    message, action_tail = _UNSUPPORTED_MESSAGES[reason]
    saved = import_service.save_source_file(filename, data)
    return UnsupportedFormatError(
        message,
        action=f"원본은 sources/에 저장했습니다. {action_tail}",
        saved_files=[saved],
        formats=[reason],
    )


def _doc_parse_failed(filename: str, data: bytes, message: str) -> DocParseFailedError:
    """B군 파서 예외 → `DocParseFailedError` — **원본을 sources/에 저장한 뒤** 반환한다
    (호출부가 raise). `unsupported_format`과 대칭(설계 v1.19 확정, §4.18 ④) — 손상·암호
    파일도 사용자의 원본 자료이고 잡 tmp는 정리되므로 저장하지 않으면 서버에 남지 않는다."""
    import_service.save_source_file(filename, data)
    return DocParseFailedError(message, action=_DOC_PARSE_FAILED_ACTION)


def _too_large_error(filename: str, data: bytes, exc: "doc_extract.DocTooLargeError") -> TooLargeError:
    """S23(F49) ㉲ — 200,000자 상한 초과(`too_large`)도 원본을 sources/에 저장한 뒤 종료한다
    (unsupported_format·parse_failed와 대칭 — 종전에는 too_large만 저장하지 않던 결함을
    이 단계에서 바로잡는다). action 앞머리를 "원본은 sources/에 저장했습니다."로 고정한다.

    stage-reviewer 재수정([경미-4], 2026-08-04) — "또는 [분할 반입]을 이용하세요." 문구는
    **여기서 붙이지 않는다**. 이 예외는 convert(파일·URL 반입)뿐 아니라 fetch·answer_key·
    F30 재생성 등 [분할 반입] 버튼이 없는 화면에서도 발생하므로, 문구가 항상 붙으면 버튼
    없는 화면에 안내만 뜨는 불일치가 생긴다. 분할 반입 안내는 `alternatives=['split_import']`
    와 함께 **convert 잡 한정으로 `_fallback_error_info`가** 붙인다(job_kind를 아는 유일한
    지점)."""
    import_service.save_source_file(filename, data)
    action = f"원본은 sources/에 저장했습니다. {exc.action}"
    return TooLargeError(exc.public_message, action=action)


def _extract_group_text(
    filename: str, data: bytes, *, kind: str, max_chars: Optional[int] = None
) -> str:
    """B군 추출(doc_extract 위임) — 파서 예외를 구조화 예외로 좁힌다(§4.18 ④ 경계 규칙:
    판별이 docx/xlsx로 확정된 뒤의 실패만 여기로 온다). `max_chars`(S23 F49)는 200,000자
    상한을 우회하려는 분할 반입 전용 — 기본 `None`은 기존 동작 불변."""
    try:
        if kind == "docx":
            return doc_extract.extract_docx_text(data, max_chars=max_chars)
        return doc_extract.extract_xlsx_text(data, max_chars=max_chars)
    except doc_extract.DocTooLargeError as exc:
        raise _too_large_error(filename, data, exc) from exc
    except doc_extract.DocExtractError as exc:
        raise _doc_parse_failed(filename, data, exc.public_message) from exc


def _detect_import_format(
    filename: str, data: bytes, *, max_chars: Optional[int] = None
) -> ImportDetection:
    """반입 파일 판별(§4.18 ①②③) — 매직 바이트 우선. 통과분은 이 함수 안에서 200,000자
    상한(§4.18 ⑤)까지 확인을 마친다(B군은 doc_extract 내부에서, A군은 아래에서).

    `max_chars`(S23 — F49, 설계 §4.25) — `split_service`가 20만 자 상한을 우회해 전체
    텍스트를 얻으려고 훨씬 큰 값을 넘긴다. 기본 `None`(=기존 `MAX_TEXT_CHARS` 200,000)은
    convert·fetch 등 기존 모든 호출부에서 완전히 불변이다(이 파라미터를 넘기지 않는 한
    바이트 수준 동일 동작 — 이 단계 DoD "20만 자 이하 원본 동작 불변"의 근거)."""
    ext = _ext_of(filename)

    if data.startswith(_PDF_MAGIC):
        return ImportDetection(group="pdf", file_type="pdf")

    image_type = _detect_image_magic(data)
    if image_type:
        return ImportDetection(group="image", file_type=image_type)

    if data.startswith(_ZIP_MAGIC):
        zip_kind = _detect_zip_kind(data)
        if zip_kind == "docx":
            text = _extract_group_text(filename, data, kind="docx", max_chars=max_chars)
            notes: List[str] = []
            if doc_extract.docx_has_lost_elements(data):
                notes.append(
                    "수식·그림은 텍스트 추출에서 제외되었습니다 — 미리보기에서 원본과 대조하세요."
                )
            return ImportDetection(group="docx", file_type="docx", text=text, notes=notes)
        if zip_kind == "xlsx":
            text = _extract_group_text(filename, data, kind="xlsx", max_chars=max_chars)
            return ImportDetection(group="xlsx", file_type="xlsx", text=text)
        if zip_kind == "hwpx":
            # hwpx는 hwp와 문구 공통(§4.18 ⑥ "hwp·hwpx" 행 — S16 검토 적발 수정: 일반
            # zip 문구("압축을 풀어…")로 오안내되던 결함).
            raise _unsupported_error(filename, data, "hwp")
        raise _unsupported_error(filename, data, "zip")

    if data.startswith(_OLE_MAGIC):
        if ext in ("docx", "xlsx"):
            # ECMA-376 암호화 OOXML(암호 걸린 docx/xlsx)은 zip이 아니라 OLE CFB 컨테이너로
            # 저장된다 — 판별은 확장자로 docx/xlsx가 **확정**됐으므로 parse_failed(암호 해제
            # 안내)다, unsupported_format이 아니다(§4.18 ④ 확정 — S16 검토 적발 수정. 신규
            # 파서 라이브러리 도입 없음 — 판별만 추가).
            kind_label = "워드(docx)" if ext == "docx" else "엑셀(xlsx)"
            raise _doc_parse_failed(
                filename, data, f"{kind_label} 문서를 열 수 없습니다(암호가 걸려 있는 것으로 보입니다)."
            )
        if ext == "doc":
            raise _unsupported_error(filename, data, "doc")
        if ext == "xls":
            raise _unsupported_error(filename, data, "xls")
        if ext == "hwp":
            raise _unsupported_error(filename, data, "hwp")
        raise _unsupported_error(filename, data, "ole_unknown")

    if b"\x00" in data[:8192]:
        raise _unsupported_error(filename, data, "undetected")

    encoding = _detect_text_encoding(data)
    if encoding is None:
        raise _unsupported_error(filename, data, "undetected")

    text = data.decode(encoding)
    try:
        # S16 검토 6 — §4.18 ⑤ 확정 문안을 그대로 쓴다(레이블 커스터마이즈 없음):
        # "추출된 텍스트가 너무 깁니다(약 N자 — 상한 200,000자)".
        doc_extract.enforce_max_chars(text, max_chars=max_chars)
    except doc_extract.DocTooLargeError as exc:
        raise _too_large_error(filename, data, exc) from exc
    file_type = _TEXT_FILE_TYPE_MAP.get(ext, "txt")
    return ImportDetection(group="text", file_type=file_type, encoding=encoding, text=text)


def _detection_input_size(detected: ImportDetection, fallback_bytes: int) -> int:
    """LLM 사용량 사전 안내(ETA 표본, §4.11 progress) 기준 — S16 검토 8: A·B군(text·docx·
    xlsx)은 실제 LLM에 들어가는 추출·디코드 텍스트 길이(utf-8 인코딩 바이트 수)를 쓰고,
    pdf·image는 원본 바이트 길이(`fallback_bytes`)를 그대로 쓴다. `_do_convert`·`_do_fetch`
    가 공유한다(중복 구현 금지)."""
    if detected.text is not None:
        return len(detected.text.encode("utf-8"))
    return fallback_bytes
