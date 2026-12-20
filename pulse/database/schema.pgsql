CREATE TABLE IF NOT EXISTS targets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    interval_seconds INT NOT NULL DEFAULT 30,
    enabled BOOL NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS check_results (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    target_id BIGINT NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ok BOOL NOT NULL,
    status_code INT,
    latency_ms INT,
    error TEXT
);

CREATE INDEX IF NOT EXISTS idx_check_results_target_id_checked_at
    ON check_results (target_id, checked_at DESC);
