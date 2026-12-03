"""pgvector_embeddings_and_full_text_search

Switch notes.embedding from JSONB to pgvector `vector(384)` and add a generated `content_tsv`
full-text column, so keyword, semantic and hybrid search run inside Postgres.

Indexes:
- GIN on `content_tsv` for full-text matching.
- GIN trigram (`pg_trgm`) on `content` so ILIKE substring matching does not scan the table.

No HNSW/IVFFlat index on `embedding` on purpose: at personal-notes scale exact nearest-neighbour search
is fast, has perfect recall, and avoids pgvector's post-filtering trap with the `user_id` filter.

Requires the `pgvector/pgvector` Postgres image (or the `vector` extension installed on the server).

Revision ID: a7c3e9d2f481
Revises: 1eb46f6ce162
Create Date: 2026-12-04 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a7c3e9d2f481'
down_revision: Union[str, Sequence[str], None] = '1eb46f6ce162'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    # A JSON array's text form ("[0.1, 0.2, ...]") is a valid vector literal; NULLs stay NULL.
    op.execute("ALTER TABLE notes ALTER COLUMN embedding TYPE vector(384) USING (embedding::text)::vector")
    op.execute(
        "ALTER TABLE notes ADD COLUMN content_tsv tsvector "
        "GENERATED ALWAYS AS (to_tsvector('english', content)) STORED"
    )
    op.execute("CREATE INDEX ix_notes_content_tsv ON notes USING gin (content_tsv)")
    op.execute("CREATE INDEX ix_notes_content_trgm ON notes USING gin (content gin_trgm_ops)")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP INDEX IF EXISTS ix_notes_content_trgm")
    op.execute("DROP INDEX IF EXISTS ix_notes_content_tsv")
    op.execute("ALTER TABLE notes DROP COLUMN content_tsv")
    op.execute("ALTER TABLE notes ALTER COLUMN embedding TYPE jsonb USING (embedding::text)::jsonb")
