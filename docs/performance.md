# Performance and limits

How much Pulse can handle on a small server, what breaks first, and what I changed after measuring. Measured on 2026-12-30.

## Summary

| Part | Before | After | What limits it now |
|---|---|---|---|
| Stats of all targets (the web page) | about 4 requests/s | **20–33 requests/s** | Database CPU |
| Stats of one target | about 200–290 requests/s | **at least 300 requests/s** | Not reached |
| List of targets | 500–700 requests/s | the same | CPU of the API |
| `/healthz` (no database) | at least 2,000 requests/s | the same | Not reached |
| Worker, healthy sites | 88 checks/s | **about 450 checks/s** | Number of simultaneous checks |
| Worker, sites that time out | 2 checks/s | **10 checks/s** | Number of simultaneous checks |

In practice, with 50 targets and a week of history:

- **About 200 open browser tabs.** Each one loads the stats every 10 seconds, and 20 requests/s were still fast. Before, about 40 tabs were enough to overload it.
- **2,100 sites checked every 30 seconds**, 100 of them dead. The real intervals were 31.4 s (median) and 34.4 s (worst).
- **About 300 dead sites** at a 30 second interval (10 checks/s × 30 s). This is calculated, not tested as a schedule. Before, it was 60.

## How it was measured

Everything can be repeated with `performance/run.py`, which needs only Docker, Python and openssl:

```bash
python performance/run.py api        # requests per second of each endpoint
python performance/run.py worker     # checks per second, healthy and dead sites
python performance/run.py schedule   # real intervals with 2,100 sites
python performance/run.py data       # response time as the history grows
```

- **Size:** all Pulse containers share 2 CPU threads of one core, like the 2 vCPUs of the planned `t3.small`. Memory is limited to 512 MB for the API and for Postgres, and 256 MB for the worker.
- **Load:** k6 sends a fixed number of requests per second for 8 seconds per level, from other CPUs. A fixed rate keeps coming when the server slows down, so overload becomes visible.
- **Data:** 50 targets with 20,160 checks each, which is 7 days at 30 seconds: about 1 million rows.
- **Monitored sites:** a fake HTTPS site that answers after 100 ms or never. No real site received any load.

**How far to trust the numbers:** this is a laptop (Intel i5-1245U), not a server, and both the API and its load ran on it. Near a limit, repeated runs differed by 20% or more, so treat the results as sizes, not exact values. A real `t3.small` is probably slower, and it also limits sustained CPU use. Prometheus and Grafana were not running during the tests.

## Finding 1: the web page was the weakest part

I expected the worker to reach its limit first. It was the stats query instead.

| Requests/s sent | p95 before | p95 after |
|---|---|---|
| 2 | 218 ms | 47 ms |
| 5 | 2,371 ms | 32 ms |
| 10 | 60% failed | 33 ms |
| 20 | 100% failed | 28 ms |
| 40 | 100% failed | 2,416 ms (33 of 40 answered) |

**Cause:** the query joined every check of the last 24 hours, about 144,000 rows, and sorted them all together. `EXPLAIN ANALYZE` showed Postgres reading the whole table and sorting on disk.

**What I tried**, with 1 million rows. The last two rows were compared in alternating runs:

| Change | 24 hours | 7 days |
|---|---|---|
| More memory for sorting | no real change | not tested |
| A larger index, same query | no gain | no gain |
| Query calculates each target separately, old index | no change (207 ms) | 958 → 391 ms |
| **Both the new query and the larger index** | **207 → 56 ms** | **978 → 381 ms** |

Neither half was enough for the 24 hour view. The new query lets Postgres go through the index target by target, and the index now contains `ok` and `latency_ms`, so it doesn't need the table at all (`migrations/002_covering_index.sql`). It replaces the old index and costs 9 MB more per million rows.

**A detail that matters in production:** Postgres can only skip the table for pages that were vacuumed after they were written. By default that happens after 20% new rows, but the last 24 hours are only 14% of a week. The migration lowers it to 2%. The tests ran right after a vacuum, so they show the best case.

## Finding 2: the worker was waiting, not working

A check mostly waits for the network. With 10 checks at once and a 5 second timeout, the worker can handle 10 / 5 = 2 dead sites per second, and that is exactly what I measured.

| Checks at once | Healthy sites | Median latency it reports | Dead sites |
|---|---|---|---|
| 10 (before) | 88–90/s | 110–114 ms | 2/s |
| **50 (new default)** | **about 450/s** | **108 ms** | **10/s** |
| 100 | 630–760/s | 123–139 ms | 20/s |
| 200 | 415/s | 436 ms | 39/s |

More is not always better. The site always answers after 100 ms, but with 200 checks at once the worker is so busy that it reports 436 ms, and it finishes fewer healthy checks than with 50. **A monitoring tool that is overloaded reports problems that don't exist.** That is why the default is 50. `WORKER_CONCURRENCY` changes it.

## Finding 3: Postgres ran out of shared memory

While loading 5 million rows, `VACUUM` failed with `could not resize shared memory segment: No space left on device`. Docker gives a container 64 MB of shared memory, and Postgres needs more for parallel work. `compose.yaml` now sets 256 MB. Without a test at this size, this would have appeared only after months in production.

## Finding 4: growth is manageable

Median of 10 requests, with 7 days of history per target:

| Targets | Checks | Table and indexes | Stats of all | Stats of one | Latest checks |
|---|---|---|---|---|---|
| 5 | 100,800 | 13 MB | 12 ms | 3 ms | 3 ms |
| 50 | 1,008,000 | 126 MB | 40 ms | 3 ms | 3 ms |
| 250 | 5,040,000 | 631 MB | 144 ms | 2 ms | 2 ms |

Views of one target stay fast, because the index leads straight to its rows. The stats of all targets grow with the number of targets. The nightly cleanup keeps the history at 7 days, so the table stops growing.

## A mistake worth remembering

At first the worker seemed to stop at about 440 checks per second. But it used less than one CPU, so something else had to be the limit: **the fake site was using 100% of its only CPU, and I was measuring my own test tool.** With a faster fake site, the worker reached up to 760. The scripts now record the CPU use of the fake site too.

## Known limits

- **One slow site delays the others.** The worker checks in batches and saves when the whole batch is done, so a dead site can delay the next round by up to 5 seconds. That explains the 31–34 second intervals. Scheduling each target on its own would fix it.
- **Only one worker can run.** Two would check every target twice. `SELECT ... FOR UPDATE SKIP LOCKED` would let them share the work.
- **The page recalculates the stats for every visitor.** If 20 requests/s is not enough, caching the result for a few seconds is the next step. I left it out because it would show old data without being needed yet.
- **Everything is on one server,** so if it fails, monitoring stops. Something outside should check Pulse itself.
