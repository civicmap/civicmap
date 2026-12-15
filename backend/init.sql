-- Schema bazei de date (T06). Rulată automat de containerul Postgres la primul start.
-- Trebuie ținută sincronizată de mână cu modelele din app/models.py.

CREATE TABLE IF NOT EXISTS users (
    id            VARCHAR(36)  PRIMARY KEY,
    email         VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'CETATEAN'
                  CONSTRAINT users_role_check CHECK (role IN ('CETATEAN', 'ADMIN')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
