# Notes

## Does the index help? (step 5.4)

> These numbers are for the first version of the query and index. Both were improved later, see [performance.md](performance.md).

`check_results` has an index on `(target_id, checked_at DESC)`. I ran the stats query from `pulse/checks/repository.py` with `EXPLAIN ANALYZE`, with and without it.

Setup: Postgres 15 in Docker, 10 targets with one check per minute for 7 days (100,800 rows), 24 hour window, `VACUUM ANALYZE` first, 3 runs each.

| Query | With index | Without index |
|---|---|---|
| Stats of one target | 2.0–2.6 ms | 17.6–18.8 ms |
| Stats of all targets | 24–31 ms | 93–118 ms |

- **One target:** Postgres uses the index to read only that target's last 24 hours. Without it, it reads the whole table (`Seq Scan`), so the time grows with the total history.
- **All targets:** Postgres reads the whole table for the averages even with the index, because the window covers one row in seven and one pass is cheaper than many jumps. The gain comes from finding each target's last check: one short index lookup per target instead of one table scan per target.
- **The cost:** every insert also updates the index. That is worth it here, because a target is written once per interval but its history is read on every page refresh and every worker tick.
