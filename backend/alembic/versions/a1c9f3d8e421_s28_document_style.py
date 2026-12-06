"""S28 — 문서별 스타일: documents.style TEXT NULL 추가 (M27/F53, 설계 §4.26 [S28])

계획서 §6.2 (2026-08-13 갱신) 델타: `documents` 테이블에 `style` 컬럼 신설.
- nullable, 기본 NULL — 기존 행 소급 0(전부 NULL로 남는다 = 전역 상속 상태).
- 저장 값은 서버 화이트리스트를 통과한 JSON 문자열({font?, size?, bg?})뿐이나, 컬럼
  자체는 SQLite 관례대로 TEXT(검증은 애플리케이션 계층 — schemas/document.py).
- upgrade·downgrade 모두 일반 ALTER(ADD COLUMN / 네이티브 DROP COLUMN)다. downgrade를
  batch_alter_table(recreate)로 하면 documents 재생성 과정에서 FTS 트리거 3개가 소실되므로
  네이티브 `op.drop_column`을 쓴다(FB-42).

Revision ID: a1c9f3d8e421
Revises: 70c7e667765f
Create Date: 2026-08-13 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1c9f3d8e421'
down_revision: Union[str, Sequence[str], None] = '70c7e667765f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.add_column(sa.Column('style', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # 네이티브 DROP COLUMN — documents 재생성을 피해 FTS 트리거 3개를 보존한다(FB-42).
    op.drop_column('documents', 'style')
