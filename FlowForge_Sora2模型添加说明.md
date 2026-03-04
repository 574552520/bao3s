# FlowForge 工作流 - Sora 2 模型添加说明

## 更新内容

在 FlowForge 工作流编辑器中添加了 **灵客 Sora 2** 视频生成模型选项。

### 新增模型

#### 1. 灵客 Sora 2 (OpenAI生视)
- **模型ID**: `sora-2`
- **类型**: 视频生成 (video-gen)
- **功能**: 文生视频、图生视频

#### 2. 灵客 Sora 2 Pro (专业版)
- **模型ID**: `sora-2-pro`
- **类型**: 视频生成 (video-gen)
- **功能**: 文生视频、图生视频（更高质量）

### 模型参数

| 参数 | 类型 | 选项 | 默认值 | 说明 |
|------|------|------|--------|------|
| prompt | string | - | 必填 | 视频生成提示词 |
| imageUrl | image | - | 可选 | 参考图片（图生视频） |
| aspectRatio | select | 16:9, 9:16, 1:1 | 16:9 | 视频宽高比 |
| resolution | select | 720p, 1080p | 1080p | 视频分辨率 |
| duration | slider | 5-10秒 | 10秒 | 视频时长 |
| loop | boolean | - | false | 是否循环播放 |

### 使用方法

1. **打开 FlowForge 工作流编辑器**
   - 访问系统主页，进入工作流编辑模式

2. **添加视频生成节点**
   - 拖拽或点击添加新节点
   - 节点类型选择：`video-gen`（视频生成）

3. **选择 Sora 2 模型**
   - 在模型下拉列表中找到：
     - `灵客 Sora 2 (OpenAI生视)` - 标准版
     - `灵客 Sora 2 Pro (专业版)` - 高质量版

4. **配置节点参数**
   - 填写提示词（必填）
   - 可选择上传参考图片
   - 调整宽高比、分辨率、时长等参数

5. **连接工作流**
   - 可以从前置节点引用变量
   - 例如：使用 LLM 节点生成的提示词

### 示例工作流

#### 文生视频
```json
{
  "id": "node-video-1",
  "type": "video-gen",
  "title": "Sora 2 视频生成",
  "modelId": "sora-2",
  "parameters": {
    "prompt": "一只可爱的橘猫在阳光下悠闲地打哈欠",
    "aspectRatio": "9:16",
    "resolution": "1080p",
    "duration": 10
  }
}
```

#### 图生视频（带参考图）
```json
{
  "id": "node-video-2",
  "type": "video-gen",
  "title": "Sora 2 Pro 图生视频",
  "modelId": "sora-2-pro",
  "parameters": {
    "prompt": "基于这张产品图，展示产品的各个角度和特性",
    "imageUrl": "{{user.product_image}}",
    "aspectRatio": "16:9",
    "resolution": "1080p",
    "duration": 10
  }
}
```

#### 与其他节点组合
```json
{
  "nodes": [
    {
      "id": "node-1",
      "type": "llm",
      "modelId": "gemini-3-pro-preview",
      "parameters": {
        "prompt": "为产品{{user.product_name}}写一段生动的视频描述"
      }
    },
    {
      "id": "node-2",
      "type": "video-gen",
      "modelId": "sora-2-pro",
      "parameters": {
        "prompt": "{{node.node-1.output}}",
        "aspectRatio": "9:16",
        "resolution": "1080p",
        "duration": 10
      }
    }
  ]
}
```

### 更新步骤

1. ✅ 在 `flowforge-工作流/constants.ts` 中添加 Sora 2 模型定义
2. ✅ 运行 `npm run build` 重新构建前端
3. ✅ 复制 dist 文件到 `frontend/public/flowforge/`

### 文件变更

- **修改**: `flowforge-工作流/constants.ts`
  - 在 `AVAILABLE_MODELS` 数组末尾添加两个新模型配置

- **重新构建**: `flowforge-工作流/dist/`
  - 生成新的编译文件

- **部署**: `frontend/public/flowforge/`
  - 更新生产环境使用的编译文件

### 注意事项

1. **模型识别**: 
   - 后端通过 `model_id.startswith('sora-')` 自动识别并调用灵客API
   - 确保后端已配置 `LINGKE_API_BASE_URL` 和 `LINGKE_API_KEY`

2. **参数映射**:
   - FlowForge 使用驼峰命名（如 `aspectRatio`）
   - 后端会自动处理参数映射

3. **时长限制**:
   - Sora 2 目前仅支持 5 秒或 10 秒
   - 前端设置 step=5 确保只能选择这两个值

4. **图片上传**:
   - 参考图片需先上传到系统
   - 工作流执行时会自动处理图片路径

### 测试建议

1. **基础测试**:
   - 创建简单的文生视频节点
   - 验证模型选项是否显示
   - 检查参数配置是否正确

2. **高级测试**:
   - 测试图生视频功能
   - 测试与其他节点的组合
   - 验证变量引用是否正常

3. **完整流程**:
   - 创建完整工作流
   - 配置用户输入
   - 执行并验证结果

### 相关文档

- [灵客Sora2视频节点使用指南.md](灵客Sora2视频节点使用指南.md) - 详细使用说明
- [LINGKE_SORA2_开发完成.md](LINGKE_SORA2_开发完成.md) - 后端开发总结

---

**更新时间**: 2026年2月13日  
**版本**: v1.0.0
