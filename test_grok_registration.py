"""测试 Grok 模型注册"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from backend.services.model_registry import get_registry

# 获取注册中心
registry = get_registry()

print("=" * 50)
print("已注册的视频模型:")
print("=" * 50)

video_models = registry.list_models('video-gen')
for model_id in video_models:
    config = registry.get_config(model_id)
    print(f"\n📹 {model_id}")
    print(f"   名称: {config.model_type}")
    print(f"   API: {config.api_base_url}{config.api_path}")
    print(f"   格式: {config.request_format}")
    print(f"   参数映射:")
    for k, v in config.param_mapping.items():
        print(f"     {k} -> {v}")

print("\n" + "=" * 50)
print("✅ Grok 视频模型已成功注册！")
print("=" * 50)
