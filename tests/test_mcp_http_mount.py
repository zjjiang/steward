"""MCP streamable-http 挂载测试。

容器部署时龙虾走 HTTP（/mcp），宿主机 stdio 入口不变。
三条断言：/mcp 能完成 initialize；仪表盘路由没被 mount 吞掉；挂错路径拿不到 MCP。
"""

import pytest
from fastapi.testclient import TestClient

from app.web.server import app

_INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "0"},
    },
}

_HEADERS = {"Accept": "application/json, text/event-stream"}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("STEWARD_DB", str(tmp_path / "steward.db"))
    with TestClient(app) as c:
        yield c


def test_mcp_endpoint_answers_initialize(client):
    resp = client.post("/mcp", json=_INIT, headers=_HEADERS)
    assert resp.status_code in (200, 202)


def test_mount_does_not_shadow_dashboard(client):
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code in (200, 307)


def test_wrong_path_has_no_mcp(client):
    resp = client.post("/mcp/mcp", json=_INIT, headers=_HEADERS)
    assert resp.status_code == 404
