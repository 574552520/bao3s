"""
管理后台 API 路由
"""
import uuid
import aiofiles
import re
import subprocess
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import attributes, selectinload

from backend.database import get_db
from backend.models.template import Template
from backend.models.task import Task, TaskStatus
from backend.schemas import (
    TemplateCreate, TemplateUpdate, TemplateResponse,
    TemplateListResponse, TaskListResponse, TaskResponse, MessageResponse
)
from backend.config import settings
from backend.websocket.progress import ws_manager

router = APIRouter(prefix="/admin", tags=["管理后台"])


async def extract_video_thumbnail(video_path: Path) -> Optional[str]:
    """
    从视频文件提取首帧作为缩略图
    
    Args:
        video_path: 视频文件路径
    
    Returns:
        缩略图相对路径，失败返回 None
    """
    try:
        print(f"[DEBUG] 开始提取缩略图: {video_path}")
        
        # 使用 ffmpeg 提取首帧
        thumbnail_filename = f"thumb_{video_path.stem}.jpg"
        thumbnail_path = settings.TEMPLATES_DIR / thumbnail_filename
        
        print(f"[DEBUG] 缩略图目标路径: {thumbnail_path}")
        
        # 构建 ffmpeg 命令
        cmd = [
            'ffmpeg',
            '-i', str(video_path),
            '-vframes', '1',  # 只提取一帧
            '-vf', 'scale=360:-1',  # 缩放到宽度360px，保持宽高比
            '-y',  # 覆盖已存在的文件
            str(thumbnail_path)
        ]
        
        print(f"[DEBUG] 执行命令: {' '.join(cmd[:5])}...")
        
        # 使用同步方式运行 ffmpeg (Windows 兼容性更好)
        import subprocess
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
        
        if result.returncode == 0 and thumbnail_path.exists():
            # 返回相对路径
            relative_path = str(thumbnail_path.relative_to(settings.BASE_DIR)).replace("\\", "/")
            print(f"[DEBUG] [OK] 缩略图生成成功: {relative_path}")
            return relative_path
        else:
            print(f"[DEBUG] [ERROR] FFmpeg 失败，返回码: {result.returncode}")
            if result.stderr:
                error_msg = result.stderr.decode('utf-8', errors='ignore')[:500]
                print(f"[DEBUG] 错误信息: {error_msg}")
            return None
            
    except Exception as e:
        print(f"[DEBUG] [ERROR] 提取缩略图异常: {e}")
        import traceback
        traceback.print_exc()
        return None


@router.post("/upload", summary="通用文件上传")
async def admin_upload_file(
    file: UploadFile = File(..., description="文件"),
    db: AsyncSession = Depends(get_db)
):
    ext = Path(file.filename).suffix
    if not ext:
        ext = ".jpg"

    filename = f"upload_{uuid.uuid4()}{ext}"
    file_path = settings.UPLOADS_DIR / filename

    if not file_path.parent.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(await file.read())

    url = str(file_path.relative_to(settings.BASE_DIR))
    url = url.replace("\\", "/")

    return {"url": url}


@router.post("/upload-preview-video", summary="上传预览视频")
async def admin_upload_preview_video(
    video: UploadFile = File(..., description="预览视频文件")
):
    """轻量化上传:直接保存视频文件,返回路径"""
    # 验证文件类型
    if not video.content_type or not video.content_type.startswith('video/'):
        raise HTTPException(status_code=400, detail="只能上传视频文件")
    
    # 验证文件大小 (50MB)
    content = await video.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="视频文件不能超过 50MB")
    
    # 生成文件名
    ext = Path(video.filename).suffix or '.mp4'
    filename = f"preview_{uuid.uuid4()}{ext}"
    file_path = settings.TEMPLATES_DIR / filename
    
    # 确保目录存在
    if not file_path.parent.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 保存文件
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)
    
    # 返回可访问的 URL 路径
    url = '/' + str(file_path.relative_to(settings.BASE_DIR)).replace("\\", "/")
    
    print(f"[DEBUG] 预览视频已上传: {url}")
    
    return {"url": url}


@router.get("/templates", response_model=TemplateListResponse, summary="获取所有模板（管理）")
async def admin_get_templates(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    include_inactive: bool = Query(False),
    db: AsyncSession = Depends(get_db)
):
    """获取所有模板"""
    query = select(Template).options(selectinload(Template.tag_list))

    if not include_inactive:
        query = query.where(Template.is_active == True)

    query = query.order_by(Template.created_at.desc())

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    templates = result.scalars().all()

    return {
        "total": total,
        "items": templates  # 直接返回模型对象，Pydantic 会自动序列化
    }


@router.get("/templates/{template_id}", response_model=TemplateResponse, summary="获取模板详情")
async def admin_get_template(
    template_id: str,
    db: AsyncSession = Depends(get_db)
):
    """获取单个模板详情（管理）"""
    query = select(Template).options(selectinload(Template.tag_list)).where(Template.id == template_id)
    result = await db.execute(query)
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")

    print(f"[DEBUG] 获取模板 {template_id}:")
    print(f"[DEBUG] - name: {template.name}")
    print(f"[DEBUG] - preview_video: {template.preview_video}")
    print(f"[DEBUG] - thumbnail: {template.thumbnail}")
    print(f"[DEBUG] - workflow_config 类型: {type(template.workflow_config)}")
    print(f"[DEBUG] - workflow_config: {template.workflow_config}")

    # 确保 workflow_config 中包含 previewVideoUrl（从 preview_video 字段同步）
    # 深拷贝避免修改数据库对象
    import copy
    workflow_config = copy.deepcopy(template.workflow_config) if template.workflow_config else {}
    
    if template.preview_video:
        if isinstance(workflow_config, dict):
            # 如果 workflow_config 中没有 previewVideoUrl，从 preview_video 补充
            if not workflow_config.get('previewVideoUrl'):
                workflow_config['previewVideoUrl'] = template.preview_video
                print(f"[DEBUG] - 补充 previewVideoUrl 到 workflow_config: {template.preview_video}")
            else:
                print(f"[DEBUG] - workflow_config 已有 previewVideoUrl: {workflow_config.get('previewVideoUrl')}")
        else:
            print(f"[DEBUG] - 警告: workflow_config 不是字典类型，无法补充 previewVideoUrl")
    else:
        print(f"[DEBUG] - 注意: template.preview_video 为空")

    return {
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "template_type": template.template_type,
        "category": template.category,
        "is_active": template.is_active,
        "use_count": template.use_count,
        "thumbnail": template.thumbnail,
        "preview_video": template.preview_video,
        "workflow_config": workflow_config,  # 使用处理后的 workflow_config
        "image_prompt": template.image_prompt,
        "video_prompt": template.video_prompt,
        "created_at": template.created_at,
        "updated_at": template.updated_at
    }


@router.post("/templates", response_model=TemplateResponse, summary="创建模板")
async def admin_create_template(
    data: TemplateCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建新模板 - 轻量化版本"""
    # 从 workflow_config 中提取 previewVideoUrl (现在是文件路径)
    preview_video = None
    thumbnail = None
    
    if data.workflow_config and isinstance(data.workflow_config, dict):
        preview_video_url = data.workflow_config.get('previewVideoUrl')
        
        # 如果有预览视频路径
        if preview_video_url:
            # 保存完整的URL路径(带 '/')
            preview_video = preview_video_url
            
            # 转换为文件系统路径用于提取缩略图
            relative_path = preview_video_url.lstrip('/')
            video_full_path = settings.BASE_DIR / relative_path
            if video_full_path.exists():
                try:
                    thumbnail = await extract_video_thumbnail(video_full_path)
                    if thumbnail:
                        # 缩略图也保存为完整URL路径
                        thumbnail = '/' + thumbnail
                        print(f"[DEBUG] [OK] 缩略图已生成: {thumbnail}")
                except Exception as e:
                    print(f"[DEBUG] 提取缩略图失败: {e}")
    
    template = Template(
        id=str(uuid.uuid4()),
        name=data.name,
        description=data.description,
        template_type=data.template_type,
        category=data.category,
        image_prompt=data.image_prompt,
        video_prompt=data.video_prompt,
        is_active=data.is_active,
        workflow_config=data.workflow_config,
        preview_video=preview_video,
        thumbnail=thumbnail
    )

    db.add(template)
    
    # 标记 workflow_config 字段已修改（确保 JSON 字段被正确保存）
    if template.workflow_config:
        attributes.flag_modified(template, 'workflow_config')
    
    await db.commit()
    await db.refresh(template)

    return template


# 特殊操作路由 - 必须在通用的 PUT /templates/{template_id} 之前定义
@router.post("/templates/{template_id}/toggle", summary="切换模板启用/禁用状态")
async def admin_toggle_template_status(
    template_id: str,
    db: AsyncSession = Depends(get_db)
):
    """切换模板的启用/禁用状态"""
    query = select(Template).where(Template.id == template_id)
    result = await db.execute(query)
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")

    # 切换状态
    template.is_active = not template.is_active
    await db.commit()
    await db.refresh(template)

    return {
        "message": f"模板已{'启用' if template.is_active else '禁用'}",
        "is_active": template.is_active
    }


@router.post("/templates/{template_id}/duplicate", response_model=TemplateResponse, summary="另存为工作流（复制模板）")
async def admin_duplicate_template(
    template_id: str,
    new_name: str = Query(..., description="新工作流名称"),
    db: AsyncSession = Depends(get_db)
):
    """复制现有模板，创建一个新的工作流（另存为功能）"""
    # 查询原模板（包含标签关系）
    query = select(Template).options(selectinload(Template.tag_list)).where(Template.id == template_id)
    result = await db.execute(query)
    original_template = result.scalar_one_or_none()

    if not original_template:
        raise HTTPException(status_code=404, detail="原模板不存在")

    # 创建新模板（复制所有字段）
    new_template = Template(
        id=str(uuid.uuid4()),
        name=new_name,
        description=original_template.description,
        template_type=original_template.template_type,
        category=original_template.category,
        image_prompt=original_template.image_prompt,
        video_prompt=original_template.video_prompt,
        is_active=original_template.is_active,
        workflow_config=original_template.workflow_config,  # 复制完整工作流配置
        preview_video=original_template.preview_video,
        thumbnail=original_template.thumbnail
    )

    db.add(new_template)
    
    # 复制标签关联
    if original_template.tag_list:
        new_template.tag_list.extend(original_template.tag_list)
    
    await db.commit()
    await db.refresh(new_template)

    return {
        "id": new_template.id,
        "name": new_template.name,
        "description": new_template.description,
        "template_type": new_template.template_type,
        "category": new_template.category,
        "image_prompt": new_template.image_prompt,
        "video_prompt": new_template.video_prompt,
        "is_active": new_template.is_active,
        "workflow_config": new_template.workflow_config,
        "preview_video": new_template.preview_video,
        "thumbnail": new_template.thumbnail,
        "tag_list": [{"id": tag.id, "name": tag.name, "color": tag.color} for tag in new_template.tag_list],
        "created_at": new_template.created_at,
        "updated_at": new_template.updated_at
    }


@router.put("/templates/{template_id}", summary="更新模板")
async def admin_update_template(
    template_id: str,
    data: TemplateUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新模板"""
    query = select(Template).where(Template.id == template_id)
    result = await db.execute(query)
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")

    # 更新基础字段
    if data.name is not None:
        template.name = data.name
    if data.description is not None:
        template.description = data.description
    if data.category is not None:
        template.category = data.category
    if data.image_prompt is not None:
        template.image_prompt = data.image_prompt
    if data.video_prompt is not None:
        template.video_prompt = data.video_prompt
    if data.is_active is not None:
        template.is_active = data.is_active
    
    # 处理标签（如果提供）
    if hasattr(data, 'tag_ids') and data.tag_ids is not None:
        from backend.models.tag import Tag
        # 清空现有标签
        template.tag_list.clear()
        # 添加新标签
        if data.tag_ids:
            tag_query = select(Tag).where(Tag.id.in_(data.tag_ids))
            tag_result = await db.execute(tag_query)
            tags = tag_result.scalars().all()
            template.tag_list.extend(tags)
    
    if data.workflow_config is not None:
        print(f"[DEBUG] 更新 workflow_config:")
        print(f"[DEBUG] - 接收到的类型: {type(data.workflow_config)}")
        print(f"[DEBUG] - 接收到的 previewVideoUrl: {data.workflow_config.get('previewVideoUrl') if isinstance(data.workflow_config, dict) else 'N/A'}")
        
        # 从 workflow_config 中提取 previewVideoUrl (现在是文件路径,不是 base64)
        if isinstance(data.workflow_config, dict):
            preview_video_url = data.workflow_config.get('previewVideoUrl')
            
            # 如果有预览视频路径,保存到 preview_video 字段
            if preview_video_url:
                # 保存完整的URL路径(带 '/')
                template.preview_video = preview_video_url
                print(f"[DEBUG] - 更新 preview_video: {template.preview_video}")
                
                # 转换为文件系统路径用于提取缩略图
                relative_path = preview_video_url.lstrip('/')
                video_full_path = settings.BASE_DIR / relative_path
                if video_full_path.exists():
                    try:
                        thumbnail = await extract_video_thumbnail(video_full_path)
                        if thumbnail:
                            # 缩略图也保存为完整URL路径
                            template.thumbnail = '/' + thumbnail
                            print(f"[DEBUG] - 更新 thumbnail: {template.thumbnail}")
                    except Exception as e:
                        print(f"[DEBUG] - 提取缩略图失败: {e}")
            else:
                # 如果 workflow_config 中没有 previewVideoUrl，但 preview_video 字段有值
                # 将其保存回 workflow_config（保持一致性）
                if template.preview_video:
                    print(f"[DEBUG] - workflow_config 缺少 previewVideoUrl，从 preview_video 恢复: {template.preview_video}")
                    data.workflow_config['previewVideoUrl'] = template.preview_video
                else:
                    print(f"[DEBUG] - 注意: preview_video 和 previewVideoUrl 都为空")
        
        # 保存 workflow_config
        template.workflow_config = data.workflow_config
        
        # 标记字段已修改 (重要!)
        from sqlalchemy.orm import attributes
        attributes.flag_modified(template, 'workflow_config')
        print(f"[DEBUG] - workflow_config 已更新并标记为修改")

    await db.commit()
    await db.refresh(template)

    # 返回完整的模板数据(与 GET 接口格式一致)
    return {
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "template_type": template.template_type,
        "category": template.category,
        "is_active": template.is_active,
        "use_count": template.use_count,
        "thumbnail": template.thumbnail,
        "preview_video": template.preview_video,
        "workflow_config": template.workflow_config,
        "image_prompt": template.image_prompt,
        "video_prompt": template.video_prompt,
        "created_at": template.created_at,
        "updated_at": template.updated_at
    }


@router.delete("/templates/{template_id}", summary="删除模板")
async def admin_delete_template(
    template_id: str,
    db: AsyncSession = Depends(get_db)
):
    """删除模板"""
    query = select(Template).where(Template.id == template_id)
    result = await db.execute(query)
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")

    await db.delete(template)
    await db.commit()

    return {"message": "模板删除成功"}


@router.get("/tasks", response_model=TaskListResponse, summary="获取任务列表")
async def admin_get_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """获取所有任务"""
    query = select(Task).order_by(Task.created_at.desc())

    if status:
        query = query.where(Task.status == status)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    tasks = result.scalars().all()

    return {
        "total": total,
        "items": [
            {
                "id": t.id,
                "template_id": t.template_id,
                "status": t.status,
                "progress": t.progress,
                "current_step": t.current_step,
                "error_message": t.error_message,
                "created_at": t.created_at.isoformat() if t.created_at else None
            }
            for t in tasks
        ]
    }


@router.get("/tasks/{task_id}", response_model=TaskResponse, summary="获取任务详情")
async def admin_get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """获取任务详情"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "id": task.id,
        "template_id": task.template_id,
        "input_image": task.input_image,
        "status": task.status,
        "progress": task.progress,
        "current_step": task.current_step,
        "output_video": task.output_video,
        "error_message": task.error_message,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None
    }


@router.delete("/tasks/{task_id}", summary="删除任务")
async def admin_delete_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """删除任务"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    await db.delete(task)
    await db.commit()

    return {"message": "任务删除成功"}


@router.post("/tasks/{task_id}/cancel", summary="取消任务")
async def admin_cancel_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """取消任务"""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    from backend.services.generator import GeneratorService
    generator = GeneratorService()
    await generator.cancel_task(task_id)

    return {"message": "任务已取消"}


@router.get("/stats", summary="获取统计数据")
async def admin_get_stats(
    db: AsyncSession = Depends(get_db)
):
    """获取统计数据"""
    template_query = select(Template)
    template_result = await db.execute(template_query)
    templates = template_result.scalars().all()
    template_count = len(templates)
    active_template_count = sum(1 for t in templates if t.is_active)

    task_query = select(Task)
    task_result = await db.execute(task_query)
    tasks = task_result.scalars().all()
    task_count = len(tasks)
    pending_count = sum(1 for t in tasks if t.status == TaskStatus.PENDING.value)
    processing_count = sum(1 for t in tasks if t.status == TaskStatus.PROCESSING.value)
    completed_count = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED.value)
    failed_count = sum(1 for t in tasks if t.status == TaskStatus.FAILED.value)

    return {
        "templates": {
            "total": template_count,
            "active": active_template_count
        },
        "tasks": {
            "total": task_count,
            "pending": pending_count,
            "processing": processing_count,
            "completed": completed_count,
            "failed": failed_count
        }
    }
