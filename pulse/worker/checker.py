"""Check one URL. No database code here, so it is easy to test."""

import ipaddress
import logging
import socket
import time
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5.0
MAX_REDIRECTS = 5


class BlockedAddressError(Exception):
    pass


@dataclass(frozen=True)
class CheckResult:
    checked_at: datetime
    ok: bool
    status_code: int | None = None
    latency_ms: int | None = None
    error: str | None = None


def create_client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": "pulse-uptime-monitor"},
        # Never reuse connections. We connect to IP addresses, and two sites on
        # the same IP must not share a TLS connection. It also makes every
        # latency include the full connection setup, so they are comparable.
        limits=httpx.Limits(max_keepalive_connections=0),
        # Ignore proxy settings, a proxy would bypass the address check.
        trust_env=False,
    )


def resolve_public(host: str, port: int) -> list[str]:
    """Resolve a host and refuse it if any address is private or internal.

    Without this, a target such as http://169.254.169.254/ (AWS metadata) would
    make Pulse send requests inside its own network (SSRF).
    """
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = list(dict.fromkeys(str(info[4][0]) for info in infos))
    for address in addresses:
        ip = ipaddress.ip_address(address)
        ip = getattr(ip, "ipv4_mapped", None) or ip
        if not ip.is_global or ip.is_multicast:
            raise BlockedAddressError(host)
    return addresses


def _get_status(client: httpx.Client, url: httpx.URL, deadline: float):
    """Send one GET request and return (status code, redirect URL or None)."""
    port = url.port or (443 if url.scheme == "https" else 80)
    addresses = resolve_public(url.host, port)

    for i, address in enumerate(addresses):
        remaining = deadline - time.perf_counter()
        if remaining <= 0:
            raise httpx.ConnectTimeout("deadline exceeded")
        try:
            # Connect to the address we just checked. Letting httpx resolve the
            # name again would allow DNS to answer differently the second time.
            with client.stream(
                "GET",
                url.copy_with(host=address),
                headers={"Host": url.netloc.decode("ascii")},
                extensions={"sni_hostname": url.raw_host.decode("ascii")},
                timeout=remaining,
                follow_redirects=False,
            ) as response:
                # The headers are enough, so the body is never downloaded.
                if response.has_redirect_location:
                    return response.status_code, url.join(response.headers["Location"])
                return response.status_code, None
        except httpx.ConnectError:
            if i == len(addresses) - 1:
                raise
    raise httpx.ConnectError("no addresses")


def check(client: httpx.Client, url: str) -> CheckResult:
    """Check a URL. Failures become a result with an error, never an exception."""
    checked_at = datetime.now(UTC)
    start = time.perf_counter()
    deadline = start + TIMEOUT_SECONDS

    def failed(error: str) -> CheckResult:
        return CheckResult(checked_at=checked_at, ok=False, error=error)

    try:
        next_url: httpx.URL | None = httpx.URL(url)
        for _ in range(MAX_REDIRECTS + 1):
            status_code, next_url = _get_status(client, next_url, deadline)
            if next_url is None:
                return CheckResult(
                    checked_at=checked_at,
                    ok=status_code < 400,
                    status_code=status_code,
                    latency_ms=round((time.perf_counter() - start) * 1000),
                )
        return failed("too many redirects")
    except BlockedAddressError:
        return failed("blocked: private or internal address")
    except socket.gaierror:
        return failed("DNS lookup failed")
    except httpx.TimeoutException:
        return failed("timeout")
    except httpx.HTTPError as err:
        return failed(f"{type(err).__name__}: {err}"[:200])
    except Exception:
        # One strange URL must not stop the checks of all the others.
        logger.exception("Unexpected error while checking %s", url)
        return failed("internal error")
