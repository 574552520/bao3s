"""
自动扫描 storage/templates/ 目录，导入模板到数据库
"""
import asyncio
import os
import glob
from pathlib import Path
import uuid

from backend.config import settings
from backend.database import engine, init_db, async_session_maker
from backend.models.template import Template, TemplateType


async def scan_and_import_templates():
    """扫描模板目录，导入到数据库"""
    templates_dir = settings.TEMPLATES_DIR
    
    if not templates_dir.exists():
        print(f"[WARN] 模板目录不存在: {templates_dir}")
        return
    
    # 扫描所有文件
    files = list(templates_dir.glob("*"))
    
    if not files:
        print(f"[INFO] 模板目录为空: {templates_dir}")
        return
    
    # 提取模板ID（从文件名）
    template_ids = set()
    for f in files:
        # 文件名格式: {uuid}_type.jpg 或 {uuid}_type.mp4
        parts = f.stem.split("_")
        if len(parts) >= 2:
            template_ids.add(parts[0])
    
    print(f"[INFO] 找到 {len(template_ids)} 个模板")
    
    # 初始化数据库
    await init_db()
    
    async with async_session_maker() as session:
        for template_id in template_ids:
            # 检查是否已存在
            from sqlalchemy import select
            result = await session.execute(
                select(Template).where(Template.id == template_id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                print(f"[INFO] 模板已存在: {template_id}")
                continue
            
            # 收集该模板的文件
            preview_video = None
            thumbnail = None
            first_ref = None
            first_fixed = None
            last_ref = None
            
            for f in templates_dir.glob(f"{template_id}_*"):
                if "_preview.mp4" in f.name:
                    preview_video = f"/storage/templates/{f.name}"
                elif "_thumb.jpg" in f.name:
                    thumbnail = f"/storage/templates/{f.name}"
                elif "_first_ref.jpg" in f.name:
                    first_ref = f"/storage/templates/{f.name}"
                elif "_first_fixed.jpg" in f.name:
                    first_fixed = f"/storage/templates/{f.name}"
                elif "_last_ref.jpg" in f.name:
                    last_ref = f"/storage/templates/{f.name}"
            
            # 确定模板类型
            if first_fixed and last_ref:
                template_type = TemplateType.FIRST_LAST_FRAME.value
            elif first_ref:
                template_type = TemplateType.FIRST_FRAME.value
            else:
                template_type = TemplateType.FIRST_FRAME.value
            
            # 创建模板记录
            template = Template(
                id=template_id,
                name=f"模板 {template_id[:8]}",
                description="从文件自动导入",
                thumbnail=thumbnail,
                preview_video=preview_video,
                template_type=template_type,
                first_frame_reference_url=first_ref,
                first_frame_fixed_url=first_fixed,
                last_frame_reference_url=last_ref,
                image_prompt="",
                video_prompt="",
                category="默认",
                is_active=True,
                sort_order=0,
                use_count=0
            )
            
            session.add(template)
            print(f"[INFO] 添加模板: {template_id}")
        
        await session.commit()
        print(f"[INFO] 完成！导入了 {len(template_ids)} 个模板")


if __name__ == "__main__":
    asyncio.run(scan_and_import_templates())
