# Sora 2 API Key 配置说明

## 配置方式

灵客 Sora 2 视频生成 API Key 有 **两种配置方式**，你可以根据需要选择：

---

## 方式一：系统级配置（推荐）

### 适用场景
- 所有工作流都使用相同的 API Key
- 不想在每个节点重复输入 API Key
- 更安全，API Key 不会保存在工作流文件中

### 配置步骤

1. **编辑 `.env` 文件**（位于项目根目录）

2. **添加以下配置**：
```bash
# 灵客视频生成 API (Sora2等)
LINGKE_API_BASE_URL=https://api.lingke112.com
LINGKE_API_KEY=sk-your-api-key-here
LINGKE_VIDEO_MODEL=sora-2
```

3. **保存文件并重启后端服务**

4. **使用时无需填写 API Key**
   - 在工作流节点中，API Key 和 Base URL 字段可以留空
   - 系统会自动使用 `.env` 中配置的密钥

### 优点
✅ 一次配置，全局使用  
✅ API Key 不会暴露在工作流文件中  
✅ 更安全，便于管理  

---

## 方式二：节点级配置（灵活）

### 适用场景
- 不同工作流需要使用不同的 API Key
- 临时测试或使用他人的 API Key
- 需要在工作流中动态切换 API 配置

### 配置步骤

1. **在 FlowForge 工作流编辑器中**

2. **添加或编辑 Sora 2 视频节点**

3. **在节点参数中找到以下字段**：
   - **API Key (可选)**：输入你的灵客 API 密钥
   - **Base URL (可选)**：输入 API 基础地址

4. **填写示例**：
   ```
   API Key: sk-xxxxxxxxxxxxxxxxxxxxxxxx
   Base URL: https://api.lingke112.com
   ```

5. **保存工作流并执行**

### 优点
✅ 可以为每个工作流配置不同的 API Key  
✅ 无需修改系统配置文件  
✅ 方便临时测试  

### 缺点
⚠️ API Key 会保存在工作流文件中  
⚠️ 需要在每个节点中重复配置（如果不使用系统配置）  

---

## 配置优先级

如果同时存在两种配置，系统会按以下优先级使用：

```
节点配置 > 系统配置
```

**说明**：
- 如果节点中填写了 API Key，则使用节点的配置
- 如果节点中未填写，则使用系统 `.env` 文件中的配置
- 如果都未配置，则会报错：`API 配置缺失`

---

## 完整配置示例

### 示例 1：仅使用系统配置

**`.env` 文件**：
```bash
LINGKE_API_BASE_URL=https://api.lingke112.com
LINGKE_API_KEY=sk-abc123def456
```

**工作流节点**：
```json
{
  "type": "video-gen",
  "modelId": "sora-2",
  "parameters": {
    "prompt": "一只猫在阳光下打哈欠",
    "aspectRatio": "9:16",
    "resolution": "1080p",
    "duration": 10
    // API Key 留空，使用系统配置
  }
}
```

---

### 示例 2：节点覆盖系统配置

**`.env` 文件**：
```bash
LINGKE_API_BASE_URL=https://api.lingke112.com
LINGKE_API_KEY=sk-default-key  # 默认密钥
```

**工作流节点**：
```json
{
  "type": "video-gen",
  "modelId": "sora-2-pro",
  "parameters": {
    "prompt": "一只猫在阳光下打哈欠",
    "aspectRatio": "16:9",
    "resolution": "1080p",
    "duration": 10,
    "api_key": "sk-special-key",  // 使用特殊密钥
    "base_url": "https://custom.api.com"  // 使用自定义地址
  }
}
```

在这个例子中：
- 系统配置的 `sk-default-key` 会被节点的 `sk-special-key` 覆盖
- 实际使用的是节点配置的 API Key

---

## 获取 API Key

### 1. 注册灵客账号
访问：https://lingke112.com

### 2. 获取 API 密钥
登录后在控制台/个人中心找到 API Key

### 3. 复制密钥
格式通常为：`sk-xxxxxxxxxxxxxxxxxxxxxxxx`

---

## 安全建议

### ✅ 推荐做法
- 使用系统级配置（`.env` 文件）
- 不要将 `.env` 文件提交到 Git
- 定期更换 API Key
- 为不同环境使用不同的密钥

### ⚠️ 注意事项
- 不要在公开的工作流模板中硬编码 API Key
- 如果在节点中配置了 API Key，导出工作流前要注意删除敏感信息
- 不要将 API Key 分享给他人

---

## 常见问题

### Q1: 提示"API 配置缺失"怎么办？
**A**: 检查以下内容：
1. `.env` 文件是否存在并正确配置
2. 是否重启了后端服务
3. 工作流节点中是否填写了 API Key

### Q2: 节点中的 API Key 字段可以留空吗？
**A**: 可以！如果留空，系统会使用 `.env` 中配置的密钥。

### Q3: 如何验证 API Key 是否有效？
**A**: 
1. 运行测试脚本：`python test_lingke_video_api.py`
2. 或在工作流中创建一个简单的 Sora 2 节点并执行

### Q4: 可以为不同的工作流使用不同的 API Key 吗？
**A**: 可以！在每个工作流节点的参数中单独配置 API Key 即可。

### Q5: Base URL 应该填什么？
**A**: 默认为 `https://api.lingke112.com`。除非你使用自定义代理或不同的灵客服务地址，否则可以留空。

---

## 更新记录

- **2026-02-13**: 添加节点级 API Key 配置支持
- **2026-02-13**: 更新前端模型参数，新增 `api_key` 和 `base_url` 字段
- **2026-02-13**: 更新后端支持节点配置覆盖系统配置

---

## 相关文档

- [灵客Sora2视频节点使用指南.md](灵客Sora2视频节点使用指南.md)
- [LINGKE_SORA2_开发完成.md](LINGKE_SORA2_开发完成.md)
- [FlowForge_Sora2模型添加说明.md](FlowForge_Sora2模型添加说明.md)
