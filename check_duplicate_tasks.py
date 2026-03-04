"""
诊断任务重复问题
检查数据库中是否有重复的任务记录
"""
import asyncio
from sqlalchemy import select
from backend.database import async_session_maker
from backend.models.task import Task

async def check_duplicate_tasks():
    """检查是否有重复的任务"""
    async with async_session_maker() as session:
        # 获取最近的 20 条任务
        query = select(Task).order_by(Task.created_at.desc()).limit(20)
        result = await session.execute(query)
        tasks = result.scalars().all()
        
        print(f"\n========== 最近 20 条任务记录 ==========")
        print(f"总数: {len(tasks)}")
        print()
        
        for i, task in enumerate(tasks, 1):
            print(f"[{i}] 任务 ID: {task.id}")
            print(f"    模板 ID: {task.template_id}")
            print(f"    状态: {task.status}")
            print(f"    创建时间: {task.created_at}")
            print(f"    完成时间: {task.completed_at}")
            print(f"    用户输入: {task.user_inputs}")
            print(f"    图片输出: {task.generated_image}")
            print(f"    视频输出: {task.output_video}")
            print()
        
        # 检查是否有相同时间创建的任务
        print("\n========== 检查同一时间段创建的任务 ==========")
        for i in range(len(tasks) - 1):
            task1 = tasks[i]
            task2 = tasks[i + 1]
            
            # 计算时间差（秒）
            if task1.created_at and task2.created_at:
                time_diff = abs((task1.created_at - task2.created_at).total_seconds())
                
                if time_diff < 5:  # 5秒内创建的任务
                    print(f"⚠️  发现疑似重复：")
                    print(f"    任务1: {task1.id[:8]}... (模板: {task1.template_id[:8]}...)")
                    print(f"    任务2: {task2.id[:8]}... (模板: {task2.template_id[:8]}...)")
                    print(f"    时间差: {time_diff:.2f} 秒")
                    print(f"    任务1 输出: 图片={bool(task1.generated_image)}, 视频={bool(task1.output_video)}")
                    print(f"    任务2 输出: 图片={bool(task2.generated_image)}, 视频={bool(task2.output_video)}")
                    print()

if __name__ == "__main__":
    asyncio.run(check_duplicate_tasks())
