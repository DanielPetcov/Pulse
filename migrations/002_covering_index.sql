-- The stats query reads only these columns, so with ok and latency_ms in the
-- index it doesn't have to visit the table. See docs/performance.md.
CREATE INDEX idx_check_results_stats
    ON check_results (target_id, checked_at DESC) INCLUDE (ok, latency_ms);

-- The new index can do everything the old one did
DROP INDEX idx_check_results_target_id_checked_at;

-- Postgres can skip the table only for pages that were vacuumed since they
-- were written. By default that waits for 20% new rows, which is more than the
-- last 24 hours of a week, so the most used rows would never benefit.
ALTER TABLE check_results SET (autovacuum_vacuum_insert_scale_factor = 0.02);
