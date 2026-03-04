"""
services 包初始化

包含:
- 传统 API 服务 (向后兼容)
- 新模块化服务 (延迟加载)
"""
from backend.services.generator import GeneratorService
from backend.services.image_api import ImageAPIService
from backend.services.video_api import VideoAPIService
from backend.services.llm_api import LLMAPIService

__all__ = [
    "GeneratorService",
    "ImageAPIService",
    "VideoAPIService",
    "LLMAPIService",
]
