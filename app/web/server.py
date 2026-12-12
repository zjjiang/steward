"""web 仪表盘入口：`uv run uvicorn app.web.server:app --host 127.0.0.1`。

只读观察窗，只绑回环地址；lifespan 退出时关闭本进程的 FinanceBackend 子进程。
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.finance.backend import close_backend
from app.mcp_server import mcp
from app.web.routes import router

_STATIC_DIR = Path(__file__).resolve().parent / "static"

# MCP streamable-http 子应用（容器部署用；宿主机 stdio 入口仍是 python -m app.mcp_server）。
# mount("/") + 子应用路径 /mcp：精确命中 /mcp；Starlette 不自动跑被挂载子应用的
# lifespan，须在外层 lifespan 显式接力，session manager 才能起来。
_MCP_APP = mcp.http_app(path="/mcp")


@asynccontextmanager
async def _lifespan(server: FastAPI):
    try:
        async with _MCP_APP.lifespan(server):
            yield
    finally:
        await close_backend()


app = FastAPI(title="steward 仪表盘", lifespan=_lifespan)
app.include_router(router)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(_STATIC_DIR / "index.html")


# 必须挂在路由表最后：Starlette 按注册顺序匹配，mount("/") 在前会吞掉其他路由。
app.mount("/", _MCP_APP)
