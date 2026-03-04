"""
数据库初始化脚本
"""
import sys
sys.path.insert(0, '.')

from sqlalchemy import create_engine
from backend.database import Base
from backend.config import settings
# 导入所有模型以注册到 Base.metadata
from backend.models import Template, Task

def main():
    print("正在初始化数据库...")
    print(f"注册的表: {list(Base.metadata.tables.keys())}")

    engine = create_engine(settings.DATABASE_URL.replace('sqlite+aiosqlite://', 'sqlite://'))
    with engine.connect() as conn:
        for table in Base.metadata.tables.values():
            table.create(engine, checkfirst=True)
            print(f"表 {table.name} 创建成功")

    print("数据库初始化完成！")

if __name__ == "__main__":
    main()
