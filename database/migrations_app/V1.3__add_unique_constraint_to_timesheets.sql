ALTER TABLE api.timesheets
ADD CONSTRAINT timesheets_raw_event_id_key UNIQUE (raw_event_id);