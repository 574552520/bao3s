# 灵客 Sora2 视频生成节点使用指南

## 概述

本系统现已支持灵客API的Sora2视频生成模型，包括：
- `sora-2` - OpenAI Sora 2.0 标准版
- `sora-2-pro` - OpenAI Sora 2.0 专业版（更高质量）

## 配置步骤

### 1. 获取灵客API密钥

访问 [灵客AI](https://lingke112.com) 注册账号并获取API密钥。

### 2. 配置环境变量

在项目根目录的 `.env` 文件中添加以下配置：

```bash
# 灵客视频生成 API (Sora2等)
LINGKE_API_BASE_URL=https://api.lingke112.com
LINGKE_API_KEY=sk-your-api-key-here
LINGKE_VIDEO_MODEL=sora-2
```

**注意事项：**
- `LINGKE_API_BASE_URL` 只填基础URL，不要带具体的接口路径
- `LINGKE_API_KEY` 需要以 `sk-` 开头的完整密钥
- `LINGKE_VIDEO_MODEL` 可选值：`sora-2`（标准版）或 `sora-2-pro`（专业版）

## 使用方法

### 在工作流中使用

在FlowForge工作流编辑器中：

1. **添加视频生成节点**
   - 节点类型：`video-gen`
   - 模型选择：`sora-2` 或 `sora-2-pro`

2. **配置节点参数**
   
   必填参数：
   - `prompt` (string): 视频生成提示词，描述你想要的视频内容
   
   可选参数：
   - `imageUrl` (string): 参考图片路径（图生视频）
   - `aspectRatio` (string): 宽高比，可选值：
     - `16:9` - 横屏视频（默认）
     - `9:16` - 竖屏视频
     - `1:1` - 方形视频
   - `resolution` (string): 分辨率，可选值：
     - `720p` - 标清
     - `1080p` - 高清（默认）
   - `duration` (int): 视频时长（秒），可选值：
     - `5` - 5秒
     - `10` - 10秒（默认）
   - `loop` (boolean): 是否循环播放，默认 `false`

### 示例配置

#### 文生视频
```json
{
  "id": "node-1",
  "type": "video-gen",
  "modelId": "sora-2",
  "parameters": {
    "prompt": "一只可爱的猫咪在阳光下玩耍",
    "aspectRatio": "9:16",
    "resolution": "1080p",
    "duration": 10
  }
}
```

#### 图生视频
```json
{
  "id": "node-2",
  "type": "video-gen",
  "modelId": "sora-2-pro",
  "parameters": {
    "prompt": "基于这张图片，生成一个动态的场景",
    "imageUrl": "/path/to/reference/image.jpg",
    "aspectRatio": "16:9",
    "resolution": "1080p",
    "duration": 10
  }
}
```

## API接口说明

### 核心功能

系统实现了完整的Sora2视频生成流程：

1. **创建视频任务** (`POST /v1/videos/generations`)
   - 提交视频生成请求
   - 支持文生视频和图生视频
   - 返回任务ID（generation_id）

2. **查询任务状态** (`GET /v1/videos/generations/{generation_id}`)
   - 实时查询视频生成进度
   - 状态包括：queued（排队）、generating（生成中）、completed（完成）、failed（失败）
   - 完成后返回视频URL

3. **下载视频** (`GET /v1/videos/generations/{generation_id}/download`)
   - 专用下载接口
   - 自动保存到本地 `storage/outputs/videos/` 目录
   - 支持断点重试

### 执行流程

当工作流执行到Sora2视频节点时：

1. 系统识别模型ID以 `sora-` 开头，自动切换到灵客API
2. 如果有参考图片，先将其转换为base64格式
3. 调用API创建视频生成任务
4. 每10秒轮询一次任务状态
5. 任务完成后自动下载视频到本地
6. 返回本地路径和在线URL

**超时设置：** 最长等待10分钟（600秒），超时后抛出异常

## 技术细节

### 模型识别

系统通过模型ID前缀自动识别使用哪个API：
- `sora-*` → 使用灵客API (LingkeVideoAPIService)
- 其他 → 使用默认视频API (VideoAPIService)

### 图片处理

参考图片会被自动处理：
- 使用PIL库转换为JPEG格式
- 限制最长边为2048像素
- 转换为base64编码传输

### 错误处理

- 自动重试：网络错误和5xx服务器错误会自动重试3次
- 4xx客户端错误不重试，直接返回错误信息
- 超时保护：单次请求超时5分钟，任务等待超时10分钟

## 注意事项

1. **API密钥安全**
   - 不要将包含真实API密钥的 `.env` 文件提交到版本控制
   - 使用时确保网络连接稳定

2. **视频生成时间**
   - Sora2视频生成通常需要3-8分钟
   - 请耐心等待，系统会自动轮询直到完成

3. **存储空间**
   - 生成的视频会自动保存到 `storage/outputs/videos/` 目录
   - 请定期清理不需要的视频文件

4. **成本控制**
   - Sora2视频生成会消耗API额度
   - 建议在测试时使用较短的时长（5秒）
   - 正式使用时根据需要选择合适的分辨率和时长

## 故障排查

### 常见问题

1. **"API 配置缺失"错误**
   - 检查 `.env` 文件是否包含 `LINGKE_API_BASE_URL` 和 `LINGKE_API_KEY`
   - 确保配置项没有拼写错误

2. **"视频生成超时"错误**
   - 检查网络连接是否稳定
   - 查看灵客API服务状态
   - 尝试减少视频时长或降低分辨率

3. **下载失败**
   - 系统会先尝试专用下载接口
   - 失败后会自动尝试从URL直接下载
   - 检查本地存储空间是否充足

### 日志查看

系统会输出详细的执行日志：
- `[LingkeVideoAPI]` 前缀表示灵客API相关日志
- `[WorkflowExecutor]` 前缀表示工作流执行日志
- 查看控制台输出可以了解详细的执行过程

## 参考资源

- [灵客API官方文档](https://lingke112.apifox.cn)
- [OpenAI Sora 视频格式说明](https://lingke112.apifox.cn/api-403923812)
- [灵客API在线调试](https://lingke112.apifox.cn/doc-8014646.md)

## 更新日志

### v1.0.0 (2026-02-13)
- ✨ 新增灵客Sora2视频生成支持
- ✨ 实现OpenAI官方视频格式接口
- ✨ 支持文生视频和图生视频
- ✨ 自动下载和本地存储
- ✨ 完善的错误处理和重试机制
