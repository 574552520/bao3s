"""
生成引擎服务 - 核心业务逻辑

负责协调图像生成、视频生成的完整流程
支持传统模板和 FlowForge 工作流两种模式
"""
import asyncio
import json
from datetime import datetime
from typing import Dict, Set, Optional, Any
from pathlib import Path

from backend.config import settings
from backend.database import async_session_maker
from backend.models.task import Task, TaskStatus
from backend.models.template import Template, TemplateType, FixedFramePosition
from backend.services.image_api import ImageAPIService
from backend.services.video_api import VideoAPIService
from backend.services.llm_api import LLMAPIService
from backend.services.workflow_executor import WorkflowExecutor
from sqlalchemy import select


class GeneratorService:
    """生成引擎服务 - 单例模式"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if GeneratorService._initialized:
            return
            
        self.image_api = ImageAPIService()
        self.video_api = VideoAPIService()
        self.llm_api = LLMAPIService()
        
        # 任务队列和状态管理
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._cancelled_tasks: Set[str] = set()
        
        # WebSocket 连接管理（由 WebSocket 模块注入）
        self._progress_callbacks: Dict[str, callable] = {}
        
        GeneratorService._initialized = True
    
    def register_progress_callback(self, task_id: str, callback: callable):
        """注册进度回调函数（用于 WebSocket 推送）"""
        self._progress_callbacks[task_id] = callback
    
    def unregister_progress_callback(self, task_id: str):
        """取消注册进度回调"""
        self._progress_callbacks.pop(task_id, None)
    
    async def _notify_progress(
        self,
        task_id: str,
        status: str,
        progress: int,
        current_step: str,
        output_video: Optional[str] = None,
        error_message: Optional[str] = None
    ):
        """通知进度更新"""
        # 更新数据库
        async with async_session_maker() as session:
            query = select(Task).where(Task.id == task_id)
            result = await session.execute(query)
            task = result.scalar_one_or_none()
            
            if task:
                task.status = status
                task.progress = progress
                task.current_step = current_step
                
                if output_video:
                    task.output_video = output_video
                if error_message:
                    task.error_message = error_message
                if status == TaskStatus.COMPLETED.value:
                    task.completed_at = datetime.utcnow()
                if status == TaskStatus.PROCESSING.value and not task.started_at:
                    task.started_at = datetime.utcnow()
                
                await session.commit()
        
        # 调用 WebSocket 回调
        callback = self._progress_callbacks.get(task_id)
        if callback:
            try:
                await callback({
                    "task_id": task_id,
                    "status": status,
                    "progress": progress,
                    "current_step": current_step,
                    "output_video": output_video,
                    "error_message": error_message
                })
            except Exception as e:
                print(f"进度回调错误: {e}")
    
    async def start_task(self, task_id: str):
        """启动生成任务"""
        # 创建异步任务
        async_task = asyncio.create_task(self._execute_task(task_id))
        self._running_tasks[task_id] = async_task
        
        # 任务完成后清理
        async_task.add_done_callback(
            lambda t: self._running_tasks.pop(task_id, None)
        )
    
    async def cancel_task(self, task_id: str):
        """取消任务"""
        self._cancelled_tasks.add(task_id)
        
        if task_id in self._running_tasks:
            self._running_tasks[task_id].cancel()
    
    def _is_cancelled(self, task_id: str) -> bool:
        """检查任务是否已取消"""
        return task_id in self._cancelled_tasks
    
    async def _execute_task(self, task_id: str):
        """执行生成任务的主流程"""
        try:
            # 获取任务和模板信息
            async with async_session_maker() as session:
                task_query = select(Task).where(Task.id == task_id)
                task_result = await session.execute(task_query)
                task = task_result.scalar_one_or_none()
                
                if not task:
                    return
                
                template_query = select(Template).where(Template.id == task.template_id)
                template_result = await session.execute(template_query)
                template = template_result.scalar_one_or_none()
                
                if not template:
                    await self._notify_progress(
                        task_id, TaskStatus.FAILED.value, 0,
                        "模板不存在", error_message="关联的模板已被删除"
                    )
                    return
                
                # ========== 新增：检查是否使用 FlowForge 工作流 ==========
                workflow_config = template.workflow_config
                
                if workflow_config and isinstance(workflow_config, dict):
                    print(f"[Generator] 检测到 FlowForge 工作流，使用工作流执行模式")
                    await self._execute_workflow_mode(task_id, task, template, workflow_config)
                    return
                # ========== 工作流模式结束，继续传统模式 ==========
                
                # 复制需要的数据（避免 session 关闭后无法访问）
                input_image_path = str(settings.BASE_DIR / task.input_image)
                template_type = template.template_type
                image_prompt = template.image_prompt
                video_prompt = template.video_prompt
                
                # 图像生成参数
                image_aspect_ratio = template.image_aspect_ratio or "9:16"
                image_size = template.image_size or "2K"
                image_response_format = template.image_response_format or "url"
                
                # 旧版固定帧配置（向后兼容）
                fixed_frame_url = template.fixed_frame_url
                fixed_frame_position = template.fixed_frame_position
                
                # 新版首帧配置
                first_frame_reference_url = template.first_frame_reference_url
                first_frame_system_prompt = template.first_frame_system_prompt
                first_frame_fixed_url = template.first_frame_fixed_url
                
                # 新版尾帧配置
                last_frame_reference_url = template.last_frame_reference_url
                last_frame_system_prompt = template.last_frame_system_prompt
                last_frame_fixed_url = template.last_frame_fixed_url
                last_frame_image_prompt = template.last_frame_image_prompt or template.image_prompt  # 尾帧独立提示词，没有则用首帧的
            
            # 检查是否取消
            if self._is_cancelled(task_id):
                return
            
            # 开始处理
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 5,
                "准备中..."
            )
            
            # 根据模板类型执行不同流程
            if template_type == TemplateType.FIRST_FRAME.value:
                await self._execute_first_frame_flow(
                    task_id, input_image_path, image_prompt, video_prompt,
                    first_frame_reference_url, first_frame_system_prompt,
                    first_frame_fixed_url,
                    image_aspect_ratio, image_size, image_response_format
                )
            elif template_type == TemplateType.FIRST_LAST_FRAME.value:
                await self._execute_first_last_frame_flow(
                    task_id, input_image_path, image_prompt, video_prompt,
                    fixed_frame_url, fixed_frame_position,
                    first_frame_reference_url, first_frame_system_prompt,
                    first_frame_fixed_url,
                    last_frame_reference_url, last_frame_system_prompt,
                    last_frame_fixed_url, last_frame_image_prompt,
                    image_aspect_ratio, image_size, image_response_format
                )
            else:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 0,
                    "不支持的模板类型", error_message=f"未知模板类型: {template_type}"
                )
                
        except asyncio.CancelledError:
            await self._notify_progress(
                task_id, TaskStatus.CANCELLED.value, 0,
                "任务已取消"
            )
        except Exception as e:
            await self._notify_progress(
                task_id, TaskStatus.FAILED.value, 0,
                "生成失败", error_message=str(e)
            )
        finally:
            # 清理
            self._cancelled_tasks.discard(task_id)
    
    async def _execute_first_frame_flow(
        self,
        task_id: str,
        input_image_path: str,
        image_prompt: str,
        video_prompt: str,
        first_frame_reference_url: Optional[str] = None,
        first_frame_system_prompt: Optional[str] = None,
        first_frame_fixed_url: Optional[str] = None,
        image_aspect_ratio: str = "9:16",
        image_size: str = "2K",
        image_response_format: str = "url"
    ):
        """
        首帧生成流程:
        1. 确定首帧来源（固定图片/参考图+系统提示词生成/默认提示词生成）
        2. 首帧图 + 视频提示词 → 生成视频
        """
        # 步骤1: 获取或生成首帧图
        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 10,
            "准备首帧..."
        )
        
        if self._is_cancelled(task_id):
            return
        
        first_frame_path = await self._get_or_generate_frame(
            task_id=task_id,
            frame_type="first",
            input_image_path=input_image_path,
            default_prompt=image_prompt,
            reference_url=first_frame_reference_url,
            system_prompt=first_frame_system_prompt,
            fixed_url=first_frame_fixed_url,
            aspect_ratio=image_aspect_ratio,
            image_size=image_size,
            response_format=image_response_format
        )
        
        if not first_frame_path:
            return  # 错误已在 _get_or_generate_frame 中处理
        
        # 更新任务中的生成图片路径
        async with async_session_maker() as session:
            query = select(Task).where(Task.id == task_id)
            result = await session.execute(query)
            task = result.scalar_one_or_none()
            if task:
                try:
                    task.generated_image = str(Path(first_frame_path).relative_to(settings.BASE_DIR))
                except ValueError:
                    task.generated_image = first_frame_path
                await session.commit()
        
        if self._is_cancelled(task_id):
            return
        
        # 步骤2: 生成视频（支持自动重试）
        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 50,
            "生成视频中..."
        )

        max_video_retries = 2  # 最多重试2次
        for video_attempt in range(max_video_retries):
            if self._is_cancelled(task_id):
                return

            video_result = await self.video_api.generate_video(
                prompt=video_prompt,
                first_frame_path=first_frame_path
            )

            if video_result["success"]:
                await self._wait_for_video_completion(task_id, video_result["task_id"])
                return

            error_msg = video_result.get("error", "未知错误")

            should_retry, retry_message = self._check_if_retryable(error_msg)

            print(f"[Generator] 第 {video_attempt + 1} 次视频生成失败: {error_msg}")

            if should_retry and video_attempt < max_video_retries - 1:
                await self._notify_progress(
                    task_id, TaskStatus.PROCESSING.value, 50,
                    f"{retry_message}，{5 * (video_attempt + 1)}秒后重试..."
                )
                await asyncio.sleep(5 * (video_attempt + 1))
            else:
                if should_retry:
                    error_note = f"（已重试 {video_attempt + 1} 次）"
                else:
                    error_note = ""
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 50,
                    "视频生成失败", error_message=f"{error_msg}{error_note}"
                )

    def _check_if_retryable(self, error_msg: str) -> tuple:
        """
        检查错误是否可重试

        Returns:
            (should_retry: bool, retry_message: str)
        """
        error_text = error_msg.lower()

        server_error_patterns = [
            "internal_failure",
            "service_unavailable",
            "service_error",
            "server error",
            "服务端错误",
            "服务忙",
            "gateway timeout",
            "504",
            "500",
            "503",
            "502",
            "请求超时",
            "timeout",
        ]

        client_error_patterns = [
            "400",
            "401",
            "403",
            "404",
            "参数无效",
            "invalid_param",
        ]

        special_error_patterns = [
            "recaptcha",
            "permission_denied",
            "captcha",
            "验证失败",
            "security check",
        ]

        for pattern in server_error_patterns:
            if pattern in error_text:
                return True, "服务端临时错误，准备重试"

        for pattern in client_error_patterns:
            if pattern in error_text:
                return False, ""

        for pattern in special_error_patterns:
            if pattern in error_text:
                return True, "安全验证问题，准备重试"

        if "超时" in error_msg:
            return True, "请求超时，准备重试"

        return False, ""
    
    async def _get_or_generate_frame(
        self,
        task_id: str,
        frame_type: str,  # "first" or "last"
        input_image_path: str,
        default_prompt: str,
        reference_url: Optional[str] = None,
        system_prompt: Optional[str] = None,
        fixed_url: Optional[str] = None,
        aspect_ratio: str = "9:16",
        image_size: str = "2K",
        response_format: str = "url"
    ) -> Optional[str]:
        """
        获取或生成帧图片
        
        优先级（互斥）:
        1. 如果有固定图片 → 直接使用
        2. 如果有参考图 + 系统提示词 → 使用多模态 LLM 生成提示词 → 生成帧
        3. 使用默认提示词 → 生成帧
        
        流程（有参考图时）:
        参考图 + 产品图 + 系统提示词 → Gemini 3 Pro (视觉) → 生成提示词
        提示词 + 产品图 → 图像生成 API → 首帧/尾帧
        
        Returns:
            帧图片路径，失败返回 None
        """
        frame_name = "首帧" if frame_type == "first" else "尾帧"
        
        # 情况1: 有固定图片（优先级最高）
        if fixed_url:
            fixed_path = str(settings.BASE_DIR / fixed_url)
            if Path(fixed_path).exists():
                print(f"[Generator] {frame_name}使用固定图片: {fixed_path}")
                return fixed_path
            else:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 10,
                    f"{frame_name}图片不存在", error_message=f"固定{frame_name}图片文件不存在: {fixed_url}"
                )
                return None
        
        # 情况2: 有参考图 + 系统提示词 → 使用多模态视觉生成提示词
        if reference_url and system_prompt:
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 15,
                f"分析参考图生成{frame_name}提示词..."
            )
            
            reference_path = str(settings.BASE_DIR / reference_url)
            
            if not Path(reference_path).exists():
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 15,
                    f"{frame_name}参考图不存在", error_message=f"参考图文件不存在: {reference_url}"
                )
                return None
            
            # 使用多模态视觉 LLM：同时看到参考图和产品图
            print(f"[Generator] {frame_name}使用多模态视觉生成提示词")
            print(f"[Generator] 参考图: {reference_path}")
            print(f"[Generator] 产品图: {input_image_path}")
            
            llm_result = await self.llm_api.generate_frame_prompt_with_vision(
                system_prompt=system_prompt,
                reference_image_path=reference_path,
                product_image_path=input_image_path
            )
            
            if llm_result["success"] and llm_result["prompt"] and llm_result["prompt"].strip():
                generated_prompt = llm_result["prompt"]
                print(f"[Generator] LLM 生成的提示词: {generated_prompt[:100]}...")
            else:
                # LLM 失败，直接终止
                error_msg = llm_result.get('error') or 'LLM 返回的提示词为空'
                print(f"[Generator] LLM 调用失败: {error_msg}")
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 20,
                    f"{frame_name}生成失败", error_message=f"LLM 生成提示词失败: {error_msg}"
                )
                return None
            
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 25,
                f"生成{frame_name}图片..."
            )
            
            # 使用生成的提示词 + 产品图 生成帧
            image_result = await self.image_api.generate_image(
                prompt=generated_prompt,
                reference_image_path=input_image_path,
                aspect_ratio=aspect_ratio,
                image_size=image_size,
                response_format=response_format
            )
            
            if not image_result["success"]:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 25,
                    f"{frame_name}生成失败", error_message=image_result["error"]
                )
                return None
            
            # 下载生成的图片
            generated_image_path = settings.OUTPUTS_DIR / f"{task_id}_{frame_type}_frame.jpg"
            if image_result["image_url"]:
                download_success = await self.image_api.download_image(
                    image_result["image_url"],
                    str(generated_image_path)
                )
                if not download_success:
                    await self._notify_progress(
                        task_id, TaskStatus.FAILED.value, 30,
                        f"{frame_name}下载失败", error_message=f"无法下载生成的{frame_name}图片"
                    )
                    return None
            
            return str(generated_image_path)
        
        # 情况3: 使用默认提示词生成
        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 20,
            f"生成{frame_name}中..."
        )
        
        # 检查默认提示词是否为空
        if not default_prompt or not default_prompt.strip():
            await self._notify_progress(
                task_id, TaskStatus.FAILED.value, 20,
                f"{frame_name}生成失败", error_message="模板中未配置图像提示词(image_prompt)"
            )
            return None
        
        print(f"[Generator] {frame_name}使用默认提示词: {default_prompt[:50]}...")
        
        image_result = await self.image_api.generate_image(
            prompt=default_prompt,
            reference_image_path=input_image_path,
            aspect_ratio=aspect_ratio,
            image_size=image_size,
            response_format=response_format
        )
        
        if not image_result["success"]:
            await self._notify_progress(
                task_id, TaskStatus.FAILED.value, 20,
                f"{frame_name}生成失败", error_message=image_result["error"]
            )
            return None
        
        # 下载生成的图片
        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 35,
            f"处理{frame_name}..."
        )
        
        generated_image_path = settings.OUTPUTS_DIR / f"{task_id}_{frame_type}_frame.jpg"
        
        if image_result["image_url"]:
            download_success = await self.image_api.download_image(
                image_result["image_url"],
                str(generated_image_path)
            )
            if not download_success:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 35,
                    f"{frame_name}下载失败", error_message=f"无法下载生成的{frame_name}图片"
                )
                return None
        
        return str(generated_image_path)
    
    async def _execute_first_last_frame_flow(
        self,
        task_id: str,
        input_image_path: str,
        image_prompt: str,
        video_prompt: str,
        fixed_frame_url: Optional[str],
        fixed_frame_position: Optional[str],
        first_frame_reference_url: Optional[str] = None,
        first_frame_system_prompt: Optional[str] = None,
        first_frame_fixed_url: Optional[str] = None,
        last_frame_reference_url: Optional[str] = None,
        last_frame_system_prompt: Optional[str] = None,
        last_frame_fixed_url: Optional[str] = None,
        last_frame_image_prompt: Optional[str] = None,
        image_aspect_ratio: str = "9:16",
        image_size: str = "2K",
        image_response_format: str = "url"
    ):
        """
        首尾帧生成流程:
        1. 分别获取或生成首帧和尾帧
        2. 首帧 + 尾帧 + 视频提示词 → 生成视频
        
        优先使用新的独立配置，如果没有则回退到旧的固定帧配置
        """
        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 5,
            "准备首尾帧..."
        )

        if self._is_cancelled(task_id):
            return

        use_new_first_config = first_frame_reference_url or first_frame_system_prompt or first_frame_fixed_url
        use_new_last_config = last_frame_reference_url or last_frame_system_prompt or last_frame_fixed_url

        first_frame_task = None
        last_frame_task = None

        if use_new_first_config:
            first_frame_task = self._get_or_generate_frame(
                task_id=task_id,
                frame_type="first",
                input_image_path=input_image_path,
                default_prompt=image_prompt,
                reference_url=first_frame_reference_url,
                system_prompt=first_frame_system_prompt,
                fixed_url=first_frame_fixed_url,
                aspect_ratio=image_aspect_ratio,
                image_size=image_size,
                response_format=image_response_format
            )
        elif fixed_frame_position == FixedFramePosition.FIRST.value and fixed_frame_url:
            fixed_path = str(settings.BASE_DIR / fixed_frame_url)
            if Path(fixed_path).exists():
                first_frame_path = fixed_path
                first_frame_task = None
            else:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 5,
                    "首帧图片不存在", error_message=f"固定首帧图片文件不存在: {fixed_frame_url}"
                )
                return
        else:
            first_frame_task = self._get_or_generate_frame(
                task_id=task_id,
                frame_type="first",
                input_image_path=input_image_path,
                default_prompt=image_prompt,
                reference_url=None,
                system_prompt=None,
                fixed_url=None,
                aspect_ratio=image_aspect_ratio,
                image_size=image_size,
                response_format=image_response_format
            )

        if use_new_last_config:
            last_frame_task = self._get_or_generate_frame(
                task_id=task_id,
                frame_type="last",
                input_image_path=input_image_path,
                default_prompt=last_frame_image_prompt or image_prompt,
                reference_url=last_frame_reference_url,
                system_prompt=last_frame_system_prompt,
                fixed_url=last_frame_fixed_url,
                aspect_ratio=image_aspect_ratio,
                image_size=image_size,
                response_format=image_response_format
            )
        elif fixed_frame_position == FixedFramePosition.LAST.value and fixed_frame_url:
            fixed_path = str(settings.BASE_DIR / fixed_frame_url)
            if Path(fixed_path).exists():
                last_frame_path = fixed_path
                last_frame_task = None
            else:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 5,
                    "尾帧图片不存在", error_message=f"固定尾帧图片文件不存在: {fixed_frame_url}"
                )
                return
        else:
            last_frame_task = self._get_or_generate_frame(
                task_id=task_id,
                frame_type="last",
                input_image_path=input_image_path,
                default_prompt=last_frame_image_prompt or image_prompt,
                reference_url=None,
                system_prompt=None,
                fixed_url=None,
                aspect_ratio=image_aspect_ratio,
                image_size=image_size,
                response_format=image_response_format
            )

        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 20,
            "首尾帧生成中..."
        )

        if first_frame_task and last_frame_task:
            first_result, last_result = await asyncio.gather(
                first_frame_task,
                last_frame_task,
                return_exceptions=True
            )

            if isinstance(first_result, Exception):
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 20,
                    "首帧生成失败", error_message=f"首帧生成异常: {str(first_result)}"
                )
                return

            if isinstance(last_result, Exception):
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 20,
                    "尾帧生成失败", error_message=f"尾帧生成异常: {str(last_result)}"
                )
                return

            first_frame_path = first_result
            last_frame_path = last_result

            if not first_frame_path:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 20,
                    "首帧生成失败", error_message="首帧生成返回空路径"
                )
                return

            if not last_frame_path:
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 20,
                    "尾帧生成失败", error_message="尾帧生成返回空路径"
                )
                return

        elif first_frame_task:
            first_frame_path = await first_frame_task
            if not first_frame_path:
                return
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 30,
                "首帧完成，生成尾帧..."
            )
            last_frame_path = await last_frame_task
            if not last_frame_path:
                return

        elif last_frame_task:
            last_frame_path = await last_frame_task
            if not last_frame_path:
                return
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 30,
                "尾帧完成，生成首帧..."
            )
            first_frame_path = await first_frame_task
            if not first_frame_path:
                return
        else:
            if not first_frame_path or not last_frame_path:
                return

        if self._is_cancelled(task_id):
            return
        
        # 更新生成的图片路径（保存首帧路径作为预览）
        async with async_session_maker() as session:
            query = select(Task).where(Task.id == task_id)
            result = await session.execute(query)
            task = result.scalar_one_or_none()
            if task:
                try:
                    task.generated_image = str(Path(first_frame_path).relative_to(settings.BASE_DIR))
                except ValueError:
                    task.generated_image = first_frame_path
                await session.commit()
        
        # 生成视频（支持自动重试）
        await self._notify_progress(
            task_id, TaskStatus.PROCESSING.value, 50,
            "生成视频中..."
        )

        max_video_retries = 2  # 最多重试2次
        for video_attempt in range(max_video_retries):
            if self._is_cancelled(task_id):
                return

            video_result = await self.video_api.generate_video(
                prompt=video_prompt,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path
            )

            if video_result["success"]:
                # 成功，开始等待完成
                await self._wait_for_video_completion(task_id, video_result["task_id"])
                return

            error_msg = video_result.get("error", "未知错误")

            should_retry, retry_message = self._check_if_retryable(error_msg)

            print(f"[Generator] 第 {video_attempt + 1} 次视频生成失败: {error_msg}")

            if should_retry and video_attempt < max_video_retries - 1:
                # 重试
                await self._notify_progress(
                    task_id, TaskStatus.PROCESSING.value, 50,
                    f"{retry_message}，{5 * (video_attempt + 1)}秒后重试..."
                )
                await asyncio.sleep(5 * (video_attempt + 1))
            else:
                # 不重试或次数用完，失败
                if should_retry:
                    error_note = f"（已重试 {video_attempt + 1} 次）"
                else:
                    error_note = ""
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, 50,
                    "视频生成失败", error_message=f"{error_msg}{error_note}"
                )
    
    async def _wait_for_video_completion(self, task_id: str, video_task_id: str):
        """等待视频生成完成"""
        max_retries = 120  # 最多等待10分钟（每5秒检查一次）
        retry_count = 0
        last_progress = 50  # 用于确保进度只增不减
        
        while retry_count < max_retries:
            if self._is_cancelled(task_id):
                return
            
            status_result = await self.video_api.check_task_status(video_task_id)
            
            # 计算进度: 视频生成占 50-90%
            api_progress = status_result.get("progress", 0)
            calculated_progress = 50 + int(api_progress * 0.4)
            
            # 确保进度只增不减
            if calculated_progress > last_progress:
                last_progress = calculated_progress
            
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, last_progress,
                f"生成中 ({api_progress}%)..."
            )
            
            if status_result["status"] == "completed":
                # 下载视频
                await self._notify_progress(
                    task_id, TaskStatus.PROCESSING.value, 95,
                    "处理中..."
                )
                
                output_video_path = settings.OUTPUTS_DIR / f"{task_id}_output.mp4"
                download_success = await self.video_api.download_video(
                    status_result["video_url"],
                    str(output_video_path)
                )
                
                if download_success:
                    await self._notify_progress(
                        task_id, TaskStatus.COMPLETED.value, 100,
                        "生成完成",
                        output_video=str(output_video_path.relative_to(settings.BASE_DIR))
                    )
                else:
                    await self._notify_progress(
                        task_id, TaskStatus.FAILED.value, 95,
                        "视频下载失败", error_message="无法下载生成的视频"
                    )
                return
                
            elif status_result["status"] == "failed":
                await self._notify_progress(
                    task_id, TaskStatus.FAILED.value, last_progress,
                    "视频生成失败", error_message=status_result.get("error", "未知错误")
                )
                return
            
            # 等待后重试
            await asyncio.sleep(5)
            retry_count += 1
        
        # 超时
        await self._notify_progress(
            task_id, TaskStatus.FAILED.value, 90,
            "生成超时", error_message="视频生成超时，请稍后重试"
        )
    
    async def _execute_workflow_mode(self, task_id: str, task: Task, template: Template, workflow_config: dict):
        """
        使用 FlowForge 工作流执行任务
        """
        try:
            print(f"[Generator] 开始执行工作流模式，任务ID: {task_id}")
            
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 10,
                "初始化工作流..."
            )
            
            # 准备用户输入数据
            # task.user_inputs 应该包含用户在前端填写的数据
            user_inputs = task.user_inputs or {}
            
            # 如果工作流需要用户上传的图片，添加到 user_inputs
            if task.input_image:
                input_image_path = str(settings.BASE_DIR / task.input_image)
                
                # 读取图片并转换为 base64（供工作流使用）
                try:
                    import base64
                    with open(input_image_path, 'rb') as f:
                        image_data = f.read()
                        # 检测图片类型
                        import imghdr
                        image_type = imghdr.what(None, h=image_data) or 'jpeg'
                        mime_type = f"image/{image_type}"
                        base64_data = base64.b64encode(image_data).decode('utf-8')
                        image_base64_url = f"data:{mime_type};base64,{base64_data}"
                    
                    # 替换所有的图片占位符
                    for key, value in list(user_inputs.items()):
                        if isinstance(value, str) and value.startswith('{{uploaded_image:'):
                            # 提取变量名
                            var_name = value.replace('{{uploaded_image:', '').replace('}}', '')
                            user_inputs[key] = image_base64_url
                            print(f"[Generator] 已将上传的图片转换为 base64 并赋值给: {key}")
                    
                    # 如果没有被任何变量使用，也添加一个通用的 input_image
                    if 'input_image' not in user_inputs:
                        user_inputs['input_image'] = image_base64_url
                        
                except Exception as e:
                    print(f"[Generator] 读取图片失败: {e}")
            
            print(f"[Generator] 用户输入变量数: {len(user_inputs)}")
            # 不打印完整的 base64，太长了
            for key, value in user_inputs.items():
                if isinstance(value, str) and value.startswith('data:image'):
                    print(f"[Generator]   - {key}: [base64 图片数据, {len(value)} 字符]")
                else:
                    print(f"[Generator]   - {key}: {value}")
            
            # 创建工作流执行器
            executor = WorkflowExecutor()
            
            await self._notify_progress(
                task_id, TaskStatus.PROCESSING.value, 20,
                "执行工作流节点..."
            )
            
            # 执行工作流
            result = await executor.execute_workflow(workflow_config, user_inputs)
            
            print(f"[Generator] 工作流执行完成")
            print(f"[Generator] 最终输出类型: {result['final_output'].get('type')}")
            
            # 获取最终输出（通常是视频）
            final_output = result['final_output']
            
            if final_output.get('type') == 'video':
                video_url = final_output.get('url')
                
                if video_url:
                    await self._notify_progress(
                        task_id, TaskStatus.PROCESSING.value, 80,
                        "下载生成的视频..."
                    )
                    
                    # 下载视频
                    output_dir = settings.STORAGE_OUTPUTS_DIR
                    output_video_path = output_dir / f"video_{task_id}.mp4"
                    
                    download_success = await self._download_file(video_url, output_video_path)
                    
                    if download_success:
                        await self._notify_progress(
                            task_id, TaskStatus.COMPLETED.value, 100,
                            "生成完成",
                            output_video=str(output_video_path.relative_to(settings.BASE_DIR))
                        )
                    else:
                        await self._notify_progress(
                            task_id, TaskStatus.FAILED.value, 80,
                            "视频下载失败", error_message="无法下载生成的视频"
                        )
                else:
                    await self._notify_progress(
                        task_id, TaskStatus.FAILED.value, 80,
                        "工作流执行失败", error_message="工作流未返回视频 URL"
                    )
            else:
                # 如果最终输出不是视频（例如只是图片），也标记为完成
                await self._notify_progress(
                    task_id, TaskStatus.COMPLETED.value, 100,
                    "工作流执行完成（非视频输出）",
                    error_message=f"输出类型: {final_output.get('type')}, 输出: {final_output.get('output')[:100] if final_output.get('output') else 'None'}"
                )
                
        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            print(f"[Generator] 工作流执行出错: {e}\n{error_trace}")
            
            await self._notify_progress(
                task_id, TaskStatus.FAILED.value, 0,
                "工作流执行失败", error_message=str(e)
            )

