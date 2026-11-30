import asyncio
from logging.config import fileConfig

from alembic import context
from alembic.script import ScriptDirectory
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from src.core import BaseModel
from src.db.db import connect_args, database_url
from src.modules.auth import AuthModel, ProfileModel  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = BaseModel.metadata


def process_revision_directives(context, revision, directives):
    """Drizzle-style sequential 4-digit revision IDs (0001, 0002, ...) and skip empty migrations."""
    migration_script = directives[0]

    if getattr(config.cmd_opts, "autogenerate", False):
        if migration_script.upgrade_ops.is_empty():
            directives[:] = []
            print("No schema changes detected; skipping migration generation.")
            return

    script_dir = ScriptDirectory.from_config(config)
    head_revision = script_dir.get_current_head()
    if head_revision is None:
        new_rev_id = 1
    else:
        numeric_prefix = head_revision.split("_")[0]
        new_rev_id = int(numeric_prefix) + 1 if numeric_prefix.isdigit() else 1

    migration_script.rev_id = f"{new_rev_id:04d}"


def get_migration_url():
    """Use Supabase Session Pooler (5432) for migrations when DATABASE_URL points to Transaction Pooler (6543)."""
    if (
        database_url.host
        and database_url.host.endswith("pooler.supabase.com")
        and database_url.port == 6543
    ):
        return database_url.set(port=5432)
    return database_url


migration_url = get_migration_url()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    context.configure(
        url=migration_url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode using an async engine."""
    connectable = create_async_engine(
        migration_url,
        poolclass=pool.NullPool,
        connect_args=connect_args,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
