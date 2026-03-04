"""
数据库迁移脚本 - 添加首帧/尾帧配置字段
"""
import sqlite3
from pathlib import Path

# 数据库路径
DB_PATH = Path(__file__).parent.parent / "data" / "app.db"

# 需要添加的新字段
NEW_COLUMNS = [
    ("first_frame_reference_url", "VARCHAR(500)"),
    ("first_frame_system_prompt", "TEXT"),
    ("first_frame_fixed_url", "VARCHAR(500)"),
    ("last_frame_reference_url", "VARCHAR(500)"),
    ("last_frame_system_prompt", "TEXT"),
    ("last_frame_fixed_url", "VARCHAR(500)"),
    ("last_frame_image_prompt", "TEXT"),
]

def get_existing_columns(cursor, table_name):
    """获取表的现有字段列表"""
    cursor.execute(f"PRAGMA table_info({table_name})")
    return [row[1] for row in cursor.fetchall()]

def migrate():
    """执行迁移"""
    print(f"数据库路径: {DB_PATH}")
    
    if not DB_PATH.exists():
        print("错误: 数据库文件不存在")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # 获取现有字段
        existing_columns = get_existing_columns(cursor, "templates")
        print(f"现有字段: {existing_columns}")
        
        # 添加新字段
        for column_name, column_type in NEW_COLUMNS:
            if column_name not in existing_columns:
                sql = f"ALTER TABLE templates ADD COLUMN {column_name} {column_type}"
                print(f"执行: {sql}")
                cursor.execute(sql)
                print(f"  -> 添加成功: {column_name}")
            else:
                print(f"  -> 字段已存在: {column_name}")
        
        conn.commit()
        print("\n迁移完成!")
        
        # 验证
        print("\n验证新字段:")
        new_columns = get_existing_columns(cursor, "templates")
        print(f"当前字段: {new_columns}")
        
        # 检查模板数量
        cursor.execute("SELECT COUNT(*) FROM templates")
        count = cursor.fetchone()[0]
        print(f"\n模板数量: {count}")
        
        return True
        
    except Exception as e:
        print(f"迁移失败: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
