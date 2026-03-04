"""
爆款复刻3s - 独立入口点
"""
import sys
import os
from pathlib import Path

if getattr(sys, 'frozen', False):
    os.chdir(Path(sys.executable).parent)
    backend_path = Path(sys.executable).parent / "backend"
    sys.path.insert(0, str(backend_path))

import uvicorn
from backend.config import settings, ensure_directories
from backend.database import init_db
import asyncio


async def init_templates():
    """扫描并导入模板"""
    templates_dir = settings.TEMPLATES_DIR
    
    if not templates_dir.exists():
        print(f"[WARN] 模板目录不存在: {templates_dir}")
        return
    
    files = list(templates_dir.glob("*"))
    if not files:
        print(f"[INFO] 模板目录为空")
        return
    
    template_ids = set()
    for f in files:
        parts = f.stem.split("_")
        if len(parts) >= 2:
            template_ids.add(parts[0])
    
    if not template_ids:
        return
    
    print(f"[INFO] 找到 {len(template_ids)} 个模板，正在导入...")
    
    from backend.database import async_session_maker
    from backend.models.template import Template, TemplateType
    from sqlalchemy import select
    
    await init_db()
    
    async with async_session_maker() as session:
        for template_id in template_ids:
            result = await session.execute(
                select(Template).where(Template.id == template_id)
            )
            if result.scalar_one_or_none():
                continue
            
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
            
            template_type = TemplateType.FIRST_LAST_FRAME.value if (first_fixed and last_ref) else TemplateType.FIRST_FRAME.value
            
            template = Template(
                id=template_id,
                name=f"模板 {template_id[:8]}",
                description="自动导入",
                thumbnail=thumbnail,
                preview_video=preview_video,
                template_type=template_type,
                first_frame_reference_url=first_ref,
                first_frame_fixed_url=first_fixed,
                last_frame_reference_url=last_ref,
                image_prompt="",
                video_prompt="",
                category="默认",
                is_active=True
            )
            session.add(template)
            print(f"[INFO] 导入模板: {template_id}")
        
        await session.commit()
        print(f"[INFO] 模板导入完成")


async def main():
    from backend.main import app
    
    ensure_directories()
    await init_db()
    
    await init_templates()
    
    reload_mode = not getattr(sys, 'frozen', False)
    
    print("=" * 60)
    print(f"启动模式: {'开发模式' if reload_mode else '发布模式'}")
    print(f"工作目录: {os.getcwd()}")
    print("=" * 60)
    
    config = uvicorn.Config(app, host=settings.HOST, port=settings.PORT, reload=reload_mode)
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())
