"""Alembic environment.

The database URL comes from the application settings rather than alembic.ini, so there is
one source of truth and the PostgreSQL migration at public deployment is a single
environment-variable change.
"""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool

from alembic import context

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Importing the models package registers every table on Base.metadata.
# Part 7 adds the breed feature database here.
from app.assessments import models as assessment_models  # noqa: E402, F401
from app.accounts import models as account_models  # noqa: E402, F401
from app.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.dogs import models as dog_models  # noqa: E402, F401
from app.extractions import models as extraction_models  # noqa: E402, F401
from app.medications import models as medication_models  # noqa: E402, F401
from app.moods import models as mood_models  # noqa: E402, F401
from app.registry import models as registry_models  # noqa: E402, F401
from app.scans import models as scan_models  # noqa: E402, F401
from app.vet import models as vet_models  # noqa: E402, F401
from app.veterinarians import models as veterinarian_models  # noqa: E402, F401
from app.visits import models as visit_models  # noqa: E402, F401

config = context.config
config.set_main_option("sqlalchemy.url", get_settings().database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # Required for SQLite, which cannot ALTER most things in place.
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
