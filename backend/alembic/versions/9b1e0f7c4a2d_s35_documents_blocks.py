"""S35 — documents 블록 저장 전환: content_blocks·explanation_blocks·blocks_version 추가
(M34/에디터 v2, 설계 §4.29, 계획서 §6.2 2026-08-18 갱신 — **R42**)

계획서 §6.2 델타: `documents` 테이블에 3컬럼 신설.
- content_blocks TEXT NULL — 앱 중립 블록 JSON 문자열 {version, blocks}. NULL = 미전환 문서.
- explanation_blocks TEXT NULL — 해설 블록 JSON(동일 규약). 전환 판정에는 쓰지 않는다.
- blocks_version INTEGER NULL — content_blocks.version의 컬럼 사본(서버가 채움).
  전환 판정·지연 마이그레이션 SQL 조회의 단일 기준(blocks_version IS NOT NULL = 전환 문서).
기존 행 소급 0(전부 NULL로 남는다 = 미전환으로 태어난다). 인덱스 신설 없음(YAGNI).
upgrade·downgrade 모두 일반 ALTER(ADD COLUMN / 네이티브 DROP COLUMN)다. downgrade를
batch_alter_table(recreate)로 하면 documents 재생성 과정에서 FTS 트리거 3개가 소실되므로
네이티브 `op.drop_column`을 쓴다(FB-42 — e8b3c5d1f402·f3a7c9e2b815 전례).

Revision ID: 9b1e0f7c4a2d
Revises: 630a4c2531e8
Create Date: 2026-08-18 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b1e0f7c4a2d'
down_revision: Union[str, Sequence[str], None] = '630a4c2531e8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.add_column(sa.Column('content_blocks', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('explanation_blocks', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('blocks_version', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # 네이티브 DROP COLUMN — 테이블 재생성(batch recreate)을 하지 않으므로 documents의 FTS
    # 트리거 3개(documents_fts_ai/ad/au)가 보존된다(FB-42 — 재생성 시 트리거가 함께 소실됐다).
    # 3컬럼은 인덱스·트리거·뷰에서 참조되지 않는다(트리거는 title·content·explanation만 참조).
    op.drop_column('documents', 'blocks_version')
    op.drop_column('documents', 'explanation_blocks')
    op.drop_column('documents', 'content_blocks')
