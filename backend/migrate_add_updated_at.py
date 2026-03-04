"""
添加 updated_at 列到 templates 表
"""
import sqlite3
from datetime import datetime

def migrate():
    conn = sqlite3.connect('../data/app.db')
    cursor = conn.cursor()
    
    try:
        # 检查 updated_at 列是否存在
        cursor.execute('PRAGMA table_info(templates)')
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'updated_at' not in columns:
            print("添加 updated_at 列...")
            # 添加 updated_at 列，默认值为 created_at 的值
            cursor.execute('''
                ALTER TABLE templates 
                ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ''')
            
            # 更新现有记录的 updated_at 为 created_at
            cursor.execute('''
                UPDATE templates 
                SET updated_at = created_at 
                WHERE updated_at IS NULL
            ''')
            
            conn.commit()
            print("✅ updated_at 列添加成功！")
        else:
            print("✓ updated_at 列已存在")
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
