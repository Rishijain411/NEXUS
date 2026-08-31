-- NEXUS PostgreSQL initialization script
-- Run automatically by docker-entrypoint-initdb.d on first startup.
-- Creates the nexus_app role if it doesn't exist and enables PostGIS.

-- Enable PostGIS extension (requires postgis/postgis image)
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;

-- Create application schema
CREATE SCHEMA IF NOT EXISTS nexus;

-- Set default search path
ALTER DATABASE nexus SET search_path TO nexus, public;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'NEXUS database initialized with PostGIS %', PostGIS_Version();
END $$;
