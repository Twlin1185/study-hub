"""인메모리 세션 저장소 공용 구현 — TTL 만료 + "연결 잡 진행 중에는 만료하지 않는다"(stage-69 / V3-05 · FB-40 ⓐ).

답지 반입(`answer_key_service._KEYS`)·응용 모의고사(`applied_exam_service._GENS`)·반입 개선 제안/회귀
(`improve_service._GENS`·`_REGS`)·분할 반입(`split_service._STATE`) 5곳이 같은 만료 규칙을 쓴다.

만료 규칙(stage-58 규약 F를 형제 저장소에 적용):
- 항목이 **연결 잡**(`job_key`)을 갖고 그 잡이 아직 대기·실행 중(`job_runner.is_active`)이면 만료하지 않는다.
- 그 밖의 항목의 기준 시각 = max(항목의 `stamp_key` 값, 연결 잡의 `_finished_at`(레지스트리에 남아 있을 때)).
  연결 잡이 없는 항목(준비만 하고 시작 안 함)은 `stamp_key` 값 기준 — 현행(생성 후 TTL) 그대로.
- 기준 시각 값은 모두 `datetime`(5곳의 `stamp_key`도 `_finished_at`도 `dt.datetime.now()`) — 타입 통일 불요.

`items`·`lock`은 기존 모듈 전역(`_KEYS`/`_KEYS_LOCK` 등)이 **같은 객체**로 묶는다(테스트가 직접 조작). 항목의 모양·
키·404/409 판정은 호출 모듈 몫이고 이 모듈은 만료만 맡는다 — 디스크 영속화 없음.

의존: 표준 라이브러리 + `job_runner`(잎 모듈).
"""
from __future__ import annotations

import datetime as dt
import threading
from typing import Dict, List, Optional, Tuple

from services import job_runner


class TtlStore:
    def __init__(self, ttl: dt.timedelta, *, stamp_key: str = "created_at", job_key: str = "job_id") -> None:
        self.ttl = ttl
        self.stamp_key = stamp_key
        self.job_key = job_key
        self.items: Dict[str, dict] = {}
        self.lock = threading.Lock()

    def purge(self) -> None:
        """만료된 항목 제거. 호출은 저장소 락 밖에서(현행 규약) — 잡 레지스트리 조회는 저장소 락 밖에서 하므로
        락 순서(저장소 → 잡 레지스트리) 교차가 생기지 않는다."""
        now = dt.datetime.now()
        with self.lock:
            candidates: List[Tuple[str, dt.datetime, Optional[str]]] = [
                (key, state.get(self.stamp_key, now), state.get(self.job_key))
                for key, state in self.items.items()
            ]
        expired: List[Tuple[str, Optional[str], dt.datetime]] = []
        for key, stamp, job_id in candidates:
            raw_stamp = stamp  # 판정 때의 항목 stamp(제거 직전 재확인용)
            if job_id and job_runner.is_active(job_id):
                continue  # 연결 잡이 진행 중 — 만료 금지
            if job_id:
                finished = job_runner.finished_at(job_id)
                if finished is not None and finished > stamp:
                    stamp = finished
            if now - stamp > self.ttl:
                expired.append((key, job_id, raw_stamp))
        if not expired:
            return
        with self.lock:
            for key, job_id, raw_stamp in expired:
                state = self.items.get(key)
                # 판정 뒤에 연결 잡이나 stamp가 바뀐 항목(잡 시작·`_mem_since` 갱신 등)은 이번 회차에서 건드리지 않는다.
                if (
                    state is not None
                    and state.get(self.job_key) == job_id
                    and state.get(self.stamp_key, raw_stamp) == raw_stamp
                ):
                    self.items.pop(key, None)
