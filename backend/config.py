"""
应用配置管理
"""

import sys
import os
import shutil
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


def get_base_dir():
    """获取程序基础目录"""
    if getattr(sys, "frozen", False):
        # 打包后：使用 exe 所在目录
        return Path(sys.executable).parent
    else:
        # 开发时：使用项目目录（backend 的父目录）
        return Path(__file__).parent.parent


def check_and_create_env():
    """检查 .env 文件是否存在，不存在则从 .env.example 创建"""
    base_dir = get_base_dir()
    env_file = base_dir / ".env"
    env_example = base_dir / ".env.example"

    if not env_file.exists():
        if env_example.exists():
            shutil.copy(env_example, env_file)
            print("=" * 60)
            print("[WARN] .env 文件已自动创建，请编辑填入 API 密钥！")
            print(f"       配置文件路径: {env_file}")
            print("=" * 60)
        else:
            print("=" * 60)
            print("[ERROR] 未找到 .env 和 .env.example 配置文件！")
            print(f"       请在 {base_dir} 目录下创建 .env 文件")
            print("=" * 60)


check_and_create_env()


class Settings(BaseSettings):
    """应用设置"""

    APP_NAME: str = "爆款复刻3s"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    BASE_DIR: Path = get_base_dir()
    DATA_DIR: Path = BASE_DIR / "data"

    @property
    def DATABASE_URL(self) -> str:
        db_path = self.DATA_DIR / "app.db"
        return f"sqlite+aiosqlite:///{db_path.as_posix()}"

    STORAGE_DIR: Path = BASE_DIR / "storage"
    UPLOADS_DIR: Path = STORAGE_DIR / "uploads"
    OUTPUTS_DIR: Path = STORAGE_DIR / "outputs"
    TEMPLATES_DIR: Path = STORAGE_DIR / "templates"

    IMAGE_API_BASE_URL: str = ""
    IMAGE_API_KEY: str = ""
    IMAGE_MODEL: str = "nano-banana-2"

    VIDEO_API_BASE_URL: str = ""
    VIDEO_API_KEY: str = ""
    VIDEO_MODEL: str = "veo3.1-fast"

    # T8VE0视频API配置（图生视频）
    T8VE0_API_BASE_URL: str = ""
    T8VE0_API_KEY: str = ""
    T8VE0_VIDEO_MODEL: str = "veo3.1"

    # 灵客视频API配置（Sora2等）
    LINGKE_API_BASE_URL: str = ""
    LINGKE_API_KEY: str = ""
    LINGKE_VIDEO_MODEL: str = "sora-2"

    LLM_API_BASE_URL: str = ""
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gemini-3-pro-preview"

    MAX_CONCURRENT_TASKS: int = 5
    TASK_TIMEOUT: int = 600

    DEFAULT_VIDEO_ASPECT_RATIO: str = "9:16"
    DEFAULT_VIDEO_DURATION: int = 3

    DISABLE_PROXY_FOR_DOWNLOADS: bool = True

    class Config:
        env_file = get_base_dir() / ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()


def ensure_directories():
    """确保所有必要的目录存在"""
    settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    settings.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    settings.TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

    data_dir = settings.BASE_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
