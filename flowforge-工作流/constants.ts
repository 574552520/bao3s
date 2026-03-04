import { ModelDefinition } from './types';

export const AVAILABLE_MODELS: ModelDefinition[] = [
  {
    id: 'gemini-3-flash-preview',
    name: 'Gemini 2.5 Flash (语言)',
    type: 'llm',
    capabilities: ['text-to-text', 'image-to-text'],
    params: [
      { key: 'systemInstruction', label: '系统指令 (System Instruction)', type: 'string' },
      { key: 'temperature', label: '随机性 (Temperature)', type: 'slider', min: 0, max: 2, step: 0.1, default: 0.7 },
      { key: 'prompt', label: '提示词模板 (Prompt)', type: 'string', required: true },
    ]
  },
  {
    id: 'flux-pro-1.1',
    name: 'Flux Pro Ultra (高阶生图)',
    type: 'image-gen',
    capabilities: ['text-to-image', 'image-to-image', 'controlnet'],
    params: [
      { key: 'prompt', label: '正向提示词 (Prompt)', type: 'string', required: true },
      { key: 'aspect_ratio', label: '画幅比例 (Aspect Ratio)', type: 'select', options: ['1:1', '16:9', '21:9', '9:16', '3:4', '4:5'], default: '16:9' },
      { key: 'safety_tolerance', label: '安全过滤等级', type: 'select', options: ['strict', 'moderate', 'loose'], default: 'moderate' },
      // Advanced numeric controls
      { key: 'guidance_scale', label: '提示词相关性 (CFG Scale)', type: 'slider', min: 1, max: 20, step: 0.5, default: 3.5, description: '数值越高，画面越贴合提示词' },
      { key: 'steps', label: '生成步数 (Steps)', type: 'slider', min: 10, max: 50, step: 1, default: 25 },
      { key: 'raw_resolution', label: '自定义分辨率 (Raw Res)', type: 'string', default: '1024x1024', description: '覆盖画幅比例，格式如 1920x1080' },
      // Multi-image input
      { key: 'control_images', label: '参考图/ControlNet (Multi-Ref)', type: 'image-array', default: [] }
    ]
  },
  {
    id: 'veo-3.1-generate-preview',
    name: 'Veo Video Gen (生视)',
    type: 'video-gen',
    capabilities: ['text-to-video', 'image-to-video'],
    params: [
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true },
      { key: 'imageInput', label: '首帧参考图 (Image)', type: 'image' }, 
      { key: 'resolution', label: '视频分辨率', type: 'select', options: ['720p', '1080p'], default: '1080p' },
      { key: 'duration', label: '时长 (秒)', type: 'slider', min: 1, max: 10, step: 1, default: 5 },
    ]
  },
  // --- 灵客 API 模型 ---
  {
    id: 'gemini-3-pro-preview',
    name: '灵客 Gemini 3.0 Pro (语言)',
    type: 'llm',
    capabilities: ['text-to-text', 'image-to-text', 'thinking'],
    params: [
      { key: 'api_key', label: 'API Key', type: 'string', required: true, description: '灵客 API 密钥 (Bearer Token)' },
      { key: 'base_url', label: 'Base URL', type: 'string', default: 'https://lingkeapi.com/', description: 'API 基础地址' },
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true },
      { key: 'system_instruction', label: '系统指令 (System)', type: 'string' },
      { key: 'image_urls', label: '参考图片 (Multimodal)', type: 'image-array', description: '上传图片以进行多模态对话或识图' },
      // Thinking & Tools
      { key: 'thinking_budget', label: '思考预算 (Thinking Budget)', type: 'number', default: 0, description: '设置思考 Token 预算 (0 为关闭)' },
      { key: 'google_search', label: '启用 Google 搜索', type: 'boolean', default: false, description: '是否允许模型联网搜索' },
      // Standard GenAI params
      { key: 'temperature', label: '随机性 (Temperature)', type: 'slider', min: 0, max: 2, step: 0.1, default: 0.7 },
      { key: 'top_k', label: 'Top K', type: 'number', default: 40 },
      { key: 'top_p', label: 'Top P', type: 'slider', min: 0, max: 1, step: 0.05, default: 0.95 },
      { key: 'max_tokens', label: '最大 Token 数', type: 'number', default: 8192 }
    ]
  },
  {
    id: 'gemini-3-pro-image-preview',
    name: '灵客 Gemini 3.0 Pro Image (生图/编辑)',
    type: 'image-gen',
    capabilities: ['text-to-image', 'image-editing'],
    params: [
      { key: 'api_key', label: 'API Key', type: 'string', required: true, description: '灵客 API 密钥' },
      { key: 'base_url', label: 'Base URL', type: 'string', default: 'https://lingkeapi.com/', description: 'API 基础地址' },
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true },
      
      // Spec: Image Size is an Enum "1K", "2K", "4K"
      { key: 'image_size', label: '清晰度 (Size)', type: 'select', options: ['1K', '2K', '4K'], default: '1K', description: '生成图像的分辨率等级' },
      { key: 'aspect_ratio', label: '纵横比 (Aspect Ratio)', type: 'select', options: ['1:1', '16:9', '4:3', '3:4', '9:16'], default: '1:1' },
      // NOTE: Gemini API 每次只能生成 1 张图,不支持批量生成
      
      // Advanced
      { key: 'safety_filter_level', label: '安全过滤等级', type: 'select', options: ['block_low_and_above', 'block_medium_and_above', 'block_only_high', 'block_none'], default: 'block_medium_and_above' },
      { key: 'person_generation', label: '人物生成策略', type: 'select', options: ['allow_adult', 'allow_all', 'dont_allow'], default: 'allow_adult' },
      
      // Editing Mode Parameters - Updated to image-array for multi-ref support
      { key: 'reference_images', label: '参考图 (Reference Images)', type: 'image-array', default: [], description: '支持上传多张参考图' },
      { key: 'mask_image', label: '蒙版图片 (Mask)', type: 'image', description: '用于局部重绘的蒙版' },
      { key: 'negative_prompt', label: '负向提示词 (Negative)', type: 'string' }
    ]
  },
  {
    id: 'veo_3_1-fast',
    name: '灵客 Veo 3.1 Fast (生视)',
    type: 'video-gen',
    capabilities: ['text-to-video', 'image-to-video'],
    params: [
      { key: 'api_key', label: 'API Key', type: 'string', required: true, description: '灵客 API 密钥' },
      { key: 'base_url', label: 'Base URL', type: 'string', default: 'https://lingkeapi.com/', description: 'API 基础地址' },
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true },
      
      // Start and End Frames
      { key: 'image_url', label: '首帧参考图 (Start Frame)', type: 'image', description: '视频开始的画面 (Input Reference)' },
      { key: 'last_frame_image', label: '尾帧参考图 (End Frame)', type: 'image', description: '视频结束的画面 (用于首尾帧生成)' },
      
      // Spec: Resolution is 720p/1080p
      { key: 'resolution', label: '视频分辨率', type: 'select', options: ['720p', '1080p'], default: '1080p' },
      { key: 'aspect_ratio', label: '纵横比 (Size)', type: 'select', options: ['16:9', '9:16', '1:1'], default: '16:9' },
      { key: 'duration', label: '时长 (秒)', type: 'slider', min: 1, max: 10, step: 1, default: 5 }
    ]
  },
  {
    id: 'sora-2',
    name: '灵客 Sora 2 (OpenAI生视)',
    type: 'video-gen',
    capabilities: ['text-to-video', 'image-to-video'],
    params: [
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true, description: '描述想要生成的视频内容' },
      { key: 'imageUrl', label: '参考图片 (Image)', type: 'image', description: '图生视频的参考图片（可选）' },
      { key: 'seconds', label: '时长 (秒)', type: 'select', options: ['4', '8', '12'], default: '12', description: '视频时长（4秒、8秒或12秒）' },
      { key: 'size', label: '分辨率 (Size)', type: 'select', options: ['720x1280', '1280x720', '1024x1792', '1792x1024'], default: '720x1280', description: '输出分辨率' },
      { key: 'watermark', label: '水印 (Watermark)', type: 'boolean', default: false, description: '是否添加水印（-ALL模型可用）' },
      { key: 'private', label: '私有 (Private)', type: 'boolean', default: false, description: '是否私有（-ALL模型可用）' },
      { key: 'style', label: '风格 (Style)', type: 'select', options: ['thanksgiving', 'comic', 'news', 'selfie', 'nostalgic', 'anime'], description: '视频风格（-ALL模型可用，可选）' },
      { key: 'model', label: '模型名称 (可选)', type: 'string', default: 'sora-2', description: '视频生成模型。默认: sora-2' },
      { key: 'api_key', label: 'API Key (可选)', type: 'string', description: '灵客 API 密钥。留空则使用系统配置的密钥' },
      { key: 'base_url', label: 'Base URL (可选)', type: 'string', description: 'API 基础地址。留空则使用系统默认地址' },
      { key: 'api_path', label: 'API 路径 (可选)', type: 'string', default: '/v1/videos', description: 'API 请求路径。默认: /v1/videos' }
    ]
  },
  {
    id: 'sora-2-pro',
    name: '灵客 Sora 2 Pro (专业版)',
    type: 'video-gen',
    capabilities: ['text-to-video', 'image-to-video'],
    params: [
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true, description: '描述想要生成的视频内容' },
      { key: 'imageUrl', label: '参考图片 (Image)', type: 'image', description: '图生视频的参考图片（可选）' },
      { key: 'seconds', label: '时长 (秒)', type: 'select', options: ['4', '8', '12'], default: '12', description: '视频时长（4秒、8秒或12秒）' },
      { key: 'size', label: '分辨率 (Size)', type: 'select', options: ['720x1280', '1280x720', '1024x1792', '1792x1024'], default: '720x1280', description: '输出分辨率（Pro版质量更高）' },
      { key: 'watermark', label: '水印 (Watermark)', type: 'boolean', default: false, description: '是否添加水印（-ALL模型可用）' },
      { key: 'private', label: '私有 (Private)', type: 'boolean', default: false, description: '是否私有（-ALL模型可用）' },
      { key: 'style', label: '风格 (Style)', type: 'select', options: ['thanksgiving', 'comic', 'news', 'selfie', 'nostalgic', 'anime'], description: '视频风格（-ALL模型可用，可选）' },
      { key: 'model', label: '模型名称 (可选)', type: 'string', default: 'sora-2-pro', description: '视频生成模型。默认: sora-2-pro' },
      { key: 'api_key', label: 'API Key (可选)', type: 'string', description: '灵客 API 密钥。留空则使用系统配置的密钥' },
      { key: 'base_url', label: 'Base URL (可选)', type: 'string', description: 'API 基础地址。留空则使用系统默认地址' },
      { key: 'api_path', label: 'API 路径 (可选)', type: 'string', default: '/v1/videos', description: 'API 请求路径。默认: /v1/videos' }
    ]
  },
  {
    id: 'grok-video',
    name: 'Grok 视频生成',
    type: 'video-gen',
    capabilities: ['text-to-video', 'image-to-video'],
    params: [
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true, description: '描述想要生成的视频内容。可添加 --mode=custom' },
      { key: 'imageUrl', label: '参考图片 (Image)', type: 'image', description: '图生视频的参考图片（可选，支持多张）' },
      { key: 'aspectRatio', label: '宽高比 (Aspect Ratio)', type: 'select', options: ['2:3', '3:2', '1:1'], default: '3:2', description: '视频的宽高比' },
      { key: 'size', label: '分辨率 (Size)', type: 'select', options: ['720P', '1080P'], default: '720P', description: '视频清晰度（目前仅支持720P）' },
      { key: 'model', label: '模型名称 (可选)', type: 'string', default: 'grok-video-3', description: '视频生成模型。默认: grok-video-3' },
      { key: 'api_key', label: 'API Key (可选)', type: 'string', description: '灵客 API 密钥。留空则使用系统配置的密钥' },
      { key: 'base_url', label: 'Base URL (可选)', type: 'string', description: 'API 基础地址。留空则使用系统默认地址' },
      { key: 'api_path', label: 'API 路径 (可选)', type: 'string', default: '/v2/videos/generations', description: 'API 请求路径。默认: /v2/videos/generations' }
    ]
  },
  {
    id: 't8veo',
    name: 'T8veo (视频生成)',
    type: 'video-gen',
    capabilities: ['text-to-video', 'image-to-video'],
    params: [
      { key: 'prompt', label: '提示词 (Prompt)', type: 'string', required: true, description: '描述想要生成的视频内容' },
      { key: 'images', label: '参考图片 (Images)', type: 'image-array', description: '上传参考图片（支持多张）' },
      { key: 'aspect_ratio', label: '宽高比 (Aspect Ratio)', type: 'select', options: ['16:9', '9:16', '1:1'], default: '16:9' },
      { key: 'enhance_prompt', label: '提示词增强 (Enhance)', type: 'boolean', default: true, description: '是否自动优化提示词' },
      { key: 'model', label: '模型名称 (可选)', type: 'string', default: 't8veo', description: '模型 ID' },
    ]
  }
];

export const MOCK_INITIAL_WORKFLOW = {
  id: 'wf-1',
  name: '电商多图合成海报',
  description: '使用 Flux Pro 模型，结合用户上传的产品图和背景参考图，生成高质感海报。',
  inputs: [
    { id: 'inp-1', label: '产品主图', type: 'image', variableName: 'product_main' },
    { id: 'inp-2', label: '风格参考图', type: 'image', variableName: 'style_ref' },
    { id: 'inp-3', label: '海报文案', type: 'text', variableName: 'poster_text', defaultValue: '夏季清凉特惠' }
  ],
  nodes: [
    {
      id: 'node-1',
      type: 'llm',
      title: '提示词优化',
      modelId: 'gemini-3-flash-preview',
      parameters: {
        systemInstruction: '你是一个Stable Diffusion提示词专家。',
        prompt: '根据文案 "{{user.poster_text}}" 写一段详细的Flux生图提示词，包含光影描述。',
        temperature: 0.5
      }
    },
    {
      id: 'node-2',
      type: 'image-gen',
      title: 'Flux 海报生成',
      modelId: 'flux-pro-1.1',
      parameters: {
        prompt: '{{node.node-1.output}}',
        aspect_ratio: '9:16',
        guidance_scale: 4.5,
        // Example of multi-image array data structure
        control_images: ['{{user.product_main}}', '{{user.style_ref}}'] 
      }
    }
  ]
};