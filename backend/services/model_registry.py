"""
统一的模型注册系统
支持动态添加、删除、配置各种模型API
"""

from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass
import httpx
import asyncio
from pathlib import Path


@dataclass
class ModelConfig:
    """模型配置"""

    model_id: str  # 模型ID（如 sora-2）
    model_type: str  # 模型类型（video-gen, image-gen, llm）
    api_base_url: str  # API 基础地址
    api_path: str  # API 路径（如 /v1/videos）
    api_key: str  # API 密钥
    request_format: str  # 请求格式（json 或 multipart）
    param_mapping: Dict[str, str]  # 参数映射（前端参数 -> API参数）
    response_id_field: str  # 响应中的ID字段名
    status_path: Optional[str] = None  # 查询状态的路径模板（如 /v1/videos/{id}）
    download_path: Optional[str] = None  # 下载路径模板（如 /v1/videos/{id}/download）
    timeout: int = 300  # 超时时间
    max_retries: int = 3  # 最大重试次数


class UniversalAPIService:
    """
    通用API服务类
    根据模型配置动态处理各种API调用
    """

    def __init__(self, config: ModelConfig):
        self.config = config

    async def generate(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        通用的生成方法

        Args:
            params: 前端传递的参数

        Returns:
            {
                "success": bool,
                "generation_id": str,
                "error": str
            }
        """
        try:
            # 1. 参数映射
            api_params = self._map_params(params)

            # 2. 构建请求
            url = f"{self.config.api_base_url}{self.config.api_path}"
            headers = {"Authorization": f"Bearer {self.config.api_key}"}

            print(f"[UniversalAPI] 请求: {url}")
            print(f"[UniversalAPI] 参数: {api_params}")

            # 3. 发送请求
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                if self.config.request_format == "json":
                    headers["Content-Type"] = "application/json"
                    response = await client.post(url, json=api_params, headers=headers)

                elif self.config.request_format == "multipart":
                    # 处理 multipart/form-data
                    files = {}
                    data = {}

                    # 分离文件和普通字段
                    for key, value in api_params.items():
                        if key.endswith("_file") and isinstance(value, str):
                            # 这是文件路径
                            file_path = Path(value)
                            if file_path.exists():
                                async with open(file_path, "rb") as f:
                                    content = f.read()
                                files[key.replace("_file", "")] = (
                                    file_path.name,
                                    content,
                                )
                        else:
                            data[key] = (
                                str(value) if not isinstance(value, str) else value
                            )

                    response = await client.post(
                        url, data=data, files=files if files else None, headers=headers
                    )

                else:
                    raise ValueError(f"不支持的请求格式: {self.config.request_format}")

                # 4. 处理响应
                if response.status_code != 200:
                    error_text = response.text
                    return {
                        "success": False,
                        "generation_id": None,
                        "error": f"API错误 ({response.status_code}): {error_text}",
                    }

                result = response.json()
                generation_id = result.get(self.config.response_id_field)

                if not generation_id:
                    return {
                        "success": False,
                        "generation_id": None,
                        "error": f"响应缺少ID字段: {self.config.response_id_field}",
                    }

                return {"success": True, "generation_id": generation_id, "error": None}

        except Exception as e:
            import traceback

            traceback.print_exc()
            return {
                "success": False,
                "generation_id": None,
                "error": f"请求异常: {str(e)}",
            }

    async def check_status(self, generation_id: str) -> Dict[str, Any]:
        """
        查询生成状态

        Returns:
            {
                "status": str,  # pending/processing/completed/failed
                "progress": int,  # 0-100
                "result_url": str,  # 完成时的结果URL
                "error": str
            }
        """
        if not self.config.status_path:
            return {
                "status": "unknown",
                "progress": 0,
                "result_url": None,
                "error": "此模型不支持状态查询",
            }

        try:
            # 构建查询URL - 支持路径参数 {id} 和查询参数 ?id={id}
            if "{id}" in self.config.status_path:
                url = f"{self.config.api_base_url}{self.config.status_path.format(id=generation_id)}"
            else:
                # 如果没有 {id} 占位符，假设是查询参数
                url = f"{self.config.api_base_url}{self.config.status_path}?id={generation_id}"

            headers = {"Authorization": f"Bearer {self.config.api_key}"}

            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.get(url, headers=headers)

                if response.status_code != 200:
                    return {
                        "status": "failed",
                        "progress": 0,
                        "result_url": None,
                        "error": f"查询失败: {response.text}",
                    }

                result = response.json()

                # 标准化状态映射
                api_status = result.get("status", "unknown")
                status_map = {
                    "queued": "pending",
                    "pending": "pending",
                    "not_start": "pending",
                    "generating": "processing",
                    "processing": "processing",
                    "in_progress": "processing",
                    "completed": "completed",
                    "succeeded": "completed",
                    "success": "completed",
                    "failed": "failed",
                    "failure": "failed",
                    "error": "failed",
                }

                normalized_status = status_map.get(
                    api_status.lower() if isinstance(api_status, str) else api_status,
                    "processing",
                )

                # 计算进度 - 支持字符串格式 "100%" 和数字格式
                progress = result.get("progress", 0)
                if isinstance(progress, str):
                    try:
                        progress = int(progress.replace("%", ""))
                    except (ValueError, AttributeError):
                        progress = 0

                if normalized_status == "completed":
                    progress = 100
                elif normalized_status == "failed":
                    progress = 0

                # 获取结果URL
                result_url = None
                if normalized_status == "completed":
                    # 尝试多个可能的字段，包括 data.output
                    video = result.get("video")
                    if isinstance(video, dict):
                        result_url = video.get("url")
                    if not result_url:
                        data = result.get("data", {})
                        if isinstance(data, dict):
                            result_url = data.get("output")
                    if not result_url:
                        result_url = (
                            result.get("url")
                            or result.get("output_url")
                            or result.get("result_url")
                        )

                return {
                    "status": normalized_status,
                    "progress": progress,
                    "result_url": result_url,
                    "error": result.get("error")
                    if normalized_status == "failed"
                    else None,
                }

        except Exception as e:
            return {
                "status": "failed",
                "progress": 0,
                "result_url": None,
                "error": f"查询异常: {str(e)}",
            }

    async def download(self, generation_id: str, save_path: str) -> bool:
        """
        下载生成的结果

        Args:
            generation_id: 任务ID
            save_path: 保存路径

        Returns:
            是否成功
        """
        if not self.config.download_path:
            # 没有专用下载接口，尝试从状态查询获取URL
            status = await self.check_status(generation_id)
            if status["result_url"]:
                return await self._download_from_url(status["result_url"], save_path)
            return False

        try:
            url = f"{self.config.api_base_url}{self.config.download_path.format(id=generation_id)}"
            headers = {"Authorization": f"Bearer {self.config.api_key}"}

            async with httpx.AsyncClient(timeout=180, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)

                if response.status_code != 200:
                    print(f"[UniversalAPI] 下载失败: {response.status_code}")
                    return False

                # 保存文件
                Path(save_path).parent.mkdir(parents=True, exist_ok=True)
                with open(save_path, "wb") as f:
                    f.write(response.content)

                print(f"[UniversalAPI] 下载成功: {save_path}")
                return True

        except Exception as e:
            print(f"[UniversalAPI] 下载异常: {e}")
            return False

    async def _download_from_url(self, url: str, save_path: str) -> bool:
        """从URL下载文件"""
        try:
            async with httpx.AsyncClient(timeout=180, follow_redirects=True) as client:
                response = await client.get(url)

                if response.status_code != 200:
                    return False

                Path(save_path).parent.mkdir(parents=True, exist_ok=True)
                with open(save_path, "wb") as f:
                    f.write(response.content)

                return True
        except:
            return False

    def _map_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        参数映射
        将前端参数名映射为API所需的参数名
        """
        api_params = {}

        for frontend_key, api_key in self.config.param_mapping.items():
            if frontend_key in params:
                value = params[frontend_key]

                # 特殊处理：图片参数
                if (
                    frontend_key in ["imageUrl", "image", "reference_image", "images"]
                    and value
                ):
                    # 如果映射到 'images'（数组），需要转换为数组格式
                    if api_key == "images":
                        # Veo/Grok 需要图片URL数组或base64数组
                        if isinstance(value, list):
                            api_params[api_key] = value
                        else:
                            api_params[api_key] = [value]  # 单个图片转为数组
                    else:
                        # 其他情况：标记为文件上传
                        api_params[api_key + "_file"] = value
                else:
                    api_params[api_key] = value

        # 强制添加用户选择的模型名称（允许用户覆盖默认模型）
        if "model" in params and params["model"]:
            api_params["model"] = params["model"]
            print(f"[UniversalAPI] 使用用户选择的模型: {params['model']}")

        return api_params


class ModelRegistry:
    """
    模型注册中心
    管理所有模型的配置
    """

    def __init__(self):
        self._models: Dict[str, ModelConfig] = {}
        self._load_default_models()

    def _load_default_models(self):
        """加载默认模型配置"""
        from backend.config import settings

        # 灵客 Sora-2 视频模型
        self.register(
            ModelConfig(
                model_id="sora-2",
                model_type="video-gen",
                api_base_url=settings.LINGKE_API_BASE_URL or "https://lingkeapi.com",
                api_path="/v1/videos",
                api_key=settings.LINGKE_API_KEY or "",
                request_format="multipart",
                param_mapping={
                    "prompt": "prompt",
                    "imageUrl": "input_reference",
                    "seconds": "seconds",
                    "size": "size",
                    "watermark": "watermark",
                    "private": "private",
                    "style": "style",
                    "model": "model",
                },
                response_id_field="id",
                status_path="/v1/videos/{id}",
                download_path="/v1/videos/{id}/download",
            )
        )

        # 灵客 Sora-2-Pro 视频模型
        self.register(
            ModelConfig(
                model_id="sora-2-pro",
                model_type="video-gen",
                api_base_url=settings.LINGKE_API_BASE_URL or "https://lingkeapi.com",
                api_path="/v1/videos",
                api_key=settings.LINGKE_API_KEY or "",
                request_format="multipart",
                param_mapping={
                    "prompt": "prompt",
                    "imageUrl": "input_reference",
                    "seconds": "seconds",
                    "size": "size",
                    "watermark": "watermark",
                    "private": "private",
                    "style": "style",
                    "model": "model",
                },
                response_id_field="id",
                status_path="/v1/videos/{id}",
                download_path="/v1/videos/{id}/download",
            )
        )

        # Grok 视频模型（视频统一格式）
        self.register(
            ModelConfig(
                model_id="grok-video",
                model_type="video-gen",
                api_base_url=settings.LINGKE_API_BASE_URL or "https://lingkeapi.com",
                api_path="/v1/video/create",
                api_key=settings.LINGKE_API_KEY or "",
                request_format="json",
                param_mapping={
                    "prompt": "prompt",
                    "imageUrl": "images",  # 注意：这是数组
                    "aspectRatio": "aspect_ratio",
                    "size": "size",
                    "model": "model",
                },
                response_id_field="id",
                status_path="/v1/video/query",  # 使用查询参数 ?id={id}
                download_path=None,  # 从状态查询中获取视频URL
            )
        )

        # T8VE0 视频模型（图生视频，Veo）
        self.register(
            ModelConfig(
                model_id="t8veo",
                model_type="video-gen",
                api_base_url=settings.T8VE0_API_BASE_URL or "https://ai.t8star.cn",
                api_path="/v2/videos/generations",
                api_key=settings.T8VE0_API_KEY or "",
                request_format="json",
                param_mapping={
                    "prompt": "prompt",
                    "model": "model",
                    "images": "images",
                    "aspect_ratio": "aspect_ratio",
                    "enhance_prompt": "enhance_prompt",
                },
                response_id_field="task_id",
                status_path="/v2/videos/generations/{id}",
                download_path=None,
            )
        )

    def register(self, config: ModelConfig):
        """注册模型"""
        self._models[config.model_id] = config
        print(f"[ModelRegistry] 注册模型: {config.model_id} ({config.model_type})")

    def unregister(self, model_id: str):
        """注销模型"""
        if model_id in self._models:
            del self._models[model_id]
            print(f"[ModelRegistry] 注销模型: {model_id}")

    def get_config(self, model_id: str) -> Optional[ModelConfig]:
        """获取模型配置"""
        return self._models.get(model_id)

    def get_service(
        self, model_id: str, override_params: Optional[Dict[str, Any]] = None
    ) -> Optional[UniversalAPIService]:
        """
        获取模型服务实例

        Args:
            model_id: 模型ID
            override_params: 覆盖参数（api_key, base_url, api_path等）
        """
        config = self.get_config(model_id)
        if not config:
            return None

        # 如果有覆盖参数，创建新的配置副本
        if override_params:
            from copy import deepcopy

            config = deepcopy(config)

            if "api_key" in override_params and override_params["api_key"]:
                config.api_key = override_params["api_key"]

            if "base_url" in override_params and override_params["base_url"]:
                config.api_base_url = override_params["base_url"].rstrip("/")

            if "api_path" in override_params and override_params["api_path"]:
                config.api_path = override_params["api_path"]

        return UniversalAPIService(config)

    def list_models(self, model_type: Optional[str] = None) -> List[str]:
        """列出所有模型ID"""
        if model_type:
            return [
                m_id
                for m_id, cfg in self._models.items()
                if cfg.model_type == model_type
            ]
        return list(self._models.keys())


# 全局单例
_registry = ModelRegistry()


def get_registry() -> ModelRegistry:
    """获取全局模型注册中心"""
    return _registry
