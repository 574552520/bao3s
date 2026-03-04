"""
routers 包初始化
"""
from backend.routers.templates import router as templates_router
from backend.routers.tasks import router as tasks_router
from backend.routers.admin import router as admin_router

__all__ = ["templates_router", "tasks_router", "admin_router"]
