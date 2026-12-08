"""잡 kind 10종의 배선 — 핸들러 등록(레인·재투입 가능 여부의 유일한 정본)과 `job_runner.configure` 주입 2종(stage-71 V3-07 PR-D·E·F).

`convert_service.py`에 있던 배선 블록을 본문 그대로 옮겼고, 핸들러 10개는 kind 모듈(`services/jobs/<kind>.py`)이 가진다. 등록은 늦은 결합
lambda로 kind 모듈의 `_do_*` 속성을 호출 시점에 조회한다. 이 패키지를 import하면(`services.jobs._base` 포함) 이 배선이 일어난다.
"""
from __future__ import annotations

# 이벤트 구독 등록 순서(수집 → 반입 건 훅) — `improve_service`가 `import_run_service`보다 먼저 import돼야 한다(PR-A 서브프로세스 테스트가 고정).
from services import improve_service, import_run_service, job_runner  # noqa: F401
from services.jobs import _base  # noqa: E402
from services.jobs import answer_key as answer_key_job  # noqa: E402
from services.jobs import applied_exam as applied_exam_job  # noqa: E402
from services.jobs import convert as convert_job  # noqa: E402
from services.jobs import explain as explain_job  # noqa: E402
from services.jobs import explain_extra as explain_extra_job  # noqa: E402
from services.jobs import fetch as fetch_job  # noqa: E402
from services.jobs import improve_proposal as improve_proposal_job  # noqa: E402
from services.jobs import improve_regression as improve_regression_job  # noqa: E402
from services.jobs import regenerate as regenerate_job  # noqa: E402
from services.jobs import split_analyze as split_analyze_job  # noqa: E402

# 실패 분류·임시 파일 정리 주입. 잡 이벤트 구독자(반입 건 훅·실패 수집)는 각 서비스 모듈이 import 시 등록한다.
job_runner.configure(
    cleanup=_base._cleanup_job_tmp,
    classify_failure=_base._classify_job_failure,
)

# 10 kind 전부 명시 등록(이동 전 `else` = explain 포함). 늦은 결합 — 테스트가 kind 모듈의 `_do_*`를 바꿔 끼운다.
# stage-70(설계 §4.37) — 레인(bulk|interactive)·재투입 가능 여부(requeue)는 이 10줄이 유일한 정본이다(레인별 큐·워커 분배 = `job_runner.submit`).
job_runner.register_handler("convert", lambda job_id, job: convert_job._do_convert(job_id, job), lane="bulk", requeue=True)
job_runner.register_handler("fetch", lambda job_id, job: fetch_job._do_fetch(job_id, job), lane="bulk", requeue=True)
job_runner.register_handler("regenerate", lambda job_id, job: regenerate_job._do_regenerate(job_id, job), lane="interactive", requeue=True)
# S18(F44 ①, 설계 §4.20) — 답지 반입 LLM 가공 잡(convert 잡 큐 재사용).
job_runner.register_handler("answer_key", lambda job_id, job: answer_key_job._do_answer_key_job(job_id, job), lane="interactive", requeue=False)
# S19(F45, 설계 §4.21) — 응용 모의고사 생성 잡: LLM 산출 + 검증 게이트 + 저장까지 이 잡 안에서 끝난다.
job_runner.register_handler("applied_exam", lambda job_id, job: applied_exam_job._do_applied_exam_job(job_id, job), lane="interactive", requeue=False)
# S20(F46, 설계 §4.22 ②) — 반입 개선 제안 생성 잡(convert 잡 큐 재사용).
job_runner.register_handler("improve_proposal", lambda job_id, job: improve_proposal_job._do_improve_proposal_job(job_id, job), lane="interactive", requeue=False)
# S20(F46, 설계 §4.22 ④) — 반입 개선 회귀 재검증 잡(사례별 순차, 검증 전용).
job_runner.register_handler("improve_regression", lambda job_id, job: improve_regression_job._do_improve_regression_job(job_id, job), lane="bulk", requeue=False)
# S23(F49, 설계 §4.25) — 분할 반입 LLM 정밀 분석 잡(공유 잡 큐 재사용).
job_runner.register_handler("split_analyze", lambda job_id, job: split_analyze_job._do_split_analyze_job(job_id, job), lane="bulk", requeue=True)
# S59(FB-41, 설계 §4.35) — 추가 해설: 완료 시 잡 안에서 저장(apply 단계 없음).
job_runner.register_handler("explain_extra", lambda job_id, job: explain_extra_job._do_explain_extra_job(job_id, job), lane="interactive", requeue=True)
# S18(F44 ②, 설계 §4.20) — F30 재생성 잡 인프라 복제.
job_runner.register_handler("explain", lambda job_id, job: explain_job._do_explain_job(job_id, job), lane="interactive", requeue=True)
