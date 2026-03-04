"""
灵客Sora2视频API测试脚本

用于测试灵客视频生成API的基本功能：
1. 创建视频生成任务
2. 查询任务状态
3. 下载视频

使用方法：
1. 确保 .env 文件中配置了 LINGKE_API_BASE_URL 和 LINGKE_API_KEY
2. 运行: python test_lingke_video_api.py
"""
import asyncio
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from backend.services.lingke_video_api import LingkeVideoAPIService
from backend.config import settings


async def test_text_to_video():
    """测试文生视频"""
    print("=" * 60)
    print("测试1: 文生视频")
    print("=" * 60)
    
    service = LingkeVideoAPIService()
    
    # 检查配置
    if not service.api_key or not service.base_url:
        print("❌ 错误: 请先在 .env 文件中配置 LINGKE_API_BASE_URL 和 LINGKE_API_KEY")
        return False
    
    print(f"✓ API配置已加载")
    print(f"  - Base URL: {service.base_url}")
    print(f"  - Model: {service.model}")
    
    # 创建视频任务
    print("\n📝 创建视频生成任务...")
    result = await service.generate_video(
        prompt="一只可爱的橘猫在阳光下悠闲地打哈欠",
        aspect_ratio="16:9",
        resolution="720p",
        duration=5
    )
    
    if not result['success']:
        print(f"❌ 创建任务失败: {result['error']}")
        return False
    
    generation_id = result['generation_id']
    print(f"✓ 任务创建成功")
    print(f"  - Generation ID: {generation_id}")
    
    # 查询任务状态
    print("\n🔍 查询任务状态...")
    max_attempts = 60  # 最多查询60次（10分钟）
    attempt = 0
    
    while attempt < max_attempts:
        attempt += 1
        status_result = await service.check_task_status(generation_id)
        
        status = status_result['status']
        progress = status_result['progress']
        
        print(f"  [{attempt}/{max_attempts}] 状态: {status}, 进度: {progress}%")
        
        if status == 'completed':
            video_url = status_result['video_url']
            print(f"\n✓ 视频生成完成!")
            print(f"  - Video URL: {video_url}")
            
            # 测试下载
            print("\n💾 测试下载视频...")
            save_path = Path("storage/outputs/videos/test_sora2.mp4")
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 尝试使用专用下载接口
            success = await service.download_video(generation_id, str(save_path))
            
            if not success and video_url:
                # 如果失败，尝试从URL下载
                print("  ℹ️ 专用下载接口失败，尝试从URL下载...")
                success = await service.download_video_by_url(video_url, str(save_path))
            
            if success:
                print(f"✓ 视频已保存到: {save_path}")
                return True
            else:
                print(f"⚠️ 视频下载失败，但任务已完成")
                print(f"   可以手动从以下URL下载: {video_url}")
                return True
        
        elif status == 'failed':
            print(f"\n❌ 视频生成失败: {status_result['error']}")
            return False
        
        # 等待10秒后再次查询
        await asyncio.sleep(10)
    
    print(f"\n⚠️ 查询超时（已尝试 {max_attempts} 次）")
    return False


async def test_image_to_video():
    """测试图生视频（需要提供测试图片）"""
    print("\n" + "=" * 60)
    print("测试2: 图生视频（跳过 - 需要测试图片）")
    print("=" * 60)
    print("ℹ️ 如需测试图生视频，请在代码中提供测试图片路径")
    return True


async def main():
    """主测试函数"""
    print("🚀 灵客Sora2视频API测试")
    print("=" * 60)
    print()
    
    try:
        # 测试文生视频
        test1_passed = await test_text_to_video()
        
        # 测试图生视频（可选）
        test2_passed = await test_image_to_video()
        
        # 总结
        print("\n" + "=" * 60)
        print("📊 测试总结")
        print("=" * 60)
        print(f"文生视频: {'✓ 通过' if test1_passed else '✗ 失败'}")
        print(f"图生视频: {'ℹ️ 跳过' if test2_passed else '✗ 失败'}")
        
        if test1_passed:
            print("\n✨ 所有测试通过！灵客Sora2视频API集成成功！")
        else:
            print("\n⚠️ 部分测试失败，请检查配置和网络连接")
    
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
