"""
添加 templates 表缺失的列
"""
import sqlite3
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

DB_PATH = project_root / "data" / "app.db"

def migrate():
    """执行迁移"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        print("=== 检查当前表结构 ===")
        cursor.execute('PRAGMA table_info(templates)')
        existing_columns = {row[1] for row in cursor.fetchall()}
        print(f"现有列: {existing_columns}")
        
        # 需要添加的列定义
        columns_to_add = [
            ('image_aspect_ratio', 'VARCHAR(20)', "'9:16'"),
            ('image_size', 'VARCHAR(10)', "'2K'"),
            ('image_response_format', 'VARCHAR(20)', "'url'"),
        ]
        
        print("\n=== 开始添加缺失列 ===")
        for col_name, col_type, default_value in columns_to_add:
            if col_name not in existing_columns:
                try:
                    sql = f"ALTER TABLE templates ADD COLUMN {col_name} {col_type} DEFAULT {default_value}"
                    print(f"执行: {sql}")
                    cursor.execute(sql)
                    print(f"✓ 成功添加列: {col_name}")
                except sqlite3.OperationalError as e:
                    print(f"✗ 添加列 {col_name} 失败: {e}")
            else:
                print(f"○ 列 {col_name} 已存在，跳过")
        
        conn.commit()
        print("\n=== 迁移完成 ===")
        
        # 验证结果
        print("\n=== 验证新表结构 ===")
        cursor.execute('PRAGMA table_info(templates)')
        all_columns = cursor.fetchall()
        print(f"现在共有 {len(all_columns)} 列:")
        for col in all_columns:
            print(f"  - {col[1]} ({col[2]})")
        
    except Exception as e:
        print(f"迁移失败: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
