"""
语言模型 API 服务
模型: gemini-3-pro-preview

用途: 
1. 优化/改写提示词
2. 根据产品信息生成个性化提示词
3. 多模态视觉理解（参考图+产品图 → 生成提示词）
4. 其他文本处理任务
"""
import asyncio
import base64
import httpx
import aiofiles
from io import BytesIO
from pathlib import Path
from typing import Optional, Dict, Any, List

from backend.config import settings


async def load_image_as_base64(image_path: str, max_size: int = 4096) -> tuple[str, str]:
    """
    加载图片并转换为 base64 编码（JPEG格式）
    
    Args:
        image_path: 图片文件路径
        max_size: 最长边最大尺寸，超过会等比缩放（默认4096）
        
    Returns:
        (base64_data, mime_type)
    """
    try:
        from PIL import Image
        
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"图片不存在: {image_path}")
        
        # 打开图片
        with Image.open(path) as img:
            # 转换为 RGB（处理 RGBA、P 等模式）
            if img.mode in ('RGBA', 'P', 'LA'):
                # 创建白色背景
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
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
                print(f"[LLM] 图片缩放: {width}x{height} -> {new_size[0]}x{new_size[1]}")
            
            # 转换为 JPEG 格式的 base64
            buffer = BytesIO()
            img.save(buffer, format='JPEG', quality=90)
            buffer.seek(0)
            
            base64_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
            return base64_data, "image/jpeg"
            
    except ImportError:
        # 如果没有 PIL，直接读取文件
        async with aiofiles.open(image_path, 'rb') as f:
            data = await f.read()
        
        # 根据扩展名判断类型
        suffix = Path(image_path).suffix.lower()
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.gif': 'image/gif'
        }
        mime_type = mime_types.get(suffix, 'image/jpeg')
        
        return base64.b64encode(data).decode('utf-8'), mime_type


class LLMAPIService:
    """语言模型 API 服务"""
    
    def __init__(self):
        self.base_url = settings.LLM_API_BASE_URL.rstrip('/')
        self.api_key = settings.LLM_API_KEY
        self.model = settings.LLM_MODEL
        self.timeout = 60  # 普通文本请求超时
        self.vision_timeout = 180  # 多模态视觉请求超时（需要更长时间）
    
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成文本
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词（可选）
            temperature: 温度参数
            max_tokens: 最大输出token数
            
        Returns:
            {
                "success": bool,
                "text": str,  # 生成的文本
                "error": str
            }
        """
        # TODO: 根据实际 API 文档实现
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                messages = []
                
                if system_prompt:
                    messages.append({
                        "role": "system",
                        "content": system_prompt
                    })
                
                messages.append({
                    "role": "user",
                    "content": prompt
                })
                
                payload = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                
                # 发送请求
                # response = await client.post(
                #     f"{self.base_url}/v1/chat/completions",
                #     json=payload,
                #     headers=headers
                # )
                # response.raise_for_status()
                # result = response.json()
                # text = result["choices"][0]["message"]["content"]
                
                # 模拟响应
                await asyncio.sleep(1)
                text = f"优化后的提示词: {prompt}"
                
                return {
                    "success": True,
                    "text": text,
                    "error": None
                }
                
        except Exception as e:
            return {
                "success": False,
                "text": None,
                "error": f"LLM API 错误: {str(e)}"
            }
    
    async def optimize_image_prompt(
        self,
        template_prompt: str,
        product_description: Optional[str] = None
    ) -> str:
        """
        优化图像生成提示词
        
        Args:
            template_prompt: 模板中的原始提示词
            product_description: 产品描述（可选）
            
        Returns:
            优化后的提示词
        """
        system_prompt = """你是一个专业的AI图像生成提示词优化专家。
你的任务是根据给定的模板提示词，生成适合图像生成模型的优化提示词。
保持原始意图的同时，使提示词更加详细和具体。
直接输出优化后的提示词，不要包含任何解释。"""
        
        user_prompt = f"模板提示词: {template_prompt}"
        if product_description:
            user_prompt += f"\n产品描述: {product_description}"
        
        result = await self.generate_text(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=0.7
        )
        
        if result["success"]:
            return result["text"]
        else:
            # 如果 API 失败，返回原始提示词
            return template_prompt
    
    async def optimize_video_prompt(
        self,
        template_prompt: str,
        image_description: Optional[str] = None
    ) -> str:
        """
        优化视频生成提示词
        
        Args:
            template_prompt: 模板中的原始提示词
            image_description: 首帧图片描述（可选）
            
        Returns:
            优化后的提示词
        """
        system_prompt = """你是一个专业的AI视频生成提示词优化专家。
你的任务是根据给定的模板提示词，生成适合视频生成模型的优化提示词。
视频提示词应该描述动作、运动和时间变化。
直接输出优化后的提示词，不要包含任何解释。"""
        
        user_prompt = f"模板提示词: {template_prompt}"
        if image_description:
            user_prompt += f"\n首帧描述: {image_description}"
        
        result = await self.generate_text(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=0.7
        )
        
        if result["success"]:
            return result["text"]
        else:
            return template_prompt
    
    async def generate_frame_image_prompt(
        self,
        system_prompt: str,
        reference_image_description: Optional[str] = None,
        product_description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        基于参考图和系统提示词生成帧图像的提示词（纯文本版本，已弃用）
        
        请使用 generate_frame_prompt_with_vision() 方法代替
        """
        user_prompt_parts = []
        
        if reference_image_description:
            user_prompt_parts.append(f"参考图风格描述: {reference_image_description}")
        
        if product_description:
            user_prompt_parts.append(f"产品信息: {product_description}")
        
        user_prompt_parts.append("请根据以上信息，生成一个详细的图像生成提示词。")
        
        user_prompt = "\n".join(user_prompt_parts)
        
        result = await self.generate_text(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=0.7,
            max_tokens=512
        )
        
        if result["success"]:
            return {
                "success": True,
                "prompt": result["text"],
                "error": None
            }
        else:
            return {
                "success": False,
                "prompt": None,
                "error": result["error"]
            }
    
    async def generate_frame_prompt_with_vision(
        self,
        system_prompt: str,
        reference_image_path: str,
        product_image_path: str,
        max_image_size: int = 4096  # 最长边不超过4096
    ) -> Dict[str, Any]:
        """
        使用多模态视觉模型生成帧图像提示词
        
        Gemini 3 Pro 同时看到：
        1. 参考图 - 学习风格/构图/氛围
        2. 产品图 - 需要融入的产品
        
        然后根据系统提示词生成图像生成API所需的提示词
        
        Args:
            system_prompt: 管理员配置的系统提示词（指导如何融合）
            reference_image_path: 参考图片路径
            product_image_path: 产品图片路径
            max_image_size: 图片最大尺寸（压缩用）
            
        Returns:
            {
                "success": bool,
                "prompt": str,  # 生成的图像提示词
                "error": str
            }
        """
        try:
            # 加载并转换图片为 base64（压缩到较小尺寸以加快传输）
            print(f"[LLM] 加载参考图: {reference_image_path}")
            ref_base64, ref_mime = await load_image_as_base64(reference_image_path, max_image_size)
            print(f"[LLM] 参考图 base64 长度: {len(ref_base64)}")
            
            print(f"[LLM] 加载产品图: {product_image_path}")
            prod_base64, prod_mime = await load_image_as_base64(product_image_path, max_image_size)
            print(f"[LLM] 产品图 base64 长度: {len(prod_base64)}")
            
            # 构建用户消息文本（包含系统提示词）
            user_text = f"""任务说明：
{system_prompt}

请仔细观察以下两张图片：
- 图片1是参考图，展示了我想要的风格、构图和氛围
- 图片2是产品图，这是需要展示的产品

请根据任务说明，结合参考图的风格和产品图中的产品，生成一个详细的图像生成提示词。

要求：
1. 直接输出提示词，不要包含任何解释或前缀
2. 提示词应该用英文
3. 描述要具体、详细，包含场景、光线、构图、产品位置等"""
            
            # 构建 OpenAI 兼容格式的多模态消息（按文档示例格式）
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": user_text
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{ref_mime};base64,{ref_base64}"
                            }
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{prod_mime};base64,{prod_base64}"
                            }
                        }
                    ]
                }
            ]
            
            payload = {
                "model": self.model,
                "stream": False,  # 按文档示例
                "messages": messages,
                "max_tokens": 2048  # 增加 token 限制，避免截断
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            print(f"[LLM] 调用多模态视觉 API: {self.base_url}/v1/chat/completions")
            print(f"[LLM] 模型: {self.model}")
            print(f"[LLM] 超时设置: {self.vision_timeout}秒")
            
            async with httpx.AsyncClient(timeout=self.vision_timeout) as client:
                response = await client.post(
                    f"{self.base_url}/v1/chat/completions",
                    json=payload,
                    headers=headers
                )
                
                print(f"[LLM] 响应状态: {response.status_code}")
                
                if response.status_code != 200:
                    error_text = response.text
                    print(f"[LLM] 错误响应: {error_text}")
                    return {
                        "success": False,
                        "prompt": None,
                        "error": f"LLM API 错误 ({response.status_code}): {error_text}"
                    }
                
                result = response.json()
                print(f"[LLM] 完整响应: {result}")
                
                # 健壮地提取 content
                try:
                    choice = result["choices"][0]
                    message = choice.get("message", {})
                    content = message.get("content")
                    finish_reason = choice.get("finish_reason", "unknown")
                    
                    print(f"[LLM] message 对象: {message}")
                    print(f"[LLM] content 类型: {type(content)}, 值: {repr(content)}")
                    print(f"[LLM] finish_reason: {finish_reason}")
                    
                    # 处理 content 可能是列表的情况 (某些模型返回格式)
                    if isinstance(content, list):
                        # 提取所有 text 类型的内容
                        text_parts = []
                        for item in content:
                            if isinstance(item, dict) and item.get("type") == "text":
                                text_parts.append(item.get("text", ""))
                            elif isinstance(item, str):
                                text_parts.append(item)
                        text = " ".join(text_parts)
                    elif isinstance(content, str):
                        text = content
                    else:
                        text = str(content) if content else ""
                    
                    text = text.strip()
                    
                    if not text:
                        # 检查 finish_reason 以提供更有用的错误信息
                        finish_reason = result.get("choices", [{}])[0].get("finish_reason", "unknown")
                        print(f"[LLM] 警告: 返回的提示词为空! finish_reason={finish_reason}")
                        
                        error_msg = "LLM 返回的提示词为空"
                        if finish_reason == "length":
                            error_msg += " (模型输出被截断，可能是 token 限制)"
                        elif finish_reason == "content_filter":
                            error_msg += " (内容被安全过滤器拦截)"
                        elif finish_reason == "stop":
                            error_msg += " (模型未生成任何内容)"
                        
                        return {
                            "success": False,
                            "prompt": None,
                            "error": error_msg
                        }
                    
                    print(f"[LLM] 生成的提示词: {text[:200]}...")
                    
                    return {
                        "success": True,
                        "prompt": text,
                        "error": None
                    }
                    
                except (KeyError, IndexError, TypeError) as e:
                    print(f"[LLM] 解析响应失败: {e}, 响应内容: {result}")
                    return {
                        "success": False,
                        "prompt": None,
                        "error": f"解析 LLM 响应失败: {e}"
                    }
                
        except FileNotFoundError as e:
            return {
                "success": False,
                "prompt": None,
                "error": str(e)
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "prompt": None,
                "error": f"多模态 API 调用失败: {str(e)}"
            }
