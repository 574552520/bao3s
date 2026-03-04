"""
视频生成 API 服务
模型: veo3.1 / veo3.1-pro 等

基于 veo video.txt 和 veo 查询.txt API 规范实现

创建任务: POST /v2/videos/generations
- 参数: prompt, model, images (url or base64 array), aspect_ratio, enhance_prompt

查询任务: GET /v2/videos/generations/{task_id}
- 返回: task_id, status (NOT_START/IN_PROGRESS/SUCCESS/FAILURE), progress, data.output, fail_reason
"""
import asyncio
import base64
import aiofiles
import httpx
from typing import Optional, Dict, Any, List
from pathlib import Path

from backend.config import settings


class VideoAPIService:
    """视频生成 API 服务 - Veo"""
    
    def __init__(self):
        self.base_url = settings.VIDEO_API_BASE_URL.rstrip('/')
        self.api_key = settings.VIDEO_API_KEY
        self.model = settings.VIDEO_MODEL  # veo3.1-fast 或其他
        self.timeout = 300  # 创建任务的超时时间（5分钟，因为需要上传大图片）
        self.max_retries = 3  # 最大重试次数
    
    async def _image_to_base64(self, image_path: str, max_size: int = 2048) -> Optional[str]:
        """
        将图片转为 base64（统一转换为 JPEG 格式，并限制尺寸）
        
        Args:
            image_path: 图片路径
            max_size: 最长边最大尺寸
        """
        try:
            from PIL import Image
            from io import BytesIO
            
            path = Path(image_path)
            if not path.exists():
                print(f"[VideoAPI] 图片不存在: {image_path}")
                return None
            
            # 使用 PIL 打开并处理图片
            with Image.open(path) as img:
                original_size = img.size
                
                # 转换为 RGB（处理 RGBA、P 等模式）
                if img.mode in ('RGBA', 'P', 'LA'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    if img.mode in ('RGBA', 'LA'):
                        background.paste(img, mask=img.split()[-1])
                    else:
                        background.paste(img)
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # 如果最长边超过限制，等比缩放
                width, height = img.size
                max_dim = max(width, height)
                if max_dim > max_size:
                    ratio = max_size / max_dim
                    new_size = (int(width * ratio), int(height * ratio))
                    img = img.resize(new_size, Image.Resampling.LANCZOS)
                    print(f"[VideoAPI] 图片缩放: {original_size} -> {new_size}")
                
                # 转换为 JPEG 格式的 base64
                buffer = BytesIO()
                img.save(buffer, format='JPEG', quality=90)
                buffer.seek(0)
                
                b64_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
                print(f"[VideoAPI] 图片处理完成: {path.name}, 格式: JPEG, base64长度: {len(b64_data)}")
                
                return f"data:image/jpeg;base64,{b64_data}"
                
        except ImportError:
            # 如果没有 PIL，使用原始方式
            print(f"[VideoAPI] 警告: PIL 未安装，使用原始图片")
            try:
                async with aiofiles.open(image_path, 'rb') as f:
                    content = await f.read()
                
                suffix = Path(image_path).suffix.lower()
                mime_types = {
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.png': 'image/png',
                    '.webp': 'image/webp',
                }
                mime_type = mime_types.get(suffix, 'image/jpeg')
                
                b64_data = base64.b64encode(content).decode('utf-8')
                return f"data:{mime_type};base64,{b64_data}"
            except Exception as e:
                print(f"[VideoAPI] 图片读取失败: {e}")
                return None
                
        except Exception as e:
            print(f"[VideoAPI] 图片转 base64 失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def generate_video(
        self,
        prompt: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        aspect_ratio: str = "9:16",
        enhance_prompt: bool = True,  # 开启自动翻译中文提示词
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成视频
        
        Args:
            prompt: 视频生成提示词
            first_frame_path: 首帧图片路径
            last_frame_path: 尾帧图片路径 (仅 veo2-fast-frames / veo3.1 等支持)
            aspect_ratio: 宽高比 (9:16 或 16:9)
            enhance_prompt: 是否优化/翻译提示词
            
        Returns:
            {
                "success": bool,
                "task_id": str,  # API 返回的任务ID
                "error": str
            }
        """
        if not self.base_url or not self.api_key:
            return {
                "success": False,
                "task_id": None,
                "error": "API 配置缺失：请在 .env 中设置 VIDEO_API_BASE_URL 和 VIDEO_API_KEY"
            }
        
        try:
            # 构建 images 数组
            images: List[str] = []
            
            # 首帧
            if first_frame_path:
                first_frame_b64 = await self._image_to_base64(first_frame_path)
                if first_frame_b64:
                    images.append(first_frame_b64)
                else:
                    return {
                        "success": False,
                        "task_id": None,
                        "error": f"无法读取首帧图片: {first_frame_path}"
                    }
            
            # 尾帧 (如果有)
            if last_frame_path:
                last_frame_b64 = await self._image_to_base64(last_frame_path)
                if last_frame_b64:
                    images.append(last_frame_b64)
                else:
                    return {
                        "success": False,
                        "task_id": None,
                        "error": f"无法读取尾帧图片: {last_frame_path}"
                    }
            
            # 构建请求体
            payload = {
                "prompt": prompt,
                "model": self.model,
                "enhance_prompt": enhance_prompt,
            }
            
            # 只有有图片时才添加 images 参数
            if images:
                payload["images"] = images
            
            # 添加宽高比
            if aspect_ratio:
                payload["aspect_ratio"] = aspect_ratio
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            api_url = f"{self.base_url}/v2/videos/generations"
            print(f"[VideoAPI] 正在创建视频生成任务: {api_url}")
            print(f"[VideoAPI] Model: {self.model}, Images: {len(images)}, Prompt: {prompt[:100]}...")
            print(f"[VideoAPI] 超时设置: {self.timeout}秒")
            
            # 计算请求体大小
            import json
            payload_size = len(json.dumps(payload))
            print(f"[VideoAPI] 请求体大小: {payload_size / 1024 / 1024:.2f} MB")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = None
                last_error = None
                
                for attempt in range(self.max_retries):
                    try:
                        response = await client.post(
                            api_url,
                            json=payload,
                            headers=headers
                        )
                        
                        print(f"[VideoAPI] 响应状态: {response.status_code} (尝试 {attempt + 1}/{self.max_retries})")
                        
                        # 5xx 错误重试
                        if response.status_code >= 500:
                            error_text = response.text or "(空响应)"
                            print(f"[VideoAPI] 服务端错误，准备重试: {error_text[:200]}")
                            last_error = f"API 服务端错误 ({response.status_code}): {error_text[:200]}"
                            if attempt < self.max_retries - 1:
                                await asyncio.sleep(3 * (attempt + 1))
                                continue
                            else:
                                return {
                                    "success": False,
                                    "task_id": None,
                                    "error": f"{last_error} (已重试 {self.max_retries} 次)"
                                }
                        
                        # 4xx 错误不重试
                        if response.status_code != 200:
                            error_text = response.text or "(空响应)"
                            print(f"[VideoAPI] 错误响应: {error_text}")
                            return {
                                "success": False,
                                "task_id": None,
                                "error": f"API 错误 ({response.status_code}): {error_text}"
                            }
                        
                        # 成功
                        break
                        
                    except httpx.TimeoutException:
                        last_error = f"请求超时 (尝试 {attempt + 1}/{self.max_retries})"
                        print(f"[VideoAPI] {last_error}")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(3 * (attempt + 1))
                            continue
                        return {
                            "success": False,
                            "task_id": None,
                            "error": f"请求超时 (已重试 {self.max_retries} 次，请检查网络或稍后重试)"
                        }
                
                # 确保有响应
                if response is None:
                    return {
                        "success": False,
                        "task_id": None,
                        "error": last_error or "未知错误：未收到响应"
                    }
                
                result = response.json()
                print(f"[VideoAPI] 成功响应: {result}")
                
                # 解析响应获取 task_id
                task_id = result.get("task_id")
                if task_id:
                    return {
                        "success": True,
                        "task_id": task_id,
                        "error": None
                    }
                else:
                    return {
                        "success": False,
                        "task_id": None,
                        "error": f"API 返回格式异常，缺少 task_id: {result}"
                    }
                
        except httpx.HTTPError as e:
            return {
                "success": False,
                "task_id": None,
                "error": f"HTTP 错误: {str(e)}"
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "task_id": None,
                "error": f"未知错误: {str(e)}"
            }
    
    async def check_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        检查视频生成任务状态

        Args:
            task_id: 任务ID

        Returns:
            {
                "status": str,  # processing/completed/failed/pending
                "progress": int,  # 0-100
                "video_url": str,  # 完成时返回
                "error": str
            }
        """
        if not self.base_url or not self.api_key:
            return {
                "status": "failed",
                "progress": 0,
                "video_url": None,
                "error": "API 配置缺失"
            }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        api_url = f"{self.base_url}/v2/videos/generations/{task_id}"

        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    response = await client.get(api_url, headers=headers)

                    if response.status_code != 200:
                        error_text = response.text
                        print(f"[VideoAPI] 查询失败 ({response.status_code}): {error_text}")
                        return {
                            "status": "failed",
                            "progress": 0,
                            "video_url": None,
                            "error": f"查询失败: {error_text}"
                        }

                    result = response.json()
                    print(f"[VideoAPI] 任务状态: {result}")

                    api_status = result.get("status", "")
                    fail_reason = result.get("fail_reason", "")

                    progress_str = result.get("progress", "0%")
                    try:
                        progress = int(progress_str.replace("%", ""))
                    except:
                        progress = 0

                    video_url = None
                    data = result.get("data", {})
                    if data:
                        video_url = data.get("output")

                    if api_status == "SUCCESS":
                        return {
                            "status": "completed",
                            "progress": 100,
                            "video_url": video_url,
                            "error": None
                        }
                    elif api_status == "FAILURE":
                        return {
                            "status": "failed",
                            "progress": progress,
                            "video_url": None,
                            "error": fail_reason or "视频生成失败"
                        }
                    elif api_status == "IN_PROGRESS":
                        return {
                            "status": "processing",
                            "progress": progress,
                            "video_url": None,
                            "error": None
                        }
                    elif api_status == "NOT_START":
                        return {
                            "status": "pending",
                            "progress": 0,
                            "video_url": None,
                            "error": None
                        }
                    else:
                        return {
                            "status": "processing",
                            "progress": progress,
                            "video_url": None,
                            "error": None
                        }

            except httpx.TimeoutException:
                print(f"[VideoAPI] 查询超时 (尝试 {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(3)
                    continue
                return {
                    "status": "failed",
                    "progress": 0,
                    "video_url": None,
                    "error": "查询超时：视频API响应时间过长，请稍后重试"
                }
            except Exception as e:
                import traceback
                traceback.print_exc()
                error_type = type(e).__name__
                error_msg = str(e) or "未知错误"
                print(f"[VideoAPI] 查询异常: {error_type}: {error_msg}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(3)
                    continue
                return {
                    "status": "failed",
                    "progress": 0,
                    "video_url": None,
                    "error": f"查询错误: {error_type}: {error_msg}"
                }

        return {
            "status": "failed",
            "progress": 0,
            "video_url": None,
            "error": "查询失败：已达到最大重试次数"
        }
    
    async def download_video(self, video_url: str, save_path: str, max_retries: int = 3) -> bool:
        """
        下载生成的视频到本地（支持重试）

        Args:
            video_url: 视频URL
            save_path: 本地保存路径
            max_retries: 最大重试次数

        Returns:
            是否成功
        """
        last_error = None

        for attempt in range(max_retries):
            try:
                print(f"[VideoAPI] 正在下载视频 (尝试 {attempt + 1}/{max_retries}): {video_url}")

                # 禁用代理以确保外部视频能正常下载
                async with httpx.AsyncClient(timeout=180, trust_env=not settings.DISABLE_PROXY_FOR_DOWNLOADS) as client:
                    response = await client.get(video_url)
                    response.raise_for_status()

                    save_file = Path(save_path)
                    save_file.parent.mkdir(parents=True, exist_ok=True)

                    async with aiofiles.open(save_file, 'wb') as f:
                        await f.write(response.content)

                    print(f"[VideoAPI] 视频已保存到: {save_path}")
                    return True

            except Exception as e:
                last_error = e
                print(f"[VideoAPI] 下载视频失败 (尝试 {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    wait_time = 5 * (attempt + 1)  # 递增等待时间：5秒、10秒、15秒
                    print(f"[VideoAPI] 等待 {wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)

        print(f"[VideoAPI] 下载视频最终失败: {last_error}")
        import traceback
        traceback.print_exc()
        return False
