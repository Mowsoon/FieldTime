-- Trigger: Enforce immutability on telemetry
CREATE TRIGGER prevent_raw_events_mutation
    BEFORE UPDATE OR DELETE ON api.raw_events
    FOR EACH ROW
    EXECUTE FUNCTION api.prevent_mutation();

-- Trigger: Auto-update timestamps on HR modifications
CREATE TRIGGER update_timesheets_timestamp
    BEFORE UPDATE ON api.timesheets
    FOR EACH ROW
    EXECUTE FUNCTION api.update_timestamps();

-- Trigger: Audit trail for any state change on timesheets
CREATE TRIGGER audit_timesheets_changes
    AFTER UPDATE OR DELETE ON api.timesheets
    FOR EACH ROW
    EXECUTE FUNCTION api.audit_state_mutation();


-- Row Level Security for raw_events
-- Ensure the role 'api_user' exists before running this in production
GRANT SELECT, INSERT ON api.raw_events TO api_user;
ALTER TABLE api.raw_events ENABLE ROW LEVEL SECURITY;

CREATE POLICY raw_events_select_policy
    ON api.raw_events
    FOR SELECT
    TO api_user
    USING (
        tech_id = NULLIF(current_setting('request.jwt.claims', true)::json->>'tech_id', '')::uuid
    );

CREATE POLICY raw_events_insert_policy
    ON api.raw_events
    FOR INSERT
    TO api_user
    WITH CHECK (
        tech_id = NULLIF(current_setting('request.jwt.claims', true)::json->>'tech_id', '')::uuid
    );