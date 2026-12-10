"""아웃바운드 연결 고정 테스트 ([S74] — 검증한 주소로만 연결, DNS 리바인딩 봉합).

외부 네트워크 접근 0 — 로컬 스레드 http.server(127.0.0.1 · 포트 0)와 몽키패치만 쓴다.
"""
from __future__ import annotations

import http.server
import socket
import threading

import pytest

from services import net_safety, web_embed_service


def _gai(ips):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0)) for ip in ips]


class _Handler(http.server.BaseHTTPRequestHandler):
    seen_hosts: list = []

    def do_GET(self):  # noqa: N802
        _Handler.seen_hosts.append(self.headers.get("Host"))
        body = b"<html><head><title>pinned</title></head></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # noqa: ANN002
        pass


@pytest.fixture()
def local_server():
    _Handler.seen_hosts = []
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield srv.server_address[1]
    finally:
        srv.shutdown()
        srv.server_close()
        t.join(timeout=5)


def test_assert_public_host_returns_deduped_addrs(monkeypatch):
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **k: _gai(["93.184.215.14", "93.184.215.14", "8.8.8.8"])
    )
    assert net_safety.assert_public_host("x.test") == ["93.184.215.14", "8.8.8.8"]


def test_assert_public_host_blocked_mixed_raises(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _gai(["8.8.8.8", "10.0.0.1"]))
    with pytest.raises(net_safety.UnsafeHostError):
        net_safety.assert_public_host("x.test")


def test_connects_to_pinned_addr_with_original_host_header(monkeypatch, local_server):
    port = local_server
    monkeypatch.setattr(net_safety, "assert_public_host", lambda host: ["127.0.0.1"])
    # 호스트명 해석이 시도되면 실패하게 — 고정 연결은 이름을 다시 풀지 않는다.
    real_gai = socket.getaddrinfo

    def _no_resolve(host, *a, **k):
        if host != "127.0.0.1":  # IP 리터럴(숫자 변환)만 허용 — 호스트명 해석 시도는 실패
            raise AssertionError("connect must not resolve names")
        return real_gai(host, *a, **k)

    monkeypatch.setattr(socket, "getaddrinfo", _no_resolve)
    result = web_embed_service.fetch_preview(f"http://pinned.test:{port}/")
    assert result is not None
    assert _Handler.seen_hosts == [f"pinned.test:{port}"]


def test_rebinding_connects_only_to_first_resolution(monkeypatch):
    calls = {"gai": 0}
    answers = [["93.184.215.14"], ["127.0.0.1"]]

    def fake_gai(*a, **k):
        i = min(calls["gai"], 1)
        calls["gai"] += 1
        return _gai(answers[i])

    attempted = []

    def fake_cc(address, timeout=None, source_address=None):
        attempted.append(address)
        raise OSError("blocked in test")

    monkeypatch.setattr(socket, "getaddrinfo", fake_gai)
    monkeypatch.setattr(socket, "create_connection", fake_cc)
    with pytest.raises(Exception):
        web_embed_service.fetch_preview("http://rebind.test:8080/")
    assert calls["gai"] == 1  # hop당 해석 1회
    assert attempted == [("93.184.215.14", 8080)]


def test_https_wraps_with_original_hostname(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _gai(["93.184.215.14"]))
    attempted = []

    class _Sock:
        def setsockopt(self, *a):  # noqa: ANN002
            pass

        def close(self):
            pass

    monkeypatch.setattr(
        socket, "create_connection", lambda addr, timeout=None, source_address=None: attempted.append(addr) or _Sock()
    )
    wrapped = {}

    def fake_wrap(self, sock, **kw):  # noqa: ANN001
        wrapped.update(kw)
        raise OSError("stop after wrap")

    import ssl

    monkeypatch.setattr(ssl.SSLContext, "wrap_socket", fake_wrap)
    with pytest.raises(Exception):
        web_embed_service.fetch_preview("https://secure.test/")
    assert attempted == [("93.184.215.14", 443)]
    assert wrapped.get("server_hostname") == "secure.test"


def test_no_proxy_even_with_env(monkeypatch, local_server):
    port = local_server
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9")
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:9")
    monkeypatch.setattr(net_safety, "assert_public_host", lambda host: ["127.0.0.1"])
    result = web_embed_service.fetch_preview(f"http://pinned.test:{port}/")
    assert result is not None
    assert _Handler.seen_hosts == [f"pinned.test:{port}"]
