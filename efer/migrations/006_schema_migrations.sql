BEGIN;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version text PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
);

GRANT SELECT ON schema_migrations TO efer_app;

DO $$
DECLARE
    entities_check text;
    approvals_check text;
    has_001 boolean;
    has_002 boolean;
    has_003 boolean;
    has_004 boolean;
    has_005 boolean;
BEGIN
    SELECT string_agg(pg_get_constraintdef(c.oid), ' ')
      INTO entities_check
      FROM pg_constraint c
      JOIN pg_class t ON t.oid = c.conrelid
      JOIN pg_namespace n ON n.oid = t.relnamespace
     WHERE n.nspname = 'public' AND t.relname = 'entities' AND c.contype = 'c';

    SELECT string_agg(pg_get_constraintdef(c.oid), ' ')
      INTO approvals_check
      FROM pg_constraint c
      JOIN pg_class t ON t.oid = c.conrelid
      JOIN pg_namespace n ON n.oid = t.relnamespace
     WHERE n.nspname = 'public' AND t.relname = 'approvals' AND c.contype = 'c';

    has_001 := coalesce(entities_check, '') LIKE '%decision%'
           AND coalesce(entities_check, '') LIKE '%task%';

    has_002 := to_regclass('public.subjects') IS NOT NULL
           AND to_regclass('public.subject_credentials') IS NOT NULL
           AND to_regclass('public.mandates') IS NOT NULL
           AND EXISTS (
               SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'approvals' AND column_name = 'approval_kind'
           );

    has_003 := EXISTS (
               SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'subjects' AND column_name = 'username'
           )
           AND EXISTS (
               SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'subjects' AND column_name = 'password_hash'
           );

    has_004 := to_regclass('public.task_events') IS NOT NULL
           AND coalesce(entities_check, '') LIKE '%policy%'
           AND coalesce(entities_check, '') LIKE '%acceptance_criterion%'
           AND coalesce(entities_check, '') LIKE '%evidence_obligation%';

    has_005 := coalesce(entities_check, '') LIKE '%idea%'
           AND coalesce(approvals_check, '') LIKE '%withdrawal%'
           AND EXISTS (
               SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'revision_links' AND column_name = 'rationale'
           );

    -- Atomic baseline check: stamp 001..006 ONLY when ALL 5 prerequisites hold.
    IF has_001 AND has_002 AND has_003 AND has_004 AND has_005 THEN
        INSERT INTO schema_migrations (version) VALUES
            ('001_add_decision_and_task_kinds'),
            ('002_authority_subjects_mandates_attestations'),
            ('003_owner_password_auth'),
            ('004_tasks_provenance_policies_obligations'),
            ('005_trace_impact_withdraw_ideas'),
            ('006_schema_migrations')
        ON CONFLICT (version) DO NOTHING;
    END IF;
END;
$$;

COMMIT;
