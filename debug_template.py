"""调试脚本：检查模板数据"""
import asyncio
from sqlalchemy import select
from backend.database import get_db_session
from backend.models.template import Template

async def check_templates():
    async with get_db_session() as db:
        result = await db.execute(select(Template))
        templates = result.scalars().all()
        
        print(f"\n找到 {len(templates)} 个模板\n")
        
        for template in templates:
            print(f"{'='*60}")
            print(f"模板 ID: {template.id}")
            print(f"模板名称: {template.name}")
            print(f"preview_video: {template.preview_video}")
            print(f"thumbnail: {template.thumbnail}")
            print(f"\nworkflow_config:")
            if template.workflow_config:
                import json
                print(json.dumps(template.workflow_config, indent=2, ensure_ascii=False))
                print(f"\nworkflow_config.previewVideoUrl: {template.workflow_config.get('previewVideoUrl')}")
            else:
                print("  (空)")
            print(f"{'='*60}\n")

if __name__ == "__main__":
    asyncio.run(check_templates())
