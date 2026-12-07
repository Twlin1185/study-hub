"""S70 — jobs 테이블 신설 (V3-06 · M44 · R52 · 계획서 §6.2 · 설계 §4.37)

잡 메타 미러(메모리 정본 + write-through). 컬럼 11개 · 인덱스 없음 · 시각 4종은 DEFAULT 없음(앱이 넣는다).
`run_id` = import_runs(id) 참조(NULL 허용). 기존 테이블 무접촉(create_table / drop_table뿐) — FB-42의
batch 재생성 문제(documents FTS 트리거 소실)와 무관.

Revision ID: b7d2e4f6a931
Revises: f3a7c9e2b815
Create Date: 2026-12-08 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7d2e4f6a931'
down_revision: Union[str, Sequence[str], None] = 'f3a7c9e2b815'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'jobs',
        sa.Column('id', sa.Text(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('payload_json', sa.Text(), nullable=True),
        sa.Column('result_json', sa.Text(), nullable=True),
        sa.Column('error_json', sa.Text(), nullable=True),
        sa.Column('run_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['import_runs.id']),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('jobs')
