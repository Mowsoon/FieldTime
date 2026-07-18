-- ==============================================================================
-- Migration   : V1.6
-- Description : EntraID Worker Identity (Grants only)
-- ==============================================================================

-- 1. Authorize the identity to access the database
GRANT CONNECT ON DATABASE fieldtime TO "id-fieldtime-prod";

-- 2. Grant the identity the necessary permissions
GRANT USAGE ON SCHEMA api TO "id-fieldtime-prod";

-- 3. Grant the identity CRUD permissions on the tables
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA api TO "id-fieldtime-prod";

-- 4. Grant the identity CRUD permissions on the potential future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA api 
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "id-fieldtime-prod";

-- 5. Grant the identity the sequence permissions
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA api TO "id-fieldtime-prod";
ALTER DEFAULT PRIVILEGES IN SCHEMA api 
GRANT USAGE, SELECT ON SEQUENCES TO "id-fieldtime-prod";