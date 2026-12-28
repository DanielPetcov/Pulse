"""The worker process: python -m pulse.worker"""

import logging
import signal
import threading
from concurrent.futures import ThreadPoolExecutor

import httpx
import psycopg
from psycopg_pool import ConnectionPool

from pulse.config import Config

from .checker import check, create_client
from .repository import WorkerRepository

logger = logging.getLogger("pulse.worker")

MAX_CONCURRENT_CHECKS = 10
TICK_SECONDS = 1.0


def run_once(
    pool: ConnectionPool, executor: ThreadPoolExecutor, client: httpx.Client
) -> int:
    """Check every target that is due and return how many there were."""
    with pool.connection() as conn:
        targets = WorkerRepository(conn).get_due_targets()
    if not targets:
        return 0

    # No database connection is held while waiting for the websites.
    checks = executor.map(lambda target: check(client, target["url"]), targets)
    results = [
        (target["id"], result) for target, result in zip(targets, checks, strict=True)
    ]

    with pool.connection() as conn:
        WorkerRepository(conn).save_results(results)

    for target_id, result in results:
        logger.info(
            "target=%s ok=%s status=%s latency_ms=%s error=%s",
            target_id,
            result.ok,
            result.status_code,
            result.latency_ms,
            result.error,
        )
    return len(results)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if not Config.DATABASE_URL:
        raise SystemExit("DATABASE_URL is not configured")

    # docker stop sends SIGTERM, Ctrl+C sends SIGINT. Both only set a flag, so
    # the current batch is finished and saved before the process exits.
    stop = threading.Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stop.set())

    with (
        ConnectionPool(
            Config.DATABASE_URL,
            min_size=1,
            max_size=1,
            timeout=5,
            open=True,
            check=ConnectionPool.check_connection,
        ) as pool,
        ThreadPoolExecutor(max_workers=MAX_CONCURRENT_CHECKS) as executor,
        create_client() as client,
    ):
        logger.info("Worker started")
        while not stop.is_set():
            try:
                run_once(pool, executor, client)
            except psycopg.OperationalError as err:
                logger.warning("Database unavailable, retrying: %s", err)
            stop.wait(TICK_SECONDS)
    logger.info("Worker stopped")


if __name__ == "__main__":
    main()
