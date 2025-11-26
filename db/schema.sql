-- ============================
-- USERS TABLE
-- ============================

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'   
);


-- ============================
-- SERVERS TABLE
-- ============================

CREATE TABLE servers (
    id SERIAL PRIMARY KEY,
    ip INET UNIQUE NOT NULL,   
    recording_url TEXT,
    alias TEXT
);


-- ============================
-- SERVER EXTENSION CALL DATA
-- (MULTISTAGE CALL EVENTS)
-- ============================

CREATE TABLE calls (
    id SERIAL PRIMARY KEY,

    server_id INTEGER REFERENCES servers(id) ON DELETE SET NULL,

    number TEXT NOT NULL,
    transcription TEXT,
    stage TEXT,
    response_category TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    extension TEXT,
    list_id TEXT,
    client_id TEXT
);

