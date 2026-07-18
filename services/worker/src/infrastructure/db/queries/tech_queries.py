class TechQueries:
    GET_TECH_ID = """
        SELECT id FROM api.technicians
        WHERE email = $1 AND is_active = true;
    """

    CHECK_LOCK = """
        SELECT 1 FROM api.timesheets
        WHERE tech_id = $1
          AND (start_time::date = $2::date OR end_time::date = $2::date)
          AND status IN ('VALIDATED', 'DEFAULT_FORFAIT')
        LIMIT 1;
    """

    INSERT_EVENT = """
        INSERT INTO api.raw_events (id, tech_id, event_type, payload, location)
        VALUES ($1, $2, $3, $4::jsonb, ST_SetSRID(ST_MakePoint($5, $6), 4326))
        ON CONFLICT (id) DO NOTHING;
    """

    GET_FIELD_STATE = """
        SELECT  event_type,
                payload->>'project_id' as project_id,
                payload->>'timestamp' as timestamp
        FROM api.raw_events
        WHERE tech_id = (SELECT id FROM api.technicians WHERE email = $1 AND is_active = true)
          AND ((payload->>'timestamp')::timestamptz AT TIME ZONE 'UTC')::date = $2::date
        ORDER BY (payload->>'timestamp')::timestamptz ASC;
    """

    FETCH_EVENTS_WINDOW = """
        SELECT id, tech_id, event_type,
               (payload->>'timestamp')::timestamptz AS timestamp,
               payload->>'project_id' AS project_id
        FROM api.raw_events
        WHERE tech_id = $1
          AND (payload->>'timestamp')::timestamptz AT TIME ZONE 'UTC'
              >= ($2::date - INTERVAL '1 day')
          AND (payload->>'timestamp')::timestamptz AT TIME ZONE 'UTC'
              < ($2::date + INTERVAL '2 days')
        ORDER BY (payload->>'timestamp')::timestamptz ASC;
    """

    UPSERT_TIMESHEETS = """
        INSERT INTO api.timesheets (
            tech_id, raw_event_id, action_type, start_time, end_time, payload
        ) VALUES (
            $1, $2, $3, $4, $5, $6::jsonb
        )
        ON CONFLICT (raw_event_id) DO UPDATE
        SET start_time = EXCLUDED.start_time,
            end_time = EXCLUDED.end_time,
            action_type = EXCLUDED.action_type,
            payload = EXCLUDED.payload,
            updated_at = NOW()
        WHERE api.timesheets.status = 'PENDING';
    """

    CHECK_TECH_EXISTS = """
        SELECT EXISTS (
            SELECT 1 FROM api.technicians
            WHERE email = $1 AND is_active = true
        );
    """
