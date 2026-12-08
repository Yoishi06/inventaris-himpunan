"""
One-time data migration: MySQL (Laragon) -> Supabase PostgreSQL.

Required environment variables:
  MYSQL_DATABASE_URL=mysql+aiomysql://root:@127.0.0.1:3306/inventory
  SUPABASE_DATABASE_URL=postgresql+asyncpg://postgres.PROJECT_REF:PASSWORD@HOST:5432/postgres

Safety:
- Reads from MySQL only; never modifies the source database.
- Refuses to run if ANY destination table already contains rows.
- Copies rows in FK-safe order inside one PostgreSQL transaction.
- Preserves primary keys and password hashes.
- Resets PostgreSQL ID sequences after copying.
"""

import asyncio
import os
import sys
from typing import Any

from sqlalchemy import MetaData, Table, func, insert, select, text
from sqlalchemy.ext.asyncio import create_async_engine

TABLE_ORDER = ("categories", "users", "items", "loans", "loan_items")
BATCH_SIZE = 500


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} belum diatur.")
    return value


async def reflect_tables(engine, table_names: tuple[str, ...]) -> dict[str, Table]:
    metadata = MetaData()
    async with engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: metadata.reflect(
                bind=sync_conn,
                schema="public" if engine.url.get_backend_name() == "postgresql" else None,
                only=list(table_names),
            )
        )

    missing = [name for name in table_names if name not in metadata.tables and f"public.{name}" not in metadata.tables]
    if missing:
        raise RuntimeError(
            f"Tabel tidak ditemukan: {', '.join(missing)}. "
            "Pastikan Alembic upgrade head sudah berhasil."
        )

    result: dict[str, Table] = {}
    for name in table_names:
        key = f"public.{name}" if f"public.{name}" in metadata.tables else name
        result[name] = metadata.tables[key]
    return result


async def main() -> None:
    mysql_url = required_env("MYSQL_DATABASE_URL")
    supabase_url = required_env("SUPABASE_DATABASE_URL")

    if not mysql_url.startswith("mysql+aiomysql://"):
        raise RuntimeError("MYSQL_DATABASE_URL harus menggunakan mysql+aiomysql://")
    if not supabase_url.startswith("postgresql+asyncpg://"):
        raise RuntimeError("SUPABASE_DATABASE_URL harus menggunakan postgresql+asyncpg://")

    source_engine = create_async_engine(mysql_url, pool_pre_ping=True)
    target_engine = create_async_engine(
        supabase_url,
        pool_pre_ping=True,
        connect_args={"ssl": "require", "statement_cache_size": 0},
    )

    try:
        source_tables = await reflect_tables(source_engine, TABLE_ORDER)
        target_tables = await reflect_tables(target_engine, TABLE_ORDER)

        # Read source rows first. The source engine is used read-only.
        source_rows: dict[str, list[dict[str, Any]]] = {}
        async with source_engine.connect() as source_conn:
            for name in TABLE_ORDER:
                result = await source_conn.execute(select(source_tables[name]))
                source_rows[name] = [dict(row) for row in result.mappings().all()]

        print("Jumlah data sumber MySQL:")
        for name in TABLE_ORDER:
            print(f"  {name}: {len(source_rows[name])}")

        # Destination safety check and copy are in a single transaction.
        async with target_engine.begin() as target_conn:
            destination_counts: dict[str, int] = {}
            for name in TABLE_ORDER:
                count = await target_conn.scalar(
                    select(func.count()).select_from(target_tables[name])
                )
                destination_counts[name] = int(count or 0)

            nonempty = {name: count for name, count in destination_counts.items() if count > 0}
            if nonempty:
                details = ", ".join(f"{name}={count}" for name, count in nonempty.items())
                raise RuntimeError(
                    "Migrasi dibatalkan demi keamanan: tabel tujuan tidak kosong "
                    f"({details}). Script tidak akan menimpa atau menggandakan data."
                )

            for name in TABLE_ORDER:
                rows = source_rows[name]
                if not rows:
                    print(f"  Lewati {name}: tidak ada data.")
                    continue

                target_table = target_tables[name]
                for start in range(0, len(rows), BATCH_SIZE):
                    batch = rows[start : start + BATCH_SIZE]
                    await target_conn.execute(insert(target_table), batch)
                print(f"  Berhasil menyalin {len(rows)} baris ke {name}.")

            # Reset SERIAL/identity sequences so future inserts do not collide
            # with the preserved MySQL primary-key values.
            for name in TABLE_ORDER:
                table = target_tables[name]
                if "id" not in table.c:
                    continue

                # Table names come only from the fixed TABLE_ORDER allowlist.
                qualified = f'public."{name}"'
                sequence_sql = text(
                    f"""
                    SELECT setval(
                        pg_get_serial_sequence('{qualified}', 'id'),
                        COALESCE(MAX(id), 1),
                        COUNT(*) > 0
                    )
                    FROM {qualified}
                    """
                )
                await target_conn.execute(sequence_sql)

        # Verify final counts after the transaction commits.
        print("\nVerifikasi jumlah data Supabase:")
        async with target_engine.connect() as target_conn:
            for name in TABLE_ORDER:
                count = await target_conn.scalar(
                    select(func.count()).select_from(target_tables[name])
                )
                expected = len(source_rows[name])
                actual = int(count or 0)
                print(f"  {name}: sumber={expected}, tujuan={actual}")
                if actual != expected:
                    raise RuntimeError(
                        f"Jumlah baris tidak cocok pada {name}: "
                        f"sumber={expected}, tujuan={actual}"
                    )

        print("\nMIGRASI DATA BERHASIL. Database MySQL lokal tidak diubah.")

    finally:
        await source_engine.dispose()
        await target_engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print(f"\nMIGRASI GAGAL: {exc}", file=sys.stderr)
        raise
