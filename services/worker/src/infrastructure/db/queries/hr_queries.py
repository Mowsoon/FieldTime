class HRQueries:
    GET_ALL_TECHNICIANS = """
        SELECT id, name, email, base_latitude, base_longitude
        FROM api.technicians
        WHERE is_active = true;
    """

    CREATE_TECHNICIAN = """
        INSERT INTO api.technicians (id, name, email, base_latitude, base_longitude, is_active)
        VALUES (gen_random_uuid(), $1, $2, $3, $4, true)
        ON CONFLICT (email) DO UPDATE
        SET name = EXCLUDED.name,
            base_latitude = EXCLUDED.base_latitude,
            base_longitude = EXCLUDED.base_longitude,
            is_active = true
        RETURNING id, name, email, base_latitude, base_longitude;
    """

    UPDATE_TECHNICIAN = """
        UPDATE api.technicians
        SET name = $1, email = $2, base_latitude = $3, base_longitude = $4
        WHERE id = $5 AND is_active = true
        RETURNING id, name, email, base_latitude, base_longitude;
    """

    DELETE_TECHNICIAN = """
        UPDATE api.technicians
        SET is_active = false
        WHERE id = $1 AND is_active = true;
    """

    GET_TIMESHEETS_PERIOD = """
        SELECT id, tech_id, raw_event_id, action_type, start_time, end_time, status, payload
        FROM api.timesheets
        WHERE tech_id = $1
          AND start_time >= $2::date
          AND start_time < $3::date
        ORDER BY start_time ASC;
    """

    UPSERT_TIMESHEETS_BATCH = """
        INSERT INTO api.timesheets (
            id, tech_id, action_type, start_time, end_time, status, payload
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7::jsonb
        )
        ON CONFLICT (id) DO UPDATE
        SET start_time = EXCLUDED.start_time,
            end_time = EXCLUDED.end_time,
            status = EXCLUDED.status,
            payload = EXCLUDED.payload,
            updated_at = NOW()
        WHERE timesheets.tech_id = EXCLUDED.tech_id
          AND timesheets.status != 'VALIDATED';
    """

    VALIDATE_TIMESHEETS = """
        UPDATE api.timesheets
        SET status = 'VALIDATED',
            updated_at = NOW()
        WHERE tech_id = $1 AND id = ANY($2::uuid[])
          AND status != 'VALIDATED';
    """

    DELETE_TIMESHEETS = """
        DELETE FROM api.timesheets
        WHERE id = ANY($1::uuid[])
          AND status != 'VALIDATED';
    """
