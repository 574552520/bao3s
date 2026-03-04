"""
图像生成 API 服务
模型: nano-banana-2

基于 banana edit.txt API 规范实现
端点: /v1/images/edits
方法: POST (multipart/form-data)
"""
import asyncio
import httpx
import aiofiles
from typing import Optional, Dict, Any, List
from pathlib import Path

from backend.config import settings


class ImageAPIService:
    """图像生成 API 服务 - nano-banana"""
    
    def __init__(self):
        self.base_url = settings.IMAGE_API_BASE_URL.rstrip('/')
        self.api_key = settings.IMAGE_API_KEY
        self.model = settings.IMAGE_MODEL  # nano-banana-2
        self.timeout = 180  # 图像生成可能需要较长时间
        self.max_retries = 3  # 最大重试次数（针对 5xx 错误）
    
    async def generate_image(
        self,
        prompt: str,
        reference_image_path: Optional[str] = None,
        aspect_ratio: str = "9:16",
        image_size: str = "2K",
        response_format: str = "url",
        model: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图像
        
        Args:
            prompt: 图像生成提示词
            reference_image_path: 参考图片路径（产品图）
            aspect_ratio: 宽高比，默认 9:16
            image_size: 图片尺寸 (1K/2K/4K)，仅 nano-banana-2 支持
            response_format: 返回格式 (url 或 b64_json)
            model: 模型名称 (可选，覆盖默认配置)
            **kwargs: 其他参数
            
        Returns:
            {
                "success": bool,
                "image_url": str,  # 生成的图片URL
                "error": str  # 错误信息（如果有）
            }
        """
        if not self.base_url or not self.api_key:
            return {
                "success": False,
                "image_url": None,
                "error": "API 配置缺失：请在 .env 中设置 IMAGE_API_BASE_URL 和 IMAGE_API_KEY"
            }
        
        # 检查 prompt 是否为空
        if not prompt or not prompt.strip():
            return {
                "success": False,
                "image_url": None,
                "error": "提示词为空：请检查 LLM 是否正确返回了提示词，或模板中是否配置了默认提示词"
            }
        
        # 使用传入的模型或默认模型
        use_model = model if model else self.model
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # 准备 multipart/form-data 数据
                data = {
                    "model": use_model,
                    "prompt": prompt,
                    "aspect_ratio": aspect_ratio,
                    "response_format": response_format,
                }
                
                # 如果是 nano-banana-2，支持 image_size
                if "nano-banana-2" in use_model or "nano-banana-hd" in use_model:
                    data["image_size"] = image_size
                
                files = {}
                
                # 如果有参考图片，以文件形式上传
                if reference_image_path:
                    image_path = Path(reference_image_path)
                    if image_path.exists():
                        async with aiofiles.open(image_path, 'rb') as f:
                            image_content = await f.read()
                        
                        # 确定 MIME 类型
                        suffix = image_path.suffix.lower()
                        mime_types = {
                            '.jpg': 'image/jpeg',
                            '.jpeg': 'image/jpeg',
                            '.png': 'image/png',
                            '.webp': 'image/webp',
                            '.gif': 'image/gif'
                        }
                        mime_type = mime_types.get(suffix, 'image/jpeg')
                        
                        files["image"] = (image_path.name, image_content, mime_type)
                    else:
                        return {
                            "success": False,
                            "image_url": None,
                            "error": f"参考图片不存在: {reference_image_path}"
                        }
                
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                }
                
                # 发送请求到 /v1/images/edits（带重试）
                api_url = f"{self.base_url}/v1/images/edits"
                print(f"[ImageAPI] 正在调用图像生成 API: {api_url}")
                print(f"[ImageAPI] Model: {use_model}, Prompt: {prompt[:100]}...")
                
                response = None
                last_error = None
                for attempt in range(self.max_retries):
                    try:
                        response = await client.post(
                            api_url,
                            data=data,
                            files=files if files else None,
                            headers=headers
                        )

                        print(f"[ImageAPI] 响应状态: {response.status_code} (尝试 {attempt + 1}/{self.max_retries})")

                        if response.status_code >= 500:
                            error_text = response.text or "(空响应)"
                            print(f"[ImageAPI] 服务端错误，准备重试: {error_text[:200]}")
                            last_error = f"API 服务端错误 ({response.status_code}): {error_text[:200]}"
                            if attempt < self.max_retries - 1:
                                await asyncio.sleep(2 * (attempt + 1))
                                continue
                            else:
                                return {
                                    "success": False,
                                    "image_url": None,
                                    "error": f"{last_error} (已重试 {self.max_retries} 次)"
                                }

                        if response.status_code != 200:
                            error_text = response.text or "(空响应)"
                            print(f"[ImageAPI] 错误响应: {error_text}")
                            return {
                                "success": False,
                                "image_url": None,
                                "error": f"API 错误 ({response.status_code}): {error_text}"
                            }

                        break

                    except (httpx.TimeoutException, httpx.NetworkError, httpx.ProtocolError) as e:
                        error_type = type(e).__name__
                        error_msg = str(e) if str(e).strip() else str(e.args) if e.args else "网络错误"
                        last_error = f"{error_type}: {error_msg}"
                        print(f"[ImageAPI] {last_error} (尝试 {attempt + 1}/{self.max_retries})")
                        if attempt < self.max_retries - 1:
                            delay = 3 * (attempt + 1)
                            print(f"[ImageAPI] 等待 {delay} 秒后重试...")
                            await asyncio.sleep(delay)
                            continue
                        return {
                            "success": False,
                            "image_url": None,
                            "error": f"网络错误 (已重试 {self.max_retries} 次): {error_type}"
                        }
                
                # 确保有响应
                if response is None:
                    return {
                        "success": False,
                        "image_url": None,
                        "error": last_error or "未知错误：未收到响应"
                    }
                
                result = response.json()
                print(f"[ImageAPI] 成功响应: {result}")
                
                # 解析响应 - 根据 DALL-E 格式，结果在 data 数组中
                if "data" in result and len(result["data"]) > 0:
                    image_data = result["data"][0]
                    
                    if response_format == "url":
                        image_url = image_data.get("url")
                    else:
                        # b64_json 格式
                        image_url = image_data.get("b64_json")
                    
                    if image_url:
                        return {
                            "success": True,
                            "image_url": image_url,
                            "error": None
                        }
                
                return {
                    "success": False,
                    "image_url": None,
                    "error": f"API 返回格式异常: {result}"
                }
                
        except httpx.HTTPError as e:
            error_type = type(e).__name__
            error_msg = str(e) if str(e).strip() else str(e.args) if e.args else "连接失败"
            return {
                "success": False,
                "image_url": None,
                "error": f"HTTP 错误 ({error_type}): {error_msg}"
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_type = type(e).__name__
            error_msg = str(e) if str(e).strip() else str(e.args) if e.args else "未知错误"
            return {
                "success": False,
                "image_url": None,
                "error": f"未知错误 ({error_type}): {error_msg}"
            }
    
    async def download_image(self, image_url: str, save_path: str, max_retries: int = 3) -> bool:
        """
        下载生成的图片到本地（支持重试）

        Args:
            image_url: 图片URL
            save_path: 本地保存路径
            max_retries: 最大重试次数

        Returns:
            是否成功
        """
        last_error = None

        for attempt in range(max_retries):
            try:
                # 禁用代理以确保外部图片能正常下载
                async with httpx.AsyncClient(timeout=120, trust_env=not settings.DISABLE_PROXY_FOR_DOWNLOADS) as client:
                    print(f"[ImageAPI] 正在下载图片 (尝试 {attempt + 1}/{max_retries}): {image_url}")

                    response = await client.get(image_url)
                    response.raise_for_status()

                    save_file = Path(save_path)
                    save_file.parent.mkdir(parents=True, exist_ok=True)

                    async with aiofiles.open(save_file, 'wb') as f:
                        await f.write(response.content)

                    print(f"[ImageAPI] 图片已保存到: {save_path}")
                    return True

            except Exception as e:
                last_error = e
                print(f"[ImageAPI] 下载图片失败 (尝试 {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    wait_time = 5 * (attempt + 1)  # 递增等待时间
                    print(f"[ImageAPI] 等待 {wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)

        print(f"[ImageAPI] 下载图片最终失败: {last_error}")
        import traceback
        traceback.print_exc()
        return False


# 创建全局实例
_image_service = ImageAPIService()


# 便捷函数
async def generate_image_async(
    prompt: str,
    reference_image_path: Optional[str] = None,
    aspect_ratio: str = "9:16",
    image_size: str = "2K",
    response_format: str = "url",
    model: Optional[str] = None,
    **kwargs
) -> str:
    """
    便捷函数: 生成图像并返回 URL
    
    Args:
        prompt: 图像生成提示词
        reference_image_path: 参考图片路径
        aspect_ratio: 宽高比
        image_size: 图片尺寸
        response_format: 返回格式
        model: 模型名称
        **kwargs: 其他参数
    
    Returns:
        str: 图片 URL
    """
    result = await _image_service.generate_image(
        prompt=prompt,
        reference_image_path=reference_image_path,
        aspect_ratio=aspect_ratio,
        image_size=image_size,
        response_format=response_format,
        model=model,
        **kwargs
    )
    
    # 返回第一张图片的 URL
    if result.get('data') and len(result['data']) > 0:
        return result['data'][0].get('url', '')
    
    raise ValueError("图像生成失败: 未返回图片 URL")

