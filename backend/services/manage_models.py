"""
模型管理 CLI 工具
用于注册、查看、删除模型配置
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.services.model_registry import get_registry, ModelConfig


def list_models():
    """列出所有注册的模型"""
    registry = get_registry()
    
    video_models = registry.list_models('video-gen')
    image_models = registry.list_models('image-gen')
    llm_models = registry.list_models('llm')
    
    print("\n=== 已注册的模型 ===\n")
    
    if video_models:
        print("📹 视频生成模型:")
        for model_id in video_models:
            config = registry.get_config(model_id)
            print(f"  - {model_id}")
            print(f"    API: {config.api_base_url}{config.api_path}")
            print(f"    格式: {config.request_format}")
    
    if image_models:
        print("\n🖼️  图片生成模型:")
        for model_id in image_models:
            config = registry.get_config(model_id)
            print(f"  - {model_id}")
            print(f"    API: {config.api_base_url}{config.api_path}")
    
    if llm_models:
        print("\n💬 大语言模型:")
        for model_id in llm_models:
            print(f"  - {model_id}")
    
    if not (video_models or image_models or llm_models):
        print("没有注册的模型")


def add_model():
    """交互式添加模型"""
    print("\n=== 添加新模型 ===\n")
    
    model_id = input("模型ID (如 sora-3): ").strip()
    if not model_id:
        print("❌ 模型ID不能为空")
        return
    
    model_type = input("模型类型 (video-gen/image-gen/llm): ").strip()
    if model_type not in ['video-gen', 'image-gen', 'llm']:
        print("❌ 无效的模型类型")
        return
    
    api_base_url = input("API 基础URL (如 https://api.example.com): ").strip()
    api_path = input("API 路径 (如 /v1/videos): ").strip()
    api_key = input("API Key (可选，回车跳过): ").strip()
    
    request_format = input("请求格式 (json/multipart, 默认json): ").strip() or 'json'
    
    response_id_field = input("响应中的ID字段名 (默认id): ").strip() or 'id'
    
    print("\n参数映射 (前端参数名:API参数名，输入空行结束):")
    param_mapping = {}
    while True:
        mapping = input("  > ").strip()
        if not mapping:
            break
        if ':' in mapping:
            frontend_key, api_key_name = mapping.split(':', 1)
            param_mapping[frontend_key.strip()] = api_key_name.strip()
    
    status_path = input("状态查询路径 (如 /v1/videos/{id}, 可选): ").strip() or None
    download_path = input("下载路径 (如 /v1/videos/{id}/download, 可选): ").strip() or None
    
    # 创建配置
    config = ModelConfig(
        model_id=model_id,
        model_type=model_type,
        api_base_url=api_base_url,
        api_path=api_path,
        api_key=api_key,
        request_format=request_format,
        param_mapping=param_mapping,
        response_id_field=response_id_field,
        status_path=status_path,
        download_path=download_path
    )
    
    # 注册
    registry = get_registry()
    registry.register(config)
    
    print(f"\n✅ 模型 {model_id} 注册成功！")
    print("\n💡 提示：这只是临时注册，重启后会丢失。")
    print("   如需永久保存，请将配置添加到 backend/services/model_registry.py 的 _load_default_models() 方法中。")


def remove_model():
    """删除模型"""
    print("\n=== 删除模型 ===\n")
    
    registry = get_registry()
    
    # 显示所有模型
    all_models = registry.list_models()
    if not all_models:
        print("没有可删除的模型")
        return
    
    print("当前模型:")
    for i, model_id in enumerate(all_models, 1):
        print(f"  {i}. {model_id}")
    
    choice = input("\n输入要删除的模型编号: ").strip()
    
    try:
        index = int(choice) - 1
        if 0 <= index < len(all_models):
            model_id = all_models[index]
            registry.unregister(model_id)
            print(f"\n✅ 模型 {model_id} 已删除")
        else:
            print("❌ 无效的编号")
    except ValueError:
        print("❌ 请输入数字")


def show_model_detail():
    """显示模型详情"""
    print("\n=== 查看模型详情 ===\n")
    
    model_id = input("输入模型ID: ").strip()
    
    registry = get_registry()
    config = registry.get_config(model_id)
    
    if not config:
        print(f"❌ 模型 {model_id} 不存在")
        return
    
    print(f"\n📋 模型配置: {model_id}")
    print(f"  类型: {config.model_type}")
    print(f"  API URL: {config.api_base_url}{config.api_path}")
    print(f"  API Key: {'已配置' if config.api_key else '未配置'}")
    print(f"  请求格式: {config.request_format}")
    print(f"  响应ID字段: {config.response_id_field}")
    print(f"  状态查询: {config.status_path or '不支持'}")
    print(f"  下载路径: {config.download_path or '不支持'}")
    print(f"  超时: {config.timeout}秒")
    print(f"  最大重试: {config.max_retries}次")
    
    if config.param_mapping:
        print(f"\n  参数映射:")
        for frontend_key, api_key in config.param_mapping.items():
            print(f"    {frontend_key} -> {api_key}")


def main():
    """主菜单"""
    while True:
        print("\n" + "="*50)
        print("           模型管理工具")
        print("="*50)
        print("\n1. 列出所有模型")
        print("2. 查看模型详情")
        print("3. 添加新模型")
        print("4. 删除模型")
        print("5. 退出")
        
        choice = input("\n请选择操作 (1-5): ").strip()
        
        if choice == '1':
            list_models()
        elif choice == '2':
            show_model_detail()
        elif choice == '3':
            add_model()
        elif choice == '4':
            remove_model()
        elif choice == '5':
            print("\n再见！")
            break
        else:
            print("❌ 无效的选择，请输入 1-5")


if __name__ == '__main__':
    main()
