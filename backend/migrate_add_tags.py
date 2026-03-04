"""
添加标签表和模板标签关联
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from sqlalchemy import text
from backend.database import engine

async def upgrade():
    """创建标签表和关联表"""
    async with engine.begin() as conn:
        # 创建标签表 (SQLite 兼容)
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS tags (
                id VARCHAR(36) PRIMARY KEY,
                name VARCHAR(50) NOT NULL UNIQUE,
                color VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        # 创建模板-标签关联表
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS template_tags (
                template_id VARCHAR(36) NOT NULL,
                tag_id VARCHAR(36) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (template_id, tag_id),
                FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
            )
        """))
        
        print("✅ 标签表创建成功")

async def downgrade():
    """删除标签表和关联表"""
    async with engine.begin() as conn:
        await conn.execute(text("DROP TABLE IF EXISTS template_tags"))
        await conn.execute(text("DROP TABLE IF EXISTS tags"))

if __name__ == "__main__":
    asyncio.run(upgrade())
