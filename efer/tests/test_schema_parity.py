"""PG19 schema parity & role-probe test (GOV-06).

Compares a clean database initialized from ``schema.sql`` against a database
initialized from the pinned pre-001 schema (``git show 4db6569:efer/schema.sql``),
seeded with legacy rows (including a legacy approval), and migrated sequentially
via ``migrations/001..006``.

Runnable directly with Python stdlib + psycopg (no pytest required):
    EFER_PARITY_ADMIN_DSN=postgresql://... python tests/test_schema_parity.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import psycopg

EFER_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = EFER_DIR.parent
PRE_001_COMMIT = "4db6569"

MIGRATIONS = [
    "001_add_decision_and_task_kinds.sql",
    "002_authority_subjects_mandates_attestations.sql",
    "003_owner_password_auth.sql",
    "004_tasks_provenance_policies_obligations.sql",
    "005_trace_impact_withdraw_ideas.sql",
    "006_schema_migrations.sql",
]


def _admin_dsn() -> str:
    return os.environ.get("EFER_PARITY_ADMIN_DSN", "")


def _snapshot_schema(conn: psycopg.Connection) -> dict:
    tables = [
        r[0]
        for r in conn.execute(
            """SELECT table_name FROM information_schema.tables
               WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
               ORDER BY table_name"""
        ).fetchall()
    ]
    columns = conn.execute(
        """SELECT table_name, column_name, data_type, is_nullable, column_default
           FROM information_schema.columns
           WHERE table_schema = 'public'
           ORDER BY table_name, column_name"""
    ).fetchall()
    constraints = conn.execute(
        """SELECT t.relname AS tbl, c.contype, pg_get_constraintdef(c.oid) AS def
           FROM pg_constraint c
           JOIN pg_class t ON t.oid = c.conrelid
           JOIN pg_namespace n ON n.oid = c.connamespace
           WHERE n.nspname = 'public'
           ORDER BY tbl, c.contype, def"""
    ).fetchall()
    triggers = conn.execute(
        """SELECT t.relname AS tbl, tg.tgname,
                  pg_get_triggerdef(tg.oid) AS trigger_def,
                  pg_get_functiondef(p.oid) AS func_def
           FROM pg_trigger tg
           JOIN pg_class t ON t.oid = tg.tgrelid
           JOIN pg_namespace n ON n.oid = t.relnamespace
           JOIN pg_proc p ON p.oid = tg.tgfoid
           WHERE n.nspname = 'public' AND NOT tg.tgisinternal
           ORDER BY tbl, tg.tgname"""
    ).fetchall()
    rls_flags = conn.execute(
        """SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
           FROM pg_class c
           JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE n.nspname = 'public' AND c.relkind = 'r'
           ORDER BY c.relname"""
    ).fetchall()
    policies = conn.execute(
        """SELECT tablename, policyname, cmd, roles::text[], qual, with_check
           FROM pg_policies
           WHERE schemaname = 'public'
           ORDER BY tablename, policyname"""
    ).fetchall()
    table_grants = conn.execute(
        """SELECT table_name, privilege_type
           FROM information_schema.role_table_grants
           WHERE table_schema = 'public' AND grantee = 'efer_app'
           ORDER BY table_name, privilege_type"""
    ).fetchall()
    column_grants = conn.execute(
        """SELECT table_name, column_name, privilege_type
           FROM information_schema.column_privileges
           WHERE table_schema = 'public' AND grantee = 'efer_app'
           ORDER BY table_name, column_name, privilege_type"""
    ).fetchall()
    return {
        "tables": tables,
        "columns": columns,
        "constraints": constraints,
        "triggers": triggers,
        "rls_flags": rls_flags,
        "policies": policies,
        "table_grants": table_grants,
        "column_grants": column_grants,
    }


def _require_efer_app_role(conn: psycopg.Connection) -> None:
    exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = 'efer_app'").fetchone()
    if not exists:
        raise RuntimeError("Preconfigured role 'efer_app' is required for parity test (never mutate cluster roles)")


def _seed_legacy_rows(conn: psycopg.Connection) -> tuple[str, str, str]:
    pid = uuid4()
    eid = uuid4()
    digest = "a" * 64
    conn.execute("INSERT INTO projects (id, name) VALUES (%s, %s)", (pid, "Legacy Pre-001"))
    conn.execute(
        "INSERT INTO entities (project_id, id, kind, head_rev) VALUES (%s, %s, %s, 0)",
        (pid, eid, "requirement"),
    )
    conn.execute(
        "INSERT INTO revisions (project_id, entity_id, rev, payload, digest) VALUES (%s, %s, 1, %s, %s)",
        (pid, eid, '{"content":{"title":"Legacy"},"normative_status":"approved"}', digest),
    )
    conn.execute("UPDATE entities SET head_rev = 1 WHERE project_id = %s AND id = %s", (pid, eid))
    conn.execute(
        "INSERT INTO approvals (project_id, entity_id, rev, digest, asserted_by) VALUES (%s, %s, 1, %s, %s)",
        (pid, eid, digest, "legacy-owner"),
    )
    return str(pid), str(eid), digest


def _probe_efer_app_permissions(conn: psycopg.Connection, project_id: str) -> None:
    with conn.transaction():
        conn.execute("SET LOCAL ROLE efer_app")
        conn.execute("SELECT set_config('efer.project_id', %s, true)", (project_id,))
        rows = conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
        assert len(rows) == 6, f"Expected 6 migrations, got {rows}"

        # Forbidden: INSERT into schema_migrations
        try:
            with conn.transaction():
                conn.execute("INSERT INTO schema_migrations (version) VALUES ('forged')")
            raise AssertionError("efer_app must NOT insert into schema_migrations")
        except psycopg.errors.InsufficientPrivilege:
            pass

        # Forbidden: DELETE from entities
        try:
            with conn.transaction():
                conn.execute("DELETE FROM entities WHERE project_id = %s", (project_id,))
            raise AssertionError("efer_app must NOT delete from entities")
        except psycopg.errors.InsufficientPrivilege:
            pass

        # Forbidden: UPDATE kind on entities (only head_rev is granted)
        try:
            with conn.transaction():
                conn.execute("UPDATE entities SET kind = 'idea' WHERE project_id = %s", (project_id,))
            raise AssertionError("efer_app must NOT update entities.kind")
        except psycopg.errors.InsufficientPrivilege:
            pass


def test_schema_parity_clean_vs_migrated() -> None:
    dsn = _admin_dsn()
    if not dsn:
        print("SKIP: EFER_PARITY_ADMIN_DSN not set")
        return

    pre_001_sql = subprocess.check_output(
        ["git", "show", f"{PRE_001_COMMIT}:efer/schema.sql"],
        cwd=REPO_ROOT,
        text=True,
    )
    clean_sql = (EFER_DIR / "schema.sql").read_text(encoding="utf-8")

    db_clean = f"efer_parity_clean_{uuid4().hex[:8]}"
    db_mig = f"efer_parity_mig_{uuid4().hex[:8]}"

    created_dbs: list[str] = []
    try:
        with psycopg.connect(dsn, autocommit=True) as admin:
            _require_efer_app_role(admin)
            for db_name in (db_clean, db_mig):
                admin.execute(f'CREATE DATABASE "{db_name}"')
                created_dbs.append(db_name)

        clean_dsn = psycopg.conninfo.make_conninfo(dsn, dbname=db_clean)
        mig_dsn = psycopg.conninfo.make_conninfo(dsn, dbname=db_mig)

        with psycopg.connect(clean_dsn, autocommit=True) as c_clean:
            c_clean.execute(clean_sql)
            snap_clean = _snapshot_schema(c_clean)

        with psycopg.connect(mig_dsn, autocommit=True) as c_mig:
            c_mig.execute(pre_001_sql)
            pid, eid, digest = _seed_legacy_rows(c_mig)
            for name in MIGRATIONS:
                sql = (EFER_DIR / "migrations" / name).read_text(encoding="utf-8")
                c_mig.execute(sql)
            snap_mig = _snapshot_schema(c_mig)

            # Assert legacy row & approval preserved unchanged
            rev = c_mig.execute(
                "SELECT digest, payload FROM revisions WHERE project_id = %s AND entity_id = %s AND rev = 1",
                (pid, eid),
            ).fetchone()
            assert rev is not None and rev[0] == digest
            app_row = c_mig.execute(
                "SELECT approval_kind, channel FROM approvals WHERE project_id = %s AND entity_id = %s AND rev = 1",
                (pid, eid),
            ).fetchone()
            assert app_row == ("normative_approval", "legacy"), app_row

            # Live role-level probes under efer_app
            _probe_efer_app_permissions(c_mig, pid)

        for key in ("tables", "columns", "constraints", "triggers", "rls_flags", "policies", "table_grants", "column_grants"):
            assert snap_clean[key] == snap_mig[key], (
                f"Schema mismatch in {key}:\nCLEAN={snap_clean[key]}\nMIG={snap_mig[key]}"
            )

        print("SCHEMA_PARITY_PASS")
    finally:
        if created_dbs:
            cleanup_errors: list[str] = []
            try:
                with psycopg.connect(dsn, autocommit=True) as admin:
                    for db_name in created_dbs:
                        try:
                            admin.execute(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)')
                        except Exception as exc:
                            cleanup_errors.append(f"{db_name}: {exc}")
            except Exception as exc:
                cleanup_errors.append(f"admin connect: {exc}")
            if cleanup_errors:
                raise RuntimeError(f"Cleanup failed: {cleanup_errors}")


def test_006_negative_baselines() -> None:
    dsn = _admin_dsn()
    if not dsn:
        print("SKIP: EFER_PARITY_ADMIN_DSN not set")
        return

    pre_001_sql = subprocess.check_output(
        ["git", "show", f"{PRE_001_COMMIT}:efer/schema.sql"],
        cwd=REPO_ROOT,
        text=True,
    )
    mig_006_sql = (EFER_DIR / "migrations" / "006_schema_migrations.sql").read_text(encoding="utf-8")

    db_skip_003 = f"efer_neg_skip003_{uuid4().hex[:8]}"
    db_no_rat = f"efer_neg_norat_{uuid4().hex[:8]}"
    created_dbs: list[str] = []

    try:
        with psycopg.connect(dsn, autocommit=True) as admin:
            _require_efer_app_role(admin)
            for db_name in (db_skip_003, db_no_rat):
                admin.execute(f'CREATE DATABASE "{db_name}"')
                created_dbs.append(db_name)

        # (a) Skip 003 -> schema_migrations must remain empty
        skip_dsn = psycopg.conninfo.make_conninfo(dsn, dbname=db_skip_003)
        with psycopg.connect(skip_dsn, autocommit=True) as conn:
            conn.execute(pre_001_sql)
            for name in MIGRATIONS:
                if name.startswith("003_") or name.startswith("006_"):
                    continue
                conn.execute((EFER_DIR / "migrations" / name).read_text(encoding="utf-8"))
            conn.execute(mig_006_sql)
            count = conn.execute("SELECT count(*) FROM schema_migrations").fetchone()[0]
            assert count == 0, f"Expected 0 stamped migrations when 003 skipped, got {count}"

        # (b) Drop revision_links.rationale -> schema_migrations must remain empty
        norat_dsn = psycopg.conninfo.make_conninfo(dsn, dbname=db_no_rat)
        with psycopg.connect(norat_dsn, autocommit=True) as conn:
            conn.execute(pre_001_sql)
            for name in MIGRATIONS:
                if name.startswith("006_"):
                    continue
                conn.execute((EFER_DIR / "migrations" / name).read_text(encoding="utf-8"))
            conn.execute("ALTER TABLE revision_links DROP COLUMN rationale")
            conn.execute(mig_006_sql)
            count = conn.execute("SELECT count(*) FROM schema_migrations").fetchone()[0]
            assert count == 0, f"Expected 0 stamped migrations when rationale dropped, got {count}"

        print("NEGATIVE_BASELINES_PASS")
    finally:
        if created_dbs:
            cleanup_errors: list[str] = []
            try:
                with psycopg.connect(dsn, autocommit=True) as admin:
                    for db_name in created_dbs:
                        try:
                            admin.execute(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)')
                        except Exception as exc:
                            cleanup_errors.append(f"{db_name}: {exc}")
            except Exception as exc:
                cleanup_errors.append(f"admin connect: {exc}")
            if cleanup_errors:
                raise RuntimeError(f"Cleanup failed: {cleanup_errors}")


if __name__ == "__main__":
    test_schema_parity_clean_vs_migrated()
    test_006_negative_baselines()
    sys.exit(0)
