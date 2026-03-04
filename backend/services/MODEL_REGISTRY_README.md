# 模型注册系统 - 架构说明

## 📋 设计理念

### 问题
之前每添加一个新模型，需要：
1. 创建新的 API 服务类文件 (如 `lingke_video_api.py`)
2. 在 `workflow_executor.py` 中硬编码模型判断逻辑
3. 修改多个文件，代码耦合严重

### 解决方案
**统一模型注册系统** - 通过配置化的方式管理所有模型

## 🏗️ 新架构

```
backend/services/
├── model_registry.py          # 🆕 核心：模型注册中心
├── manage_models.py           # 🆕 CLI工具：管理模型
├── workflow_executor.py       # ✅ 简化：统一调用注册中心
├── lingke_video_api.py        # ⚠️ 可删除：已被统一服务替代
├── video_api.py               # 保留：向后兼容
└── image_api.py               # 保留：向后兼容
```

## 🔧 核心组件

### 1. ModelConfig (数据类)
定义模型的所有配置信息：
```python
@dataclass
class ModelConfig:
    model_id: str                    # 模型ID
    model_type: str                  # 类型 (video-gen/image-gen/llm)
    api_base_url: str                # API基础地址
    api_path: str                    # API路径
    api_key: str                     # API密钥
    request_format: str              # 请求格式 (json/multipart)
    param_mapping: Dict[str, str]    # 参数映射
    response_id_field: str           # 响应ID字段名
    status_path: Optional[str]       # 状态查询路径
    download_path: Optional[str]     # 下载路径
```

### 2. UniversalAPIService (通用服务类)
根据配置动态处理 API 调用：
- `generate()` - 创建生成任务
- `check_status()` - 查询任务状态
- `download()` - 下载结果文件

### 3. ModelRegistry (注册中心)
管理所有模型配置：
- `register()` - 注册新模型
- `unregister()` - 删除模型
- `get_service()` - 获取模型服务实例
- `list_models()` - 列出所有模型

## 🚀 使用方式

### 添加新模型（方式1：代码配置）

编辑 `backend/services/model_registry.py`，在 `_load_default_models()` 中添加：

```python
# 示例：添加 Runway Gen-3 视频模型
self.register(ModelConfig(
    model_id='runway-gen3',
    model_type='video-gen',
    api_base_url='https://api.runway.com',
    api_path='/v1/generations',
    api_key=settings.RUNWAY_API_KEY or '',
    request_format='json',
    param_mapping={
        'prompt': 'prompt',
        'duration': 'duration',
        'aspectRatio': 'aspect_ratio'
    },
    response_id_field='id',
    status_path='/v1/generations/{id}',
    download_path='/v1/generations/{id}/download'
))
```

### 添加新模型（方式2：CLI 工具）

```bash
python backend/services/manage_models.py
```

交互式添加模型配置（临时，重启后失效）

### 在节点中使用

前端 `constants.ts` 中添加模型定义：

```typescript
{
  id: 'runway-gen3',
  name: 'Runway Gen-3 视频',
  type: 'video-gen',
  params: [
    { key: 'prompt', label: '提示词', type: 'string', required: true },
    { key: 'duration', label: '时长', type: 'number', default: 5 },
    { key: 'aspectRatio', label: '宽高比', type: 'select', options: ['16:9', '9:16'] },
    { key: 'model', label: '模型名称', type: 'string', default: 'runway-gen3' },
    { key: 'api_key', label: 'API Key', type: 'string' },
    { key: 'base_url', label: 'Base URL', type: 'string' },
    { key: 'api_path', label: 'API Path', type: 'string', default: '/v1/generations' }
  ]
}
```

**就这么简单！** 无需修改后端执行逻辑。

## 📊 对比

### 之前（添加 Sora-2 模型）
1. ✍️ 创建 `lingke_video_api.py` (559行)
2. ✍️ 修改 `workflow_executor.py` 添加判断逻辑
3. ✍️ 修改 `config.py` 添加配置
4. ✍️ 修改 `.env.example`
5. ✍️ 创建测试脚本
6. ✍️ 编写文档

**总计：6个文件，~700行代码**

### 现在（添加新模型）
1. ✍️ 在 `model_registry.py` 添加 15 行配置
2. ✍️ 在 `constants.ts` 添加节点定义

**总计：2个文件，~30行代码**

## 🔄 参数映射机制

### 前端参数 → API参数

通过 `param_mapping` 自动转换：

```python
param_mapping={
    'imageUrl': 'input_reference',  # 前端: imageUrl → API: input_reference
    'seconds': 'seconds',            # 直接映射
    'size': 'size'
}
```

### 特殊处理

- **文件上传**: 前端参数如果是图片路径，自动转为文件上传
- **布尔值**: 自动转为字符串 ("true"/"false")
- **数字**: 保留原类型或转为字符串（根据API要求）

## 🎯 统一状态映射

不同API的状态字段自动标准化：

| API状态 | 标准化状态 |
|---------|-----------|
| queued, pending | pending |
| generating, processing | processing |
| completed, succeeded | completed |
| failed, error | failed |

## 🔧 节点级配置覆盖

支持在每个节点中覆盖默认配置：

```typescript
{
  prompt: "生成视频",
  model: "sora-2-custom",           // 覆盖模型名
  api_key: "sk-custom-key",         // 覆盖API密钥
  base_url: "https://custom.api",   // 覆盖基础URL
  api_path: "/v2/videos"            // 覆盖API路径
}
```

## 📦 向后兼容

- ✅ 旧的 `video_api.py` 和 `image_api.py` 继续工作
- ✅ 未注册的模型自动回退到旧逻辑
- ✅ 现有工作流无需修改

## 🗑️ 可以删除的文件

完全迁移后，可以删除：
- `backend/services/lingke_video_api.py` (559行)
- `test_lingke_video_api.py`

**节省 ~600 行代码！**

## 🛠️ CLI 工具使用

```bash
# 启动管理工具
python backend/services/manage_models.py

# 菜单选项：
# 1. 列出所有模型
# 2. 查看模型详情
# 3. 添加新模型 (交互式)
# 4. 删除模型
# 5. 退出
```

## 📝 添加模型的完整流程

### 步骤1：获取API文档
```yaml
# 示例：从 OpenAPI 规范中提取信息
POST /v1/videos
Content-Type: multipart/form-data
Authorization: Bearer {api_key}

参数:
  - model: string
  - prompt: string
  - seconds: string
  - size: string
```

### 步骤2：添加到注册中心
```python
# backend/services/model_registry.py
self.register(ModelConfig(
    model_id='your-model',
    model_type='video-gen',
    api_base_url='https://api.provider.com',
    api_path='/v1/videos',
    api_key=settings.YOUR_API_KEY or '',
    request_format='multipart',  # 或 'json'
    param_mapping={
        'prompt': 'prompt',
        'imageUrl': 'input_reference',
        'seconds': 'seconds',
        'size': 'size'
    },
    response_id_field='id',
    status_path='/v1/videos/{id}',
    download_path='/v1/videos/{id}/download'
))
```

### 步骤3：添加前端节点
```typescript
// flowforge-工作流/constants.ts
{
  id: 'your-model',
  name: '你的模型名称',
  type: 'video-gen',
  params: [
    { key: 'prompt', label: '提示词', type: 'string', required: true },
    { key: 'seconds', label: '时长', type: 'select', options: ['4', '8', '12'] },
    // ... 其他参数
  ]
}
```

### 步骤4：构建并测试
```bash
cd flowforge-工作流
npm run build
Copy-Item -Path "dist\*" -Destination "..\frontend\public\flowforge\" -Recurse -Force
```

**完成！** 🎉

## 💡 最佳实践

1. **命名规范**: 模型ID使用小写加连字符 (如 `sora-2`, `runway-gen3`)
2. **参数映射**: 优先使用前端的参数名，减少转换
3. **错误处理**: 在API文档中确认错误响应格式
4. **测试**: 使用 CLI 工具先临时注册测试，确认无误后再写入代码
5. **文档**: 在注释中记录API文档链接

## 🐛 故障排查

### 模型未注册
```python
# 检查是否注册
from backend.services.model_registry import get_registry
registry = get_registry()
print(registry.list_models())
```

### 参数映射错误
```python
# 查看模型配置
config = registry.get_config('sora-2')
print(config.param_mapping)
```

### API调用失败
- 检查 `api_base_url` 和 `api_path` 是否正确
- 检查 `api_key` 是否配置
- 检查 `request_format` 是否匹配API要求
- 查看后端日志了解详细错误

## 🔮 未来扩展

- [ ] 支持从配置文件加载模型 (YAML/JSON)
- [ ] 支持热重载模型配置
- [ ] 支持模型版本管理
- [ ] 支持API限流和负载均衡
- [ ] 支持模型性能监控

---

**这就是新的模块化架构！** 🚀

添加新模型现在就像填表格一样简单，无需理解复杂的代码逻辑。
