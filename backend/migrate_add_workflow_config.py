"""
数据库迁移脚本：添加 workflow_config 字段到 templates 表

运行方式:
python -m backend.migrate_add_workflow_config
"""
import sys
from pathlib import Path
import asyncio

# 确保可以导入 backend 包
if getattr(sys, 'frozen', False):
    backend_path = Path(sys.executable).parent / "backend"
    sys.path.insert(0, str(backend_path))
else:
    sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from backend.database import engine


async def migrate():
    """执行迁移"""
    print("开始迁移：添加 workflow_config 字段...")
    
    async with engine.begin() as conn:
        # 检查字段是否已存在
        check_sql = """
        SELECT COUNT(*) 
        FROM pragma_table_info('templates') 
        WHERE name='workflow_config'
        """
        result = await conn.execute(text(check_sql))
        count = result.scalar()
        
        if count > 0:
            print("✓ workflow_config 字段已存在，无需迁移")
            return
        
        # 添加字段
        alter_sql = """
        ALTER TABLE templates 
        ADD COLUMN workflow_config JSON
        """
        await conn.execute(text(alter_sql))
        print("✓ 成功添加 workflow_config 字段")
        
        # 验证
        result = await conn.execute(text(check_sql))
        count = result.scalar()
        if count > 0:
            print("✓ 迁移验证成功")
        else:
            print("✗ 迁移验证失败")
            return
    
    print("迁移完成！")


if __name__ == "__main__":
    asyncio.run(migrate())
