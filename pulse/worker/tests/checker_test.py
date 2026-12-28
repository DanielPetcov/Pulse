import socket
from types import SimpleNamespace

import httpx
import pytest

from pulse.worker import checker


@pytest.fixture
def public_dns(monkeypatch):
    monkeypatch.setattr(checker, "resolve_public", lambda host, port: ["93.184.215.14"])


def run(handler, url="https://site.test/health"):
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        return checker.check(client, url)


def patch_getaddrinfo(monkeypatch, function):
    # Replace the module only inside checker.py. Patching socket.getaddrinfo
    # itself would also break DNS for the database pool's threads.
    fake = SimpleNamespace(
        getaddrinfo=function,
        gaierror=socket.gaierror,
        SOCK_STREAM=socket.SOCK_STREAM,
    )
    monkeypatch.setattr(checker, "socket", fake)


def fake_dns(monkeypatch, *addresses):
    infos = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, 80)) for a in addresses]
    patch_getaddrinfo(monkeypatch, lambda *a, **kw: infos)


@pytest.mark.parametrize(
    ("status", "ok"), [(200, True), (204, True), (404, False), (500, False)]
)
def test_status_codes(public_dns, status, ok):
    result = run(lambda request: httpx.Response(status))

    assert result.ok is ok
    assert result.status_code == status
    assert result.latency_ms is not None
    assert result.error is None


def test_connects_to_the_checked_address_with_the_original_host(public_dns):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200)

    run(handler, "https://site.test:8443/health?x=1")

    assert str(seen[0].url) == "https://93.184.215.14:8443/health?x=1"
    assert seen[0].headers["Host"] == "site.test:8443"
    assert seen[0].extensions["sni_hostname"] == "site.test"


def test_timeout(public_dns):
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)

    result = run(handler)

    assert (result.ok, result.error) == (False, "timeout")


def test_dns_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise socket.gaierror("unknown host")

    patch_getaddrinfo(monkeypatch, fail)

    assert run(lambda request: httpx.Response(200)).error == "DNS lookup failed"


def test_unexpected_error_becomes_a_result(public_dns):
    def handler(request):
        raise RuntimeError("bug")

    result = run(handler)

    assert (result.ok, result.error) == (False, "internal error")


def test_follows_redirects(public_dns):
    def handler(request):
        if request.url.path == "/health":
            return httpx.Response(301, headers={"Location": "/new"})
        return httpx.Response(200)

    result = run(handler)

    assert (result.ok, result.status_code) == (True, 200)


def test_redirect_loop(public_dns):
    result = run(lambda request: httpx.Response(302, headers={"Location": "/health"}))

    assert (result.ok, result.error) == (False, "too many redirects")


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.5",
        "172.18.0.2",
        "192.168.1.1",
        "100.64.0.1",
        "169.254.169.254",
        "0.0.0.0",
        "224.0.0.1",
        "::1",
        "fd00::1",
        "::ffff:127.0.0.1",
    ],
)
def test_internal_addresses_are_blocked(monkeypatch, address):
    # One bad address is enough, even next to a public one
    fake_dns(monkeypatch, "93.184.215.14", address)

    def handler(request):
        raise AssertionError("a request was sent")

    assert run(handler).error == "blocked: private or internal address"


def test_redirect_to_an_internal_address_is_blocked(monkeypatch):
    def getaddrinfo(host, port, **kwargs):
        address = "93.184.215.14" if host == "site.test" else host
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, port))]

    patch_getaddrinfo(monkeypatch, getaddrinfo)
    location = {"Location": "http://169.254.169.254/latest/meta-data/"}

    result = run(lambda request: httpx.Response(302, headers=location))

    assert result.error == "blocked: private or internal address"
