"""
任务相关 API 路由
"""
import uuid
import json
import aiofiles
import httpx
from datetime import datetime
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from backend.database import get_db
from backend.models.task import Task, TaskStatus
from backend.models.template import Template
from backend.schemas import TaskResponse, TaskListResponse, MessageResponse
from backend.config import settings
from backend.services.generator import GeneratorService

router = APIRouter(prefix="/tasks", tags=["任务"])


@router.post("/test-form", summary="测试 Form 数据接收")
async def test_form_data(
    template_id: str = Form(...),
    user_inputs: Optional[str] = Form(None)
):
    """测试接收 Form 数据"""
    print(f"\n========== 测试 Form 数据 ==========")
    print(f"[Test] template_id: {template_id}")
    print(f"[Test] user_inputs: {user_inputs}")
    print(f"========================================\n")
    return {"template_id": template_id, "user_inputs": user_inputs}


@router.post("/upload-base64-image", summary="上传 base64 图片")
async def upload_base64_image(
    image_data: str = Form(..., description="base64 图片数据"),
):
    """
    上传 base64 格式的图片，返回本地路径
    """
    try:
        import base64
        import re
        
        print(f"[Tasks] 接收到 base64 图片，大小: {len(image_data)} 字符")
        
        # 提取 base64 数据
        match = re.match(r'data:image/(\w+);base64,(.+)', image_data)
        if not match:
            raise HTTPException(status_code=400, detail="无效的 base64 图片格式")
        
        image_format = match.group(1)
        image_bytes = base64.b64decode(match.group(2))
        
        # 生成临时文件名
        temp_id = str(uuid.uuid4())
        filename = f"temp_{temp_id}.{image_format}"
        save_path = settings.OUTPUTS_DIR / filename
        
        # 保存文件
        async with aiofiles.open(save_path, 'wb') as f:
            await f.write(image_bytes)
        
        relative_path = str(save_path.relative_to(settings.BASE_DIR))
        print(f"[Tasks] ✓ base64 图片已保存: {relative_path}")
        
        return {"path": relative_path}
    
    except Exception as e:
        print(f"[Tasks] ❌ 上传 base64 图片失败: {e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.post("/download-external-url", summary="下载外部 URL 并保存到本地")
async def download_external_url(
    url: str = Form(..., description="外部资源 URL"),
    file_type: str = Form(..., description="文件类型: image 或 video")
):
    """
    下载外部 URL 的资源（图片或视频）并保存到本地
    返回本地路径
    """
    try:
        print(f"[Tasks] 开始下载外部 URL: {url[:100]}...")
        print(f"[Tasks] 文件类型: {file_type}")
        
        # 下载文件
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            
            content = response.content
            print(f"[Tasks] ✓ 下载完成，大小: {len(content) / 1024 / 1024:.2f} MB")
            
            # 确定文件扩展名
            content_type = response.headers.get('content-type', '').lower()
            if file_type == 'video':
                if 'mp4' in content_type or url.endswith('.mp4'):
                    ext = 'mp4'
                elif 'webm' in content_type or url.endswith('.webm'):
                    ext = 'webm'
                else:
                    ext = 'mp4'  # 默认
            else:  # image
                if 'png' in content_type or url.endswith('.png'):
                    ext = 'png'
                elif 'jpeg' in content_type or 'jpg' in content_type or url.endswith('.jpg') or url.endswith('.jpeg'):
                    ext = 'jpg'
                else:
                    ext = 'png'  # 默认
            
            # 生成文件名
            file_id = str(uuid.uuid4())
            filename = f"downloaded_{file_id}.{ext}"
            save_path = settings.OUTPUTS_DIR / filename
            
            # 保存文件
            async with aiofiles.open(save_path, 'wb') as f:
                await f.write(content)
            
            relative_path = str(save_path.relative_to(settings.BASE_DIR))
            print(f"[Tasks] ✓ 文件已保存到: {relative_path}")
            
            return {"path": relative_path}
    
    except httpx.HTTPError as e:
        print(f"[Tasks] ❌ 下载失败: {e}")
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")
    except Exception as e:
        print(f"[Tasks] ❌ 保存失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")


@router.post("", response_model=TaskResponse, summary="创建生成任务")
async def create_task(
    template_id: str = Form(..., description="模板ID"),
    product_image: UploadFile = File(..., description="产品图片"),
    user_inputs: Optional[str] = Form(None, description="用户输入数据（JSON 字符串）"),
    db: AsyncSession = Depends(get_db)
):
    """
    创建新的视频生成任务
    
    - **template_id**: 要使用的模板ID
    - **product_image**: 用户上传的产品图片
    - **user_inputs**: 用户输入的变量数据（JSON 字符串格式）
    
    返回创建的任务信息，前端可以通过WebSocket订阅进度更新
    """
    print(f"\n========== 创建任务请求 ==========")
    print(f"[Tasks] 模板ID: {template_id}")
    print(f"[Tasks] 图片文件名: {product_image.filename}")
    print(f"[Tasks] 图片类型: {product_image.content_type}")
    print(f"[Tasks] 用户输入: {user_inputs}")
    
    # 解析 user_inputs
    user_inputs_dict = {}
    if user_inputs:
        try:
            user_inputs_dict = json.loads(user_inputs)
            print(f"[Tasks] 解析后的用户输入: {user_inputs_dict}")
        except json.JSONDecodeError as e:
            print(f"[Tasks] ❌ JSON 解析失败: {e}")
            raise HTTPException(status_code=400, detail="user_inputs 必须是有效的 JSON 字符串")
    
    # 验证模板是否存在
    template_query = select(Template).where(
        Template.id == template_id,
        Template.is_active == True
    )
    result = await db.execute(template_query)
    template = result.scalar_one_or_none()
    
    # 检查模板是否被删除（软删除或硬删除）
    if not template:
        print(f"[Tasks] ❌ 模板不存在或已禁用: {template_id}")
        # 检查模板是否存在于数据库中
        exists_query = select(Template).where(Template.id == template_id)
        exists_result = await db.execute(exists_query)
        exists_template = exists_result.scalar_one_or_none()
        
        if exists_template:
            # 模板存在但已禁用
            raise HTTPException(
                status_code=404, 
                detail="该模板已禁用，无法使用。请联系管理员或选择其他模板。"
            )
        else:
            # 模板已被删除
            raise HTTPException(
                status_code=404, 
                detail="该模板已被删除，无法复刻。您可以从模板列表中选择其他模板进行复刻。"
            )
    
    print(f"[Tasks] ✓ 找到模板: {template.name}")
    print(f"[Tasks] 模板类型: {template.template_type}")
    print(f"[Tasks] 是否有工作流配置: {bool(template.workflow_config)}")
    
    # 验证文件类型
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if product_image.content_type not in allowed_types:
        print(f"[Tasks] ❌ 不支持的图片格式: {product_image.content_type}")
        raise HTTPException(
            status_code=400, 
            detail=f"不支持的图片格式，仅支持: {', '.join(allowed_types)}"
        )
    
    # 生成任务ID和文件名
    task_id = str(uuid.uuid4())
    file_ext = Path(product_image.filename).suffix or ".jpg"
    input_filename = f"{task_id}_input{file_ext}"
    input_path = settings.UPLOADS_DIR / input_filename
    
    print(f"[Tasks] 任务ID: {task_id}")
    print(f"[Tasks] 保存路径: {input_path}")
    
    # 保存上传的图片
    try:
        async with aiofiles.open(input_path, "wb") as f:
            content = await product_image.read()
            await f.write(content)
        print(f"[Tasks] ✓ 图片已保存 ({len(content)} bytes)")
    except Exception as e:
        print(f"[Tasks] ❌ 保存图片失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存图片失败: {str(e)}")
    
    # 创建任务记录
    task = Task(
        id=task_id,
        template_id=template_id,
        status=TaskStatus.PENDING.value,
        progress=0,
        input_image=str(input_path.relative_to(settings.BASE_DIR)),
        current_step="等待处理",
        user_inputs=user_inputs_dict if user_inputs_dict else None
    )
    
    db.add(task)
    await db.commit()
    await db.refresh(task)
    
    print(f"[Tasks] ✓ 任务记录已创建")
    
    # 更新模板使用次数
    template.use_count += 1
    await db.commit()
    
    # 启动异步生成任务
    print(f"[Tasks] 启动异步生成任务...")
    generator = GeneratorService()
    await generator.start_task(task_id)
    
    print(f"[Tasks] ✓ 任务已提交给生成器")
    print(f"========================================\n")
    
    return TaskResponse.model_validate(task)


@router.post("/create-frontend-task", response_model=TaskResponse, summary="创建前端工作流任务")
async def create_frontend_task(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    创建一个前端执行的工作流任务（先创建记录，状态为 processing）
    
    接收 FormData:
    - **template_id**: 使用的模板ID
    - **user_inputs**: 用户输入的参数（JSON 字符串，可选）
    
    返回任务ID，前端可以开始执行工作流，完成后调用 update-task-result 更新结果
    """
    try:
        print(f"\n========== 创建前端任务 ==========")
        print(f"[Tasks] 收到请求")
        print(f"[Tasks] Content-Type: {request.headers.get('content-type')}")
        
        # 手动解析 FormData
        form_data = await request.form()
        print(f"[Tasks] 收到的 FormData 字段: {list(form_data.keys())}")
        print(f"[Tasks] FormData 内容:")
        for key, value in form_data.items():
            print(f"[Tasks]   - {key}: {repr(value)[:100]}")
        
        template_id = form_data.get('template_id')
        user_inputs_str = form_data.get('user_inputs')
        
        print(f"[Tasks] 提取的 template_id: {repr(template_id)}")
        print(f"[Tasks] 提取的 user_inputs: {repr(user_inputs_str)}")
        
        if not template_id:
            print(f"[Tasks] ❌ template_id 为空或未提供")
            raise HTTPException(status_code=400, detail="缺少 template_id 参数")
        
        # 解析 user_inputs
        user_inputs_dict = {}
        if user_inputs_str:
            try:
                user_inputs_dict = json.loads(user_inputs_str)
                print(f"[Tasks] 用户输入: {list(user_inputs_dict.keys())}")
            except json.JSONDecodeError as e:
                print(f"[Tasks] ❌ JSON 解析失败: {e}")
                raise HTTPException(status_code=400, detail="user_inputs 必须是有效的 JSON 字符串")
        
        # 验证模板是否存在
        template_query = select(Template).where(Template.id == template_id)
        result = await db.execute(template_query)
        template = result.scalar_one_or_none()
        
        if not template:
            print(f"[Tasks] ❌ 模板不存在: {template_id}")
            raise HTTPException(status_code=404, detail="模板不存在")
        
        print(f"[Tasks] ✓ 找到模板: {template.name}")
        
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 创建任务记录 - 初始状态为 processing
        task = Task(
            id=task_id,
            template_id=template_id,
            status=TaskStatus.PROCESSING.value,
            progress=0,
            input_image="frontend_workflow",  # 标记为前端工作流
            current_step="准备执行工作流...",
            user_inputs=user_inputs_dict if user_inputs_dict else None,
        )
        
        db.add(task)
        await db.commit()
        await db.refresh(task)
        
        print(f"[Tasks] ✓ 任务已创建，ID: {task_id}")
        print(f"========================================\n")
        
        return TaskResponse.model_validate(task)
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[Tasks] ❌ 创建任务时发生异常: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"创建任务失败: {str(e)}")


@router.put("/{task_id}/result", response_model=TaskResponse, summary="更新任务结果")
async def update_task_result(
    task_id: str,
    output_url: str = Form(..., description="生成结果的URL"),
    output_type: str = Form(..., description="输出类型: image 或 video"),
    execution_log: Optional[str] = Form(None, description="所有执行结果的JSON字符串"),
    db: AsyncSession = Depends(get_db)
):
    """
    更新任务的生成结果（前端执行完成后调用）
    
    - **task_id**: 任务ID
    - **output_url**: 生成的结果URL（图片或视频）
    - **output_type**: 输出类型（image 或 video）
    - **execution_log**: 所有节点输出结果的JSON字符串（可选）
    """
    print(f"\n========== 更新任务结果 ==========")
    print(f"[Tasks] 任务ID: {task_id}")
    print(f"[Tasks] 输出类型: {output_type}")
    print(f"[Tasks] 输出URL: {output_url[:100]}...")
    if execution_log:
        print(f"[Tasks] 执行日志长度: {len(execution_log)} 字符")
    
    # 查找任务
    task_query = select(Task).where(Task.id == task_id)
    result = await db.execute(task_query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 更新任务状态和结果
    task.status = TaskStatus.COMPLETED.value
    task.progress = 100
    task.current_step = "生成完成"
    task.completed_at = datetime.utcnow()
    
    if output_type == 'image':
        task.generated_image = output_url
    else:
        task.output_video = output_url
    
    # 保存所有执行结果
    if execution_log:
        task.execution_log = execution_log
        print(f"[Tasks] ✓ 已保存执行日志")
    
    await db.commit()
    await db.refresh(task)
    
    print(f"[Tasks] ✓ 任务结果已更新")
    print(f"========================================\n")
    
    # 更新模板使用次数
    template_query = select(Template).where(Template.id == task.template_id)
    result = await db.execute(template_query)
    template = result.scalar_one_or_none()
    if template:
        template.use_count += 1
        await db.commit()
    
    return TaskResponse.model_validate(task)


@router.post("/save-generated", response_model=TaskResponse, summary="保存前端生成的结果（旧版，已废弃）")
async def save_generated_task(
    template_id: str = Form(..., description="模板ID"),
    output_url: Optional[str] = Form(None, description="生成结果的URL（图片或视频）"),
    output_type: Optional[str] = Form(None, description="输出类型: image 或 video"),
    user_inputs: Optional[str] = Form(None, description="用户输入数据（JSON 字符串）"),
    db: AsyncSession = Depends(get_db)
):
    """
    【已废弃】请使用 create-frontend-task + update-task-result
    """
    print(f"\n========== 保存生成结果（旧版API） ==========")
    print(f"[Tasks] 模板ID: {template_id}")
    print(f"[Tasks] 输出类型: {output_type}")
    print(f"[Tasks] 输出URL: {output_url[:100] if output_url else 'None'}...")
    
    # 解析 user_inputs
    user_inputs_dict = {}
    if user_inputs:
        try:
            user_inputs_dict = json.loads(user_inputs)
            print(f"[Tasks] 用户输入: {list(user_inputs_dict.keys())}")
        except json.JSONDecodeError as e:
            print(f"[Tasks] ❌ JSON 解析失败: {e}")
            raise HTTPException(status_code=400, detail="user_inputs 必须是有效的 JSON 字符串")
    
    # 验证模板是否存在
    template_query = select(Template).where(Template.id == template_id)
    result = await db.execute(template_query)
    template = result.scalar_one_or_none()
    
    if not template:
        print(f"[Tasks] ❌ 模板不存在: {template_id}")
        raise HTTPException(status_code=404, detail="模板不存在")
    
    print(f"[Tasks] ✓ 找到模板: {template.name}")
    
    # 生成任务ID
    task_id = str(uuid.uuid4())
    
    # 创建任务记录 - 简化版，只保存URL
    task = Task(
        id=task_id,
        template_id=template_id,
        status=TaskStatus.COMPLETED.value,
        progress=100,
        input_image="frontend_generated",  # 标记为前端生成
        generated_image=output_url if output_type == 'image' else None,  # 图片URL
        output_video=output_url if output_type == 'video' else None,  # 视频URL
        current_step="生成完成",
        user_inputs=user_inputs_dict if user_inputs_dict else None,
        completed_at=datetime.utcnow()
    )
    
    db.add(task)
    await db.commit()
    await db.refresh(task)
    
    print(f"[Tasks] ✓ 任务已保存")
    print(f"[Tasks] 任务ID: {task_id}")
    print(f"========================================\n")
    
    # 更新模板使用次数
    template.use_count += 1
    await db.commit()
    
    return TaskResponse.model_validate(task)


@router.get("", response_model=TaskListResponse, summary="获取任务列表")
async def get_tasks(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    status: Optional[str] = Query(None, description="按状态筛选"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取任务列表
    
    - **page**: 页码
    - **page_size**: 每页数量
    - **status**: 可选，按状态筛选 (pending/processing/completed/failed)
    """
    query = select(Task)
    
    if status:
        query = query.where(Task.status == status)
    
    # 按创建时间倒序
    query = query.order_by(Task.created_at.desc())
    
    # 计算总数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # 分页
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    return TaskListResponse(
        total=total,
        items=[TaskResponse.model_validate(t) for t in tasks]
    )


@router.get("/{task_id}", response_model=TaskResponse, summary="获取任务详情")
async def get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """根据ID获取任务详情"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return TaskResponse.model_validate(task)


@router.post("/{task_id}/cancel", response_model=MessageResponse, summary="取消任务")
async def cancel_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """取消进行中的任务"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if task.status not in [TaskStatus.PENDING.value, TaskStatus.PROCESSING.value]:
        raise HTTPException(status_code=400, detail="只能取消等待中或处理中的任务")
    
    task.status = TaskStatus.CANCELLED.value
    task.current_step = "已取消"
    task.completed_at = datetime.utcnow()
    
    await db.commit()
    
    # 通知生成器取消任务
    generator = GeneratorService()
    await generator.cancel_task(task_id)
    
    return MessageResponse(message="任务已取消")


@router.post("/{task_id}/retry-download", response_model=TaskResponse, summary="重新下载视频")
async def retry_download_video(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    重新下载失败的视频
    适用于视频生成成功但下载失败的情况
    """
    from backend.services.video_api import VideoAPIService

    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 检查任务状态
    if task.status == "completed":
        # 视频已经下载成功，不需要重试
        raise HTTPException(status_code=400, detail="视频已经下载成功，无需重试")

    if task.status == "failed" and not task.error_message:
        raise HTTPException(status_code=400, detail="任务失败，需要重新生成")

    if task.status in [TaskStatus.PENDING.value, TaskStatus.PROCESSING.value]:
        raise HTTPException(status_code=400, detail="任务仍在处理中，无法下载")

    # 检查是否有视频 URL（视频生成成功了，但下载失败了）
    if not task.output_video:
        raise HTTPException(status_code=400, detail="没有视频URL，无法下载")

    # 更新任务状态为处理中
    task.status = TaskStatus.PROCESSING.value
    task.progress = 90
    task.current_step = "正在重新下载视频..."
    task.error_message = None  # 清除之前的错误
    await db.commit()

    # 尝试下载视频
    video_api = VideoAPIService()
    output_video_path = settings.OUTPUTS_DIR / f"{task_id}_output.mp4"

    download_success = await video_api.download_video(
        task.output_video,
        str(output_video_path)
    )

    if download_success:
        task.status = TaskStatus.COMPLETED.value
        task.progress = 100
        task.current_step = "生成完成"
        task.output_video = str(output_video_path.relative_to(settings.BASE_DIR))
        await db.commit()

        return TaskResponse.model_validate(task)
    else:
        # 下载仍然失败
        task.status = "failed"
        task.current_step = "视频下载失败"
        task.error_message = "视频生成成功，但下载失败。请稍后重试或联系管理员。"
        await db.commit()

        raise HTTPException(
            status_code=500,
            detail="视频下载失败，请稍后重试"
        )


@router.delete("/{task_id}", response_model=MessageResponse, summary="删除任务")
async def delete_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """删除任务及其相关文件"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 删除相关文件
    files_to_delete = [
        task.input_image,
        task.generated_image,
        task.output_video
    ]
    
    for file_path in files_to_delete:
        if file_path:
            full_path = settings.BASE_DIR / file_path
            if full_path.exists():
                full_path.unlink()
    
    # 删除任务记录
    await db.delete(task)
    await db.commit()
    
    return MessageResponse(message="任务已删除")
