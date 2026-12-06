"""S63 — documents.exam_ref 추가 + 비유일 인덱스 (FB-47 · F66 · M43 · 계획서 §6.2 · R51)

`documents` 테이블에 1컬럼: exam_ref TEXT NULL — 기출 1문항의 시험 식별
(`{종목}|{연도}-{회차}|{필기|실기}|{번호}`). past_question만 · NULL = 없음 · 기존 행 소급 0
(백필은 사용자가 적용하는 기출 일괄 정리로만). 인덱스 ix_documents_exam_ref(비유일 — 사용자가
같은 식별을 일부러 [새로 추가]할 수 있다). FTS 트리거 무접촉(미색인).
downgrade = drop_index → SQLite 네이티브 DROP COLUMN(batch recreate 금지 — documents FTS
동기화 트리거 3개가 소실된다 · stage-59 전례 · FB-42).

Revision ID: f3a7c9e2b815
Revises: e8b3c5d1f402
Create Date: 2026-12-06 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3a7c9e2b815'
down_revision: Union[str, Sequence[str], None] = 'e8b3c5d1f402'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('documents', sa.Column('exam_ref', sa.Text(), nullable=True))
    op.create_index('ix_documents_exam_ref', 'documents', ['exam_ref'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    # SQLite는 인덱스가 걸린 컬럼을 DROP COLUMN 할 수 없다 — 인덱스를 먼저 드롭한다.
    op.drop_index('ix_documents_exam_ref', table_name='documents')
    # 네이티브 DROP COLUMN — batch recreate는 documents의 FTS 동기화 트리거 3개를 잃는다.
    op.drop_column('documents', 'exam_ref')
