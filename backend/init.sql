-- Schema bazei de date (T06). Rulată automat de containerul Postgres la primul start.
-- Trebuie ținută sincronizată de mână cu modelele din app/models.py.

CREATE TABLE IF NOT EXISTS users (
    id            VARCHAR(36)  PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'CETATEAN'
                  CONSTRAINT users_role_check CHECK (role IN ('CETATEAN', 'ADMIN')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Istoricul statusurilor raportărilor din ArcGIS (fără FK spre raportare: e în alt sistem).
-- Codurile de status trebuie să fie cele din feature_layer/schema.py (STATUSES).
CREATE TABLE IF NOT EXISTS status_history (
    id               SERIAL       PRIMARY KEY,
    report_global_id VARCHAR(36)  NOT NULL,
    changed_by       VARCHAR(36)  NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    old_status       VARCHAR(20)
                     CONSTRAINT status_history_old_status_check
                     CHECK (old_status IN ('NOUA', 'VALIDATA', 'RESPINSA', 'IN_LUCRU', 'REZOLVATA')),
    new_status       VARCHAR(20)  NOT NULL
                     CONSTRAINT status_history_new_status_check
                     CHECK (new_status IN ('NOUA', 'VALIDATA', 'RESPINSA', 'IN_LUCRU', 'REZOLVATA')),
    note             TEXT,
    changed_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS status_history_report_idx ON status_history (report_global_id, changed_at);
