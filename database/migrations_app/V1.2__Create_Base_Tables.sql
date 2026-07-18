CREATE TABLE api.technicians (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    is_active BOOLEAN DEFAULT true,
    base_latitude DOUBLE PRECISION,
    base_longitude DOUBLE PRECISION
);

CREATE TABLE api.raw_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tech_id UUID NOT NULL REFERENCES api.technicians(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    location GEOGRAPHY(Point, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE api.timesheets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tech_id UUID NOT NULL REFERENCES api.technicians(id) ON DELETE CASCADE,
    raw_event_id UUID REFERENCES api.raw_events(id) ON DELETE SET NULL,
    action_type TEXT NOT NULL,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'VALIDATED', 'MODIFIED', 'DEFAULT_FORFAIT')),
    payload JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by TEXT
);

CREATE TABLE api.audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name TEXT NOT NULL,
    operation TEXT NOT NULL,
    old_data JSONB,
    new_data JSONB,
    changed_by TEXT NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);