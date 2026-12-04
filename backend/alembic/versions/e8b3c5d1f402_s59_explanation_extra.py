"""S59 — documents.explanation_extra 추가 (FB-41 · F64 · M41 · 계획서 §6.2 · R50)

`documents` 테이블에 1컬럼: explanation_extra TEXT NULL — 문서당 추가 해설 1개(Markdown ·
서두 마커 1줄). NULL = 없음 · 기존 행 소급 0 · 인덱스·FTS 트리거 무접촉.
downgrade(컬럼 제거)는 SQLite 네이티브 DROP COLUMN(트리거 보존).

Revision ID: e8b3c5d1f402
Revises: d4e7a2b91c56
Create Date: 2026-12-04 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e8b3c5d1f402'
down_revision: Union[str, Sequence[str], None] = 'd4e7a2b91c56'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('documents', sa.Column('explanation_extra', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # SQLite 3.35+ 네이티브 DROP COLUMN — batch recreate는 documents의 FTS 동기화 트리거 3개를
    # 함께 잃는다(S35 downgrade 전례의 부작용) — 트리거·인덱스 보존을 위해 직접 드롭한다.
    op.drop_column('documents', 'explanation_extra')
