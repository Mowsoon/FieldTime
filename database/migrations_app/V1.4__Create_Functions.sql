CREATE OR REPLACE FUNCTION api.prevent_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Strict append-only constraint violation. UPDATE and DELETE operations are aborted.';
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION api.update_timestamps()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION api.audit_state_mutation()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        INSERT INTO api.audit_log (
            table_name,
            operation,
            old_data,
            new_data,
            changed_by
        ) VALUES (
            TG_TABLE_NAME,
            TG_OP,
            row_to_json(OLD)::JSONB,
            CASE WHEN TG_OP = 'UPDATE' THEN row_to_json(NEW)::JSONB ELSE NULL END,
            COALESCE(current_setting('request.jwt.claims', true)::json->>'tech_id', current_user)
        );
    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;