"""
灵客视频生成 API 服务
支持 Sora2 OpenAI 官方视频格式

基于灵客API文档：
- 创建视频: POST /v1/videos/generations
- 查询任务: GET /v1/videos/generations/{generation_id}
- 下载视频: GET /v1/videos/generations/{generation_id}/download

API文档参考：
- https://lingke112.apifox.cn/api-403923812 (创建视频)
- https://lingke112.apifox.cn/api-403923818 (查询任务)
- https://lingke112.apifox.cn/api-403923817 (下载视频)
"""
import asyncio
import base64
import aiofiles
import httpx
from typing import Optional, Dict, Any, List
from pathlib import Path

from backend.config import settings


class LingkeVideoAPIService:
    """灵客视频生成 API 服务 - Sora2 OpenAI格式"""
    
    def __init__(self):
        self.base_url = getattr(settings, 'LINGKE_API_BASE_URL', '').rstrip('/')
        self.api_key = getattr(settings, 'LINGKE_API_KEY', '')
        self.model = getattr(settings, 'LINGKE_VIDEO_MODEL', 'sora-2')  # sora-2 或 sora-2-pro
        self.api_path = '/v1/videos'  # 默认 API 路径
        self.timeout = 300  # 创建任务的超时时间（5分钟）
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
                print(f"[LingkeVideoAPI] 图片不存在: {image_path}")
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
                    print(f"[LingkeVideoAPI] 图片缩放: {original_size} -> {new_size}")
                
                # 转换为 JPEG 格式的 base64
                buffer = BytesIO()
                img.save(buffer, format='JPEG', quality=90)
                buffer.seek(0)
                
                b64_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
                print(f"[LingkeVideoAPI] 图片处理完成: {path.name}, 格式: JPEG, base64长度: {len(b64_data)}")
                
                return f"data:image/jpeg;base64,{b64_data}"
                
        except ImportError:
            # 如果没有 PIL，使用原始方式
            print(f"[LingkeVideoAPI] 警告: PIL 未安装，使用原始图片")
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
                print(f"[LingkeVideoAPI] 图片读取失败: {e}")
                return None
                
        except Exception as e:
            print(f"[LingkeVideoAPI] 图片转 base64 失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def generate_video(
        self,
        prompt: str,
        image_path: Optional[str] = None,
        seconds: int = 12,
        size: str = "720x1280",
        watermark: bool = False,
        private: bool = False,
        style: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成视频（OpenAI格式 - multipart/form-data）
        
        Args:
            prompt: 视频生成提示词
            image_path: 参考图片路径（可选）
            seconds: 剪辑时长（秒），可选值: 4, 8, 12，默认 12
            size: 输出分辨率，可选值: 720x1280, 1280x720, 1024x1792, 1792x1024，默认 720x1280
            watermark: 是否添加水印（-ALL模型可用）
            private: 是否私有（-ALL模型可用）
            style: 风格，可选值: thanksgiving, comic, news, selfie, nostalgic, anime（-ALL模型可用）
            
        Returns:
            {
                "success": bool,
                "generation_id": str,  # API 返回的任务ID (如 video_xxx)
                "error": str
            }
        """
        if not self.base_url or not self.api_key:
            return {
                "success": False,
                "generation_id": None,
                "error": "API 配置缺失：请在 .env 中设置 LINGKE_API_BASE_URL 和 LINGKE_API_KEY"
            }
        
        try:
            # 构建 multipart/form-data 请求
            import aiofiles
            from pathlib import Path
            
            # 基础表单数据
            form_data = {
                "model": self.model,
                "prompt": prompt,
                "seconds": str(seconds),
                "size": size,
                "watermark": str(watermark).lower(),
                "private": str(private).lower()
            }
            
            # 添加可选的风格参数
            if style:
                form_data["style"] = style
            
            # 准备 multipart 文件和字段
            files = {}
            data = {}
            
            # 如果有参考图片，作为文件上传
            if image_path:
                img_path = Path(image_path)
                if not img_path.exists():
                    return {
                        "success": False,
                        "generation_id": None,
                        "error": f"图片不存在: {image_path}"
                    }
                
                # 读取图片文件
                async with aiofiles.open(img_path, 'rb') as f:
                    image_content = await f.read()
                
                # 添加到 files 字典
                files["input_reference"] = (img_path.name, image_content, 'image/png')
            
            # 其他参数作为表单字段
            for key, value in form_data.items():
                data[key] = value
            
            headers = {
                "Authorization": f"Bearer {self.api_key}"
                # 注意：不要手动设置 Content-Type，让 httpx 自动处理 multipart/form-data
            }
            
            api_url = f"{self.base_url}{self.api_path}"
            print(f"[LingkeVideoAPI] 正在创建视频生成任务: {api_url}")
            print(f"[LingkeVideoAPI] Model: {self.model}, Prompt: {prompt[:100]}...")
            print(f"[LingkeVideoAPI] 参数: seconds={seconds}, size={size}, watermark={watermark}, private={private}, style={style}")
            if image_path:
                print(f"[LingkeVideoAPI] 参考图片: {image_path}")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = None
                last_error = None
                
                for attempt in range(self.max_retries):
                    try:
                        # 使用 multipart/form-data 发送请求
                        response = await client.post(
                            api_url,
                            data=data,
                            files=files if files else None,
                            headers=headers
                        )
                        
                        print(f"[LingkeVideoAPI] 响应状态: {response.status_code} (尝试 {attempt + 1}/{self.max_retries})")
                        
                        # 5xx 错误重试
                        if response.status_code >= 500:
                            error_text = response.text or "(空响应)"
                            print(f"[LingkeVideoAPI] 服务端错误，准备重试: {error_text[:200]}")
                            last_error = f"API 服务端错误 ({response.status_code}): {error_text[:200]}"
                            if attempt < self.max_retries - 1:
                                await asyncio.sleep(3 * (attempt + 1))
                                continue
                            else:
                                return {
                                    "success": False,
                                    "generation_id": None,
                                    "error": f"{last_error} (已重试 {self.max_retries} 次)"
                                }
                        
                        # 4xx 错误不重试
                        if response.status_code != 200:
                            error_text = response.text or "(空响应)"
                            print(f"[LingkeVideoAPI] 错误响应: {error_text}")
                            return {
                                "success": False,
                                "generation_id": None,
                                "error": f"API 错误 ({response.status_code}): {error_text}"
                            }
                        
                        # 成功
                        break
                        
                    except httpx.TimeoutException:
                        last_error = f"请求超时 (尝试 {attempt + 1}/{self.max_retries})"
                        print(f"[LingkeVideoAPI] {last_error}")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(3 * (attempt + 1))
                            continue
                        return {
                            "success": False,
                            "generation_id": None,
                            "error": f"请求超时 (已重试 {self.max_retries} 次，请检查网络或稍后重试)"
                        }
                
                # 确保有响应
                if response is None:
                    return {
                        "success": False,
                        "generation_id": None,
                        "error": last_error or "未知错误：未收到响应"
                    }
                
                result = response.json()
                print(f"[LingkeVideoAPI] 成功响应: {result}")
                
                # 解析响应获取 generation_id
                generation_id = result.get("id")
                if generation_id:
                    return {
                        "success": True,
                        "generation_id": generation_id,
                        "error": None
                    }
                else:
                    return {
                        "success": False,
                        "generation_id": None,
                        "error": f"API 返回格式异常，缺少 id: {result}"
                    }
                
        except httpx.HTTPError as e:
            return {
                "success": False,
                "generation_id": None,
                "error": f"HTTP 错误: {str(e)}"
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "generation_id": None,
                "error": f"未知错误: {str(e)}"
            }
    
    async def check_task_status(self, generation_id: str) -> Dict[str, Any]:
        """
        检查视频生成任务状态（OpenAI格式）

        Args:
            generation_id: 任务ID

        Returns:
            {
                "status": str,  # queued/generating/completed/failed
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

        api_url = f"{self.base_url}{self.api_path}/{generation_id}"

        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    response = await client.get(api_url, headers=headers)

                    if response.status_code != 200:
                        error_text = response.text
                        print(f"[LingkeVideoAPI] 查询失败 ({response.status_code}): {error_text}")
                        return {
                            "status": "failed",
                            "progress": 0,
                            "video_url": None,
                            "error": f"查询失败: {error_text}"
                        }

                    result = response.json()
                    print(f"[LingkeVideoAPI] 任务状态: {result}")

                    # OpenAI格式的状态字段
                    api_status = result.get("status", "")
                    
                    # 计算进度
                    progress = 0
                    if api_status == "completed":
                        progress = 100
                    elif api_status == "generating":
                        progress = 50  # 生成中假设50%
                    elif api_status == "queued":
                        progress = 0
                    
                    # 获取视频URL
                    video_url = None
                    video = result.get("video")
                    if video and isinstance(video, dict):
                        video_url = video.get("url")
                    
                    # OpenAI格式状态映射
                    if api_status == "completed":
                        return {
                            "status": "completed",
                            "progress": 100,
                            "video_url": video_url,
                            "error": None
                        }
                    elif api_status == "failed":
                        error_msg = result.get("error", {}).get("message", "视频生成失败")
                        return {
                            "status": "failed",
                            "progress": progress,
                            "video_url": None,
                            "error": error_msg
                        }
                    elif api_status == "generating":
                        return {
                            "status": "processing",
                            "progress": progress,
                            "video_url": None,
                            "error": None
                        }
                    elif api_status == "queued":
                        return {
                            "status": "pending",
                            "progress": 0,
                            "video_url": None,
                            "error": None
                        }
                    else:
                        # 未知状态，当作处理中
                        return {
                            "status": "processing",
                            "progress": progress,
                            "video_url": None,
                            "error": None
                        }

            except httpx.TimeoutException:
                print(f"[LingkeVideoAPI] 查询超时 (尝试 {attempt + 1}/{self.max_retries})")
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
                print(f"[LingkeVideoAPI] 查询异常: {error_type}: {error_msg}")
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
    
    async def download_video(self, generation_id: str, save_path: str, max_retries: int = 3) -> bool:
        """
        下载生成的视频到本地（OpenAI格式 - 使用专用下载接口）

        Args:
            generation_id: 视频生成ID
            save_path: 本地保存路径
            max_retries: 最大重试次数

        Returns:
            是否成功
        """
        if not self.base_url or not self.api_key:
            print(f"[LingkeVideoAPI] API配置缺失")
            return False
        
        last_error = None
        
        # OpenAI格式的下载接口
        download_url = f"{self.base_url}{self.api_path}/{generation_id}/download"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        for attempt in range(max_retries):
            try:
                print(f"[LingkeVideoAPI] 正在下载视频 (尝试 {attempt + 1}/{max_retries}): {download_url}")

                async with httpx.AsyncClient(timeout=180, follow_redirects=True) as client:
                    response = await client.get(download_url, headers=headers)
                    
                    if response.status_code != 200:
                        error_text = response.text[:200] if response.text else "(空响应)"
                        print(f"[LingkeVideoAPI] 下载失败 ({response.status_code}): {error_text}")
                        last_error = f"下载失败: {error_text}"
                        
                        if attempt < max_retries - 1:
                            wait_time = 5 * (attempt + 1)
                            print(f"[LingkeVideoAPI] 等待 {wait_time} 秒后重试...")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            return False
                    
                    # 保存视频
                    save_file = Path(save_path)
                    save_file.parent.mkdir(parents=True, exist_ok=True)

                    async with aiofiles.open(save_file, 'wb') as f:
                        await f.write(response.content)

                    print(f"[LingkeVideoAPI] 视频已保存到: {save_path}")
                    return True

            except Exception as e:
                last_error = e
                print(f"[LingkeVideoAPI] 下载视频失败 (尝试 {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    wait_time = 5 * (attempt + 1)
                    print(f"[LingkeVideoAPI] 等待 {wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)

        print(f"[LingkeVideoAPI] 下载视频最终失败: {last_error}")
        import traceback
        traceback.print_exc()
        return False
    
    async def download_video_by_url(self, video_url: str, save_path: str, max_retries: int = 3) -> bool:
        """
        通过URL下载视频到本地（用于从查询结果中获取的URL）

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
                print(f"[LingkeVideoAPI] 正在下载视频 (尝试 {attempt + 1}/{max_retries}): {video_url}")

                # 禁用代理以确保外部视频能正常下载
                async with httpx.AsyncClient(timeout=180, trust_env=not settings.DISABLE_PROXY_FOR_DOWNLOADS) as client:
                    response = await client.get(video_url)
                    response.raise_for_status()

                    save_file = Path(save_path)
                    save_file.parent.mkdir(parents=True, exist_ok=True)

                    async with aiofiles.open(save_file, 'wb') as f:
                        await f.write(response.content)

                    print(f"[LingkeVideoAPI] 视频已保存到: {save_path}")
                    return True

            except Exception as e:
                last_error = e
                print(f"[LingkeVideoAPI] 下载视频失败 (尝试 {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    wait_time = 5 * (attempt + 1)
                    print(f"[LingkeVideoAPI] 等待 {wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)

        print(f"[LingkeVideoAPI] 下载视频最终失败: {last_error}")
        import traceback
        traceback.print_exc()
        return False
