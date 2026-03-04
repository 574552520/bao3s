"""
爆款复刻3s - FastAPI 主入口

抖音爆款开头视频复刻工具 API 服务
"""
import sys
import json
import asyncio
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse

if getattr(sys, 'frozen', False):
    backend_path = Path(sys.executable).parent / "backend"
    sys.path.insert(0, str(backend_path))
else:
    sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.config import settings, ensure_directories
from backend.database import init_db, close_db
from backend.routers import templates_router, tasks_router, admin_router
from backend.routers.tags import router as tags_router
from backend.websocket.progress import ws_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print(f"正在启动 {settings.APP_NAME} v{settings.APP_VERSION}...")
    print(f"")
    print(f"========== API 配置 ==========")
    print(f"IMAGE_API_BASE_URL: {settings.IMAGE_API_BASE_URL}")
    print(f"IMAGE_MODEL: {settings.IMAGE_MODEL}")
    print(f"VIDEO_API_BASE_URL: {settings.VIDEO_API_BASE_URL}")
    print(f"VIDEO_MODEL: {settings.VIDEO_MODEL}")
    print(f"LLM_MODEL: {settings.LLM_MODEL}")
    print(f"===============================")
    print(f"")
    
    # 确保目录存在
    ensure_directories()
    
    # 初始化数据库
    await init_db()
    print("数据库初始化完成")
    
    yield
    
    # 关闭时执行
    print("正在关闭应用...")
    await close_db()
    print("应用已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    description="""
## 抖音爆款开头复刻工具 API

这是一个帮助用户快速复刻抖音爆款视频开头的工具。

### 主要功能

- **模板管理**: 创建和管理爆款视频模板
- **视频生成**: 用户上传产品图，一键生成爆款视频
- **进度追踪**: 实时查看生成进度

### 模板类型

1. **首帧生成 (first_frame)**: 产品图 → 生成首帧 → 生成视频
2. **首尾帧生成 (first_last_frame)**: 固定一帧，产品图生成另一帧 → 生成视频

### WebSocket 进度推送

连接 `/ws/progress/{task_id}` 订阅特定任务进度
连接 `/ws/progress` 订阅所有任务进度
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS 中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源，生产环境应该限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
app.mount("/storage", StaticFiles(directory=str(settings.STORAGE_DIR)), name="storage")

# 挂载 FlowForge 工作流编辑器 (生产环境)
FLOWFORGE_DIST = settings.BASE_DIR / "flowforge-工作流" / "dist"
if FLOWFORGE_DIST.exists():
    app.mount("/flowforge", StaticFiles(directory=str(FLOWFORGE_DIST), html=True), name="flowforge")

# 挂载前端静态文件 (生产环境)
FRONTEND_DIST = settings.BASE_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="frontend_assets")

# 注册路由
app.include_router(templates_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(tags_router, prefix="/api")


# ============== WebSocket 路由 ==============

@app.websocket("/ws/progress/{task_id}")
async def websocket_task_progress(websocket: WebSocket, task_id: str):
    """订阅特定任务的进度更新"""
    await ws_manager.connect(websocket, task_id)
    try:
        while True:
            # 保持连接，等待服务端推送
            data = await websocket.receive_text()
            # 可以处理客户端发来的消息（如心跳）
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, task_id)


@app.websocket("/ws/progress")
async def websocket_all_progress(websocket: WebSocket):
    """订阅所有任务的进度更新"""
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


@app.websocket("/ws/sync")
async def websocket_sync(websocket: WebSocket):
    """订阅数据同步事件（模板增删改等）"""
    await ws_manager.connect_sync(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect_sync(websocket)


@app.websocket("/ws/collab/{template_id}")
async def websocket_collab(websocket: WebSocket, template_id: str):
    """协同编辑WebSocket - 实时同步模板编辑"""
    # 获取客户端IP和用户信息
    client_host = websocket.client.host if websocket.client else "unknown"
    import time
    user_info = {
        "ip": client_host,
        "nickname": f"用户{client_host.split('.')[-1]}",  # 使用IP最后一段作为昵称
        "connected_at": str(time.time())
    }
    
    await ws_manager.connect_collab(websocket, template_id, user_info)
    
    try:
        while True:
            data = await websocket.receive_text()
            
            if data == "ping":
                await ws_manager.send_personal(websocket, {"type": "pong"})
                continue
            
            # 解析消息
            try:
                message = json.loads(data)
                event_type = message.get("event")
                payload = message.get("data", {})
                
                # 广播给同一房间的其他用户
                if event_type in ["workflow_updated", "cursor_moved", "selection_changed"]:
                    await ws_manager.broadcast_collab_event(
                        template_id,
                        event_type,
                        payload,
                        exclude_ws=websocket  # 不发给自己
                    )
            except json.JSONDecodeError:
                pass
                
    except WebSocketDisconnect:
        ws_manager.disconnect_collab(websocket, template_id)
    except WebSocketDisconnect:
        ws_manager.disconnect_sync(websocket)


# ============== 健康检查 ==============

@app.get("/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


@app.get("/", tags=["系统"])
async def root():
    """根路径 - 返回前端页面或 API 信息"""
    # 如果前端已构建，返回前端页面
    index_file = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if index_file.exists():
        # 添加缓存控制头，防止浏览器缓存导致版本不匹配
        return FileResponse(
            index_file,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    
    # 否则返回 API 信息
    return {
        "message": f"欢迎使用 {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
        "tip": "前端未构建，请运行 cd frontend && npm run build"
    }


# SPA catch-all 路由 (支持 Vue Router history 模式)
@app.get("/{full_path:path}", tags=["系统"])
async def spa_fallback(full_path: str):
    """SPA fallback - 将未匹配的路由返回前端页面"""
    # 排除 API、静态资源、FlowForge 等路径
    if full_path.startswith(("api/", "ws/", "storage/", "assets/", "flowforge/", "docs", "redoc", "openapi.json", "health")):
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    
    # 返回前端 index.html (禁用缓存)
    index_file = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if index_file.exists():
        return FileResponse(
            index_file,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    
    return JSONResponse(status_code=404, content={"detail": "Frontend not built"})


# ============== 错误处理 ==============

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    return JSONResponse(
        status_code=500,
        content={
            "detail": str(exc) if settings.DEBUG else "服务器内部错误",
            "error_code": "INTERNAL_ERROR"
        }
    )


# ============== 开发运行 ==============

if __name__ == "__main__":
    import uvicorn
    from backend import uvicorn_config

    reload_mode = not getattr(sys, 'frozen', False)

    print("=" * 60)
    print(f"启动模式: {'开发模式' if reload_mode else '发布模式'}")
    print(f"请求头大小限制: {uvicorn_config.MAX_HEADER_SIZE // 1024}KB")
    print(f"请求体大小限制: {uvicorn_config.MAX_BODY_SIZE // 1024 // 1024}MB")
    print("=" * 60)

    # 使用 uvicorn.Config + uvicorn.Server 以便设置更多参数
    config = uvicorn.Config(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=reload_mode,
        log_level="info",
        limit_concurrency=uvicorn_config.LIMIT_CONCURRENCY,
        limit_max_requests=uvicorn_config.LIMIT_MAX_REQUESTS,
        timeout_keep_alive=uvicorn_config.TIMEOUT_KEEP_ALIVE,
    )
    
    # 注意：h11_max_incomplete_event_size 需要通过环境变量设置
    # 或者直接修改 uvicorn 的默认值
    import os
    os.environ['H11_MAX_INCOMPLETE_EVENT_SIZE'] = str(uvicorn_config.MAX_HEADER_SIZE)
    
    server = uvicorn.Server(config)
    server.run()
