"""Add the TOEIC Reading tables."""

from alembic import op

from app.toeic.models import ReadingAttempt, ReadingExam, ReadingQuestion, ReadingSection

revision = "a19fc5eaa6ec"
down_revision = "fe56fa70289e"
branch_labels = None
depends_on = None

tables = (ReadingExam.__table__, ReadingSection.__table__, ReadingQuestion.__table__, ReadingAttempt.__table__)


def upgrade():
    for table in tables:
        table.create(op.get_bind())


def downgrade():
    for table in reversed(tables):
        table.drop(op.get_bind())
