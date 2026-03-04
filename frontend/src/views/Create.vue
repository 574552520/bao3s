<template>
  <MainLayout>
    <div class="fixed inset-0 flex items-center justify-center bg-gradient-to-br from-gray-950 via-gray-900 to-black pt-16">
      <div class="bg-gray-900 border border-gray-700 w-full max-w-6xl h-[90vh] rounded-2xl shadow-2xl flex overflow-hidden">
        
        <!-- 左侧：用户应用界面（完全复刻 FlowForge PreviewModal） -->
        <div class="w-full md:w-1/3 border-r border-gray-800 bg-gray-950 flex flex-col min-h-[300px]">
          <div class="p-4 border-b border-gray-800 flex justify-between items-center bg-gray-900/50">
            <h3 class="font-semibold text-white flex items-center gap-2">
              <Sparkles class="w-4 h-4 text-purple-400" /> 创作应用
            </h3>
            <router-link to="/" class="text-gray-400 hover:text-white transition-colors">
              <X class="w-5 h-5" />
            </router-link>
          </div>
          
          <div class="flex-1 p-6 space-y-6 overflow-y-auto custom-scrollbar">
            <!-- 模板信息 -->
            <div class="space-y-1">
              <h1 class="text-xl font-bold text-white tracking-tight">{{ selectedTemplate?.name || '加载中...' }}</h1>
              <p class="text-sm text-gray-400">{{ selectedTemplate?.description || '正在加载模板信息...' }}</p>
            </div>

            <!-- 模板效果演示视频 -->
            <div v-if="workflowPreviewVideo" class="rounded-xl overflow-hidden border border-gray-800 bg-black/50 shadow-lg relative group">
              <div class="absolute top-2 left-2 bg-black/60 backdrop-blur text-white text-[10px] px-2 py-0.5 rounded z-10 flex items-center gap-1">
                <Video class="w-3 h-3 text-orange-400" />
                <span>模板效果演示</span>
              </div>
              <video 
                :src="workflowPreviewVideo" 
                controls 
                loop
                class="w-full aspect-video object-contain"
              />
            </div>

            <!-- 动态表单 - 完全参照模板的用户输入定义 -->
            <div v-if="workflowInputs.length > 0" class="space-y-5">
              <div v-for="input in workflowInputs" :key="input.id" class="space-y-2">
                <label class="block text-xs font-semibold text-gray-400 uppercase tracking-wide">
                  {{ input.label }}
                  <span class="text-gray-600 ml-1 font-mono font-normal text-[10px]">(user.{{ input.variableName }})</span>
                </label>
                
                <!-- 文本输入 -->
                <input 
                  v-if="input.type === 'text'"
                  v-model="userInputs[input.variableName]"
                  :placeholder="input.defaultValue || input.description || `请输入${input.label}`"
                  class="w-full bg-gray-800/50 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500 transition-all"
                />
                
                <!-- 数字输入 -->
                <input 
                  v-else-if="input.type === 'number'"
                  v-model.number="userInputs[input.variableName]"
                  type="number"
                  :placeholder="input.defaultValue?.toString() || '0'"
                  class="w-full bg-gray-800/50 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500 transition-all"
                />
                
                <!-- 图片上传 -->
                <div v-else-if="input.type === 'image'" class="space-y-2">
                  <div 
                    class="relative border-2 border-dashed rounded-xl p-4 text-center transition-all cursor-pointer group"
                    :class="userInputs[input.variableName] ? 'border-purple-500 bg-purple-900/10' : 'border-gray-700 hover:border-gray-600 bg-gray-800/30'"
                    @click="() => triggerImageUpload(input.variableName)"
                  >
                    <input 
                      :ref="el => imageInputRefs[input.variableName] = el"
                      type="file" 
                      class="hidden" 
                      accept="image/*"
                      @change="(e) => handleImageChange(e, input.variableName)" 
                    />
                    
                    <div v-if="userInputs[input.variableName]" class="relative">
                      <img :src="getImagePreview(input.variableName)" class="max-h-32 mx-auto rounded-lg" />
                      <button 
                        @click.stop="clearImage(input.variableName)"
                        class="absolute top-2 right-2 p-1.5 bg-red-500/80 hover:bg-red-500 rounded-full text-white transition-all"
                      >
                        <X class="w-3 h-3" />
                      </button>
                    </div>

                    <div v-else class="py-4 flex flex-col items-center">
                      <UploadCloud class="w-6 h-6 text-gray-600 mb-2" />
                      <p class="text-xs text-gray-500">点击上传{{ input.label }}</p>
                    </div>
                  </div>
                </div>
                
                <!-- 下拉选择 -->
                <select 
                  v-else-if="input.type === 'select' && input.options"
                  v-model="userInputs[input.variableName]"
                  class="w-full bg-gray-800/50 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500 transition-all"
                >
                  <option value="">请选择</option>
                  <option v-for="option in input.options" :key="option" :value="option">{{ option }}</option>
                </select>
                
                <!-- 布尔值 -->
                <label v-else-if="input.type === 'boolean'" class="flex items-center cursor-pointer group">
                  <input 
                    v-model="userInputs[input.variableName]"
                    type="checkbox"
                    class="w-4 h-4 rounded border-gray-700 bg-gray-800/50 text-purple-500 focus:ring-purple-500 focus:ring-offset-0 cursor-pointer"
                  />
                  <span class="ml-2 text-sm text-gray-400 group-hover:text-white transition-colors">启用</span>
                </label>
                
                <p v-if="input.description" class="text-xs text-gray-600 mt-1">{{ input.description }}</p>
              </div>
            </div>
            
            <!-- 生成按钮 / 完成后的操作按钮 -->
            <div v-if="executionStatus === 'completed'" class="space-y-3">
              <button 
                @click="resetForNew"
                class="w-full py-3 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold rounded-lg shadow-lg transition-all flex items-center justify-center gap-2"
              >
                <Sparkles class="w-5 h-5" />
                继续生成
              </button>
              
              <!-- 查看我的作品 -->
              <button 
                v-if="savedTaskId"
                @click="router.push('/history')"
                class="w-full py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 text-sm rounded-lg transition-all flex items-center justify-center gap-2"
              >
                <CheckCircle class="w-4 h-4" />
                已保存到我的作品，点击查看
              </button>
            </div>
            
            <!-- 生成按钮 (未开始或进行中) -->
            <button 
              v-else
              @click="startGeneration"
              :disabled="!canGenerate || isSubmitting"
              class="w-full py-3 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-500 hover:to-blue-500 text-white font-bold rounded-lg shadow-lg disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            >
              <Loader2 v-if="isSubmitting" class="w-5 h-5 animate-spin" />
              <Sparkles v-else class="w-5 h-5" />
              {{ isSubmitting ? '生成中...' : '开始生成' }}
            </button>

            <!-- 错误提示 -->
            <div v-if="error" class="p-3 bg-red-500/10 border border-red-500/20 text-red-300 rounded-lg text-sm flex items-start gap-2">
              <AlertCircle class="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{{ error }}</span>
            </div>
          </div>
        </div>

        <!-- 右侧：执行结果 (完全复刻 FlowForge PreviewModal Console) -->
        <div class="w-full md:w-2/3 flex flex-col bg-[#0d1117] min-h-0">
          <!-- Console Header -->
          <div class="h-14 min-h-[56px] px-4 border-b border-gray-800 flex justify-between items-center bg-gray-900 shadow-sm">
            <div class="flex items-center gap-3">
              <div class="flex items-center gap-2 text-gray-300">
                <Terminal class="w-4 h-4 text-green-400" />
                <h3 class="font-mono text-sm font-semibold">Console Output</h3>
              </div>
              <span v-if="isSubmitting" class="flex items-center gap-1.5 text-[10px] text-green-400 bg-green-900/20 px-2 py-0.5 rounded border border-green-900/50 animate-pulse">
                <Wifi class="w-3 h-3" /> API Connected
              </span>
            </div>
          </div>

          <div class="flex-1 flex flex-col min-h-0 relative">
            
            <!-- Visual Results Gallery (Top of console) -->
            <div v-if="executionResults.length > 0" class="border-b border-gray-800 bg-gray-900/50 p-4">
              <div class="flex items-center gap-2 mb-3">
                <h4 class="text-xs font-semibold text-gray-400 uppercase tracking-wider">执行结果</h4>
                <span class="text-[10px] bg-gray-800 text-gray-500 px-1.5 rounded-full">{{ executionResults.length }}</span>
              </div>
              <div class="flex gap-4 overflow-x-auto pb-2 custom-scrollbar">
                <div 
                  v-for="(res, i) in executionResults" 
                  :key="i"
                  class="flex-none w-64 h-80 bg-gray-950 border border-gray-800 rounded-lg p-3 flex flex-col gap-2 shadow-sm animate-in zoom-in-95 duration-300"
                >
                  <div class="flex items-center gap-2 pb-2 border-b border-gray-900">
                    <Image v-if="res.type === 'image-gen'" class="w-3.5 h-3.5 text-pink-500" />
                    <Film v-if="res.type === 'video-gen'" class="w-3.5 h-3.5 text-orange-500" />
                    <FileText v-if="res.type === 'llm'" class="w-3.5 h-3.5 text-blue-500" />
                    <span class="text-xs font-medium text-gray-300 truncate flex-1">{{ res.nodeTitle }}</span>
                  </div>
                  
                  <div class="flex-1 min-h-[120px] bg-gray-900 rounded border border-gray-800/50 flex items-center justify-center overflow-hidden relative group">
                    <!-- 文本输出 (LLM) -->
                    <div v-if="res.type === 'llm'" class="p-2 w-full h-full overflow-y-auto custom-scrollbar">
                      <p class="text-[11px] text-gray-400 font-mono whitespace-pre-wrap leading-relaxed">{{ res.output }}</p>
                    </div>
                    
                    <!-- 视频输出 -->
                    <div v-else-if="(String(res.output).startsWith('http') || String(res.output).startsWith('data:')) && res.type === 'video-gen'" class="w-full h-full flex items-center justify-center bg-black relative group">
                      <video 
                        :src="res.output" 
                        class="max-w-full max-h-full" 
                        controls 
                        playsinline
                      />
                      <a 
                        :href="res.output" 
                        target="_blank" 
                        rel="noreferrer" 
                        class="absolute top-2 right-2 p-1.5 bg-gray-800/80 text-white rounded hover:bg-gray-700 transition-opacity opacity-0 group-hover:opacity-100"
                        title="下载/打开视频"
                      >
                        <Film class="w-4 h-4" />
                      </a>
                    </div>
                    
                    <!-- 图片输出 -->
                    <a 
                      v-else-if="String(res.output).startsWith('http') || String(res.output).startsWith('data:')"
                      :href="res.output" 
                      target="_blank" 
                      rel="noreferrer" 
                      class="block w-full h-full relative"
                    >
                      <img :src="res.output" alt="Output" class="w-full h-full object-cover transition-transform group-hover:scale-105" />
                      <div class="absolute bottom-1 right-1 bg-black/60 text-white text-[9px] px-1.5 rounded opacity-0 group-hover:opacity-100 transition-opacity">
                        打开
                      </div>
                    </a>
                    
                    <!-- 其他类型 -->
                    <div v-else class="text-center p-2">
                      <AlertCircle class="w-6 h-6 text-yellow-500 mx-auto mb-1" />
                      <p class="text-[10px] text-gray-500 break-all">{{ String(res.output).slice(0, 50) }}...</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <!-- Text Logs -->
            <div class="flex-1 overflow-y-auto p-4 font-mono text-xs space-y-1.5 custom-scrollbar bg-[#0d1117]">
              <!-- 等待执行 -->
              <div v-if="executionStatus === 'idle' && !isSubmitting" class="h-full flex flex-col items-center justify-center text-gray-700">
                <Terminal class="w-12 h-12 mb-4 opacity-20" />
                <p>等待执行...</p>
                <p class="text-[10px] mt-2 max-w-xs text-center opacity-60">请配置好左侧的用户输入参数，确保节点中包含有效的 API Key 和 Base URL。</p>
              </div>
              
              <!-- 执行日志 -->
              <div 
                v-for="(log, i) in logs" 
                :key="i"
                :class="[
                  'py-1 break-all hover:bg-white/5 transition-colors rounded-r',
                  log.type === 'error' ? 'text-red-400 border-l-2 border-red-500 pl-2 bg-red-900/10' : 
                  log.type === 'success' ? 'text-green-400 border-l-2 border-green-500 pl-2' : 
                  log.type === 'warning' ? 'text-yellow-400' : 'text-gray-400'
                ]"
              >
                <span class="opacity-40 mr-3 text-[10px] select-none">{{ log.time }}</span>
                <span>{{ log.msg }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    
    <!-- 图片预览模态框 -->
    <div 
      v-if="previewImageUrl" 
      @click="closeImagePreview"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-sm p-4"
    >
      <div class="relative max-w-7xl max-h-screen">
        <button 
          @click.stop="closeImagePreview"
          class="absolute -top-12 right-0 text-white hover:text-gray-300 transition-colors"
        >
          <X class="w-8 h-8" />
        </button>
        <img 
          :src="previewImageUrl" 
          alt="预览" 
          class="max-w-full max-h-[90vh] object-contain rounded-lg shadow-2xl"
          @click.stop
        />
        <div class="absolute bottom-4 left-1/2 transform -translate-x-1/2 flex gap-2">
          <a 
            :href="previewImageUrl" 
            :download="`image_${Date.now()}.jpg`"
            class="px-4 py-2 bg-white/10 hover:bg-white/20 backdrop-blur text-white rounded-lg transition-colors flex items-center gap-2"
            @click.stop
          >
            <Download class="w-4 h-4" />
            下载图片
          </a>
        </div>
      </div>
    </div>
  </MainLayout>
</template>

<style scoped>
.custom-scrollbar::-webkit-scrollbar {
  width: 6px;
}

.custom-scrollbar::-webkit-scrollbar-track {
  background: rgba(0, 0, 0, 0.2);
}

.custom-scrollbar::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
}

.custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.2);
}
</style>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import MainLayout from '../components/Layout/MainLayout.vue';
import { UploadCloud, X, Sparkles, Loader2, CheckCircle, AlertCircle, Download, Terminal, Video, Wifi, Image, Film, FileText } from 'lucide-vue-next';
import { getTemplate, saveGeneratedTask, getTask, type Template, type Task } from '../api';
import { useWorkflowExecutor } from '../composables/useWorkflowExecutor';

const route = useRoute();
const router = useRouter();

// 处理资源 URL
const getAssetUrl = (path: string | undefined) => {
  if (!path) return '';
  if (path.startsWith('http') || path.startsWith('/')) {
    return path;
  }
  return '/' + path;
};

// 标准化输出 URL（确保路径格式正确）
const normalizeOutputUrl = (url: string): string => {
  if (!url) return '';
  
  // 如果是 data URI，直接返回
  if (url.startsWith('data:')) {
    return url;
  }
  
  // 如果是完整的 HTTP URL，直接返回
  if (url.startsWith('http://') || url.startsWith('https://')) {
    return url;
  }
  
  // 如果是相对路径（如 storage/outputs/xxx.png），添加 / 前缀
  if (!url.startsWith('/')) {
    return '/' + url;
  }
  
  return url;
};

const templateId = computed(() => route.query.templateId as string);

const selectedTemplate = ref<Template | null>(null);
const error = ref<string | null>(null);
const isSubmitting = ref(false);

// 工作流相关
const userInputs = ref<Record<string, any>>({});
const imageInputRefs = ref<Record<string, HTMLInputElement | null>>({});
const imagePreviewUrls = ref<Record<string, string>>({});

// 图片预览
const previewImageUrl = ref<string | null>(null);

const openImagePreview = (url: string) => {
  previewImageUrl.value = url;
};

const closeImagePreview = () => {
  previewImageUrl.value = null;
};

// 使用工作流执行器
const { isRunning, logs, results, executeWorkflow } = useWorkflowExecutor();

// 计算属性：从 workflow_config 中提取预览视频
const workflowPreviewVideo = computed(() => {
  const wf = selectedTemplate.value?.workflow_config;
  if (!wf || typeof wf !== 'object') return null;
  return getAssetUrl((wf as any).previewVideoUrl) || null;
});

// 计算属性：从 workflow_config 中提取用户输入定义
const workflowInputs = computed(() => {
  const wf = selectedTemplate.value?.workflow_config;
  if (!wf || typeof wf !== 'object') return [];
  const inputs = (wf as any).inputs || [];
  // 只返回 isExposed = true 的输入
  return inputs.filter((inp: any) => inp.isExposed !== false);
});

// 执行状态
const executionStatus = ref<'idle' | 'running' | 'completed' | 'failed'>('idle');
const finalVideoUrl = ref<string | null>(null);
const savedTaskId = ref<string | null>(null);
const originalUserInputs = ref<Record<string, any>>({}); // 保存原始输入用于"复刻同款"
const executionResults = ref<Array<any>>([]); // 保存所有执行步骤的结果

const isProcessing = computed(() => {
  return executionStatus.value === 'running';
});

const canGenerate = computed(() => {
  if (!selectedTemplate.value) {
    console.log('[Create] canGenerate: false - 没有选择模板');
    return false;
  }
  
  console.log('[Create] 检查生成条件:');
  console.log('[Create] - 模板:', selectedTemplate.value.name);
  console.log('[Create] - 工作流输入数:', workflowInputs.value.length);
  
  // 检查是否所有必填的输入都已填写
  for (const input of workflowInputs.value) {
    const value = userInputs.value[input.variableName];
    console.log(`[Create] - ${input.label} (${input.variableName}):`, value instanceof File ? `File: ${value.name}` : value);
    
    if (input.type === 'image' && !value) {
      console.log(`[Create] canGenerate: false - 缺少图片: ${input.label}`);
      return false; // 图片类型必须上传
    }
  }
  
  console.log('[Create] canGenerate: true - 所有条件满足');
  return true;
});

// 图片上传处理
const triggerImageUpload = (variableName: string) => {
  const inputEl = imageInputRefs.value[variableName];
  if (inputEl) inputEl.click();
};

const handleImageChange = (e: Event, variableName: string) => {
  const input = e.target as HTMLInputElement;
  if (input.files && input.files[0]) {
    const file = input.files[0];
    
    if (!file.type.startsWith('image/')) {
      error.value = '请上传图片文件';
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      error.value = '图片大小不能超过 10MB';
      return;
    }
    
    // 存储文件对象
    userInputs.value[variableName] = file;
    
    // 生成预览URL
    const previewUrl = URL.createObjectURL(file);
    imagePreviewUrls.value[variableName] = previewUrl;
    
    error.value = null;
  }
};

const getImagePreview = (variableName: string) => {
  return imagePreviewUrls.value[variableName] || '';
};

const clearImage = (variableName: string) => {
  // 清理预览URL
  const previewUrl = imagePreviewUrls.value[variableName];
  if (previewUrl && !previewUrl.startsWith('/')) {
    URL.revokeObjectURL(previewUrl);
  }
  
  // 清除数据
  delete userInputs.value[variableName];
  delete imagePreviewUrls.value[variableName];
  
  // 重置input
  const inputEl = imageInputRefs.value[variableName];
  if (inputEl) inputEl.value = '';
};

const loadTemplate = async () => {
  if (!templateId.value) {
    router.push('/');
    return;
  }
  try {
    const res = await getTemplate(templateId.value);
    selectedTemplate.value = res;
    
    console.log('[Create] ✓ 模板加载完成:', res.name);
    console.log('[Create] 工作流输入数:', workflowInputs.value.length);
    
    // 初始化默认值
    for (const input of workflowInputs.value) {
      if (input.defaultValue !== undefined && input.defaultValue !== null) {
        userInputs.value[input.variableName] = input.defaultValue;
      }
    }
    
    // 模板加载完成后，再加载复刻数据
    await loadRecreateData();
  } catch (e) {
    console.error('Failed to load template', e);
    router.push('/');
  }
};

const startGeneration = async () => {
  if (!selectedTemplate.value) return;
  
  isSubmitting.value = true;
  error.value = null;
  executionStatus.value = 'running';
  finalVideoUrl.value = null;
  savedTaskId.value = null;

  try {
    console.log('[Create] ========== 开始执行工作流 ==========');
    console.log('[Create] 模板:', selectedTemplate.value.name);
    console.log('[Create] 用户输入:', userInputs.value);
    
    // 保存原始输入（用于"复刻同款"）
    originalUserInputs.value = { ...userInputs.value };
    
    // 1. 先创建任务记录（状态：生成中）
    console.log('[Create] 步骤 1：创建任务记录...');
    
    let taskResult;
    try {
      const { createFrontendTask } = await import('@/api');
      
      // 准备用户输入（只保留简单数据类型）
      const userInputsToSave: Record<string, any> = {};
      for (const [key, value] of Object.entries(userInputs.value)) {
        if (value instanceof File) {
          userInputsToSave[key] = `[图片文件: ${value.name}]`;
        } else if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
          // 只保存简单类型
          userInputsToSave[key] = value;
        } else {
          // 其他类型转为字符串
          userInputsToSave[key] = String(value);
        }
      }
      
      console.log('[Create] 将要保存的用户输入:', userInputsToSave);
      
      taskResult = await createFrontendTask({
        template_id: selectedTemplate.value.id,
        user_inputs: Object.keys(userInputsToSave).length > 0 ? userInputsToSave : undefined
      });
      
      savedTaskId.value = taskResult.data?.id || taskResult.id;
      console.log('[Create] ✓ 任务已创建，ID:', savedTaskId.value);
      console.log('[Create] 用户现在可以离开页面，任务将在"我的作品"中显示为"生成中"');
    } catch (createError: any) {
      console.error('[Create] ❌ 创建任务失败:', createError);
      console.error('[Create] 响应数据:', createError.response?.data);
      console.error('[Create] 响应状态:', createError.response?.status);
      throw new Error('创建任务失败：' + (createError.response?.data?.detail || createError.message));
    }
    
    // 2. 准备用户输入数据，将 File 对象转换为 base64
    console.log('[Create] 步骤 2：准备工作流输入数据...');
    const preparedInputs: Record<string, any> = {};
    
    for (const [key, value] of Object.entries(userInputs.value)) {
      if (value instanceof File) {
        // 将图片文件转换为 base64
        console.log(`[Create] 正在转换图片: ${key} - ${value.name}`);
        const base64 = await fileToBase64(value);
        preparedInputs[key] = base64;
        console.log(`[Create] ✓ 图片已转换为 base64 (${base64.length} 字符)`);
      } else {
        preparedInputs[key] = value;
      }
    }
    
    console.log('[Create] 准备好的输入变量数:', Object.keys(preparedInputs).length);
    
    // 获取工作流配置
    const workflowConfig = selectedTemplate.value.workflow_config;
    if (!workflowConfig) {
      throw new Error('模板缺少工作流配置');
    }
    
    console.log('[Create] ===== 工作流配置检查 =====');
    console.log('[Create] 工作流名称:', (workflowConfig as any).name);
    console.log('[Create] 节点数量:', (workflowConfig as any).nodes?.length);
    
    // 检查每个节点的 api_key 参数
    if ((workflowConfig as any).nodes) {
      (workflowConfig as any).nodes.forEach((node: any, idx: number) => {
        console.log(`[Create] 节点 ${idx + 1}: ${node.title}`);
        console.log(`[Create]   - 模型: ${node.modelId}`);
        if (node.parameters && node.parameters.api_key) {
          const apiKeyValue = node.parameters.api_key;
          console.log(`[Create]   - API Key: ${apiKeyValue ? '***' + String(apiKeyValue).slice(-4) : '(无)'}`);
          console.log(`[Create]   - API Key 类型: ${typeof apiKeyValue}`);
          console.log(`[Create]   - API Key 长度: ${apiKeyValue ? String(apiKeyValue).length : 0}`);
        } else {
          console.log(`[Create]   - API Key: (节点参数中未定义)`);
        }
      });
    }
    console.log('[Create] =====================================');
    
    // 执行工作流
    console.log('[Create] 开始执行工作流...');
    const workflowResults = await executeWorkflow(workflowConfig as any, preparedInputs);
    
    console.log('[Create] ✅ 工作流执行完成!');
    console.log('[Create] 结果数:', workflowResults.length);
    
    // 保存所有执行结果到状态
    executionResults.value = workflowResults;
    
    // 查找最终的视频输出
    const videoResult = workflowResults.find(r => r.type === 'video-gen');
    if (videoResult && videoResult.output) {
      finalVideoUrl.value = videoResult.output;
      executionStatus.value = 'completed';
      console.log('[Create] ✓ 找到视频输出:', finalVideoUrl.value);
    } else {
      // 检查是否有任何输出
      const lastResult = workflowResults[workflowResults.length - 1];
      if (lastResult) {
        finalVideoUrl.value = lastResult.output;
        executionStatus.value = 'completed';
        console.log('[Create] ✓ 使用最后一个节点输出:', finalVideoUrl.value);
      } else {
        throw new Error('工作流未生成任何输出');
      }
    }
    
    // 3. 更新任务结果
    console.log('[Create] 步骤 3：更新任务结果...');
    try {
      // 判断输出类型
      const lastResult = executionResults.value[executionResults.value.length - 1];
      const isVideoOutput = lastResult?.type === 'video-gen';
      const isImageOutput = lastResult?.type === 'image-gen';
      
      // 确定类型
      let outputType: 'image' | 'video' = 'video';
      if (isImageOutput) {
        outputType = 'image';
      } else if (finalVideoUrl.value && !finalVideoUrl.value.match(/\.(mp4|webm|mov)$/i)) {
        outputType = 'image';
      }
      
      // 处理输出 URL - 如果是 base64，必须先上传
      let outputUrl = finalVideoUrl.value;
      if (outputUrl && outputUrl.startsWith('data:')) {
        console.log('[Create] 检测到 base64 数据，必须先上传...');
        console.log('[Create] Base64 数据大小:', Math.round(outputUrl.length / 1024), 'KB');
        
        try {
          const { uploadBase64Image } = await import('@/api');
          const uploadResult: any = await uploadBase64Image(outputUrl);
          
          // API 拦截器已经返回 response.data，所以直接访问 path
          console.log('[Create] 上传结果:', uploadResult);
          const rawPath = uploadResult.path || uploadResult.data?.path;
          
          if (!rawPath) {
            console.error('[Create] ❌ 上传结果中没有 path 字段:', uploadResult);
            throw new Error('上传返回的数据格式不正确');
          }
          
          // 标准化路径（确保以 / 开头）
          outputUrl = normalizeOutputUrl(rawPath);
          console.log('[Create] ✓ Base64 数据已上传并标准化:', outputUrl);
        } catch (uploadError: any) {
          console.error('[Create] ❌ 上传失败:', uploadError);
          console.error('[Create] 错误详情:', uploadError.response?.data || uploadError.message);
          
          // 如果上传失败，不能继续 - base64 数据太大会导致 431 错误
          throw new Error('无法上传生成结果：' + (uploadError.response?.data?.detail || uploadError.message));
        }
      } else if (outputUrl) {
        // 即使不是 base64，也要标准化路径
        outputUrl = normalizeOutputUrl(outputUrl);
        console.log('[Create] 输出 URL 已标准化:', outputUrl);
      }
      
      // 验证 URL 不是 base64
      if (outputUrl && outputUrl.startsWith('data:')) {
        console.error('[Create] ❌ 输出 URL 仍然是 base64，无法保存');
        throw new Error('输出结果格式错误，无法保存');
      }
      
      // 准备所有执行结果（用于在详情页显示）
      // 需要将所有输出都保存到服务器，避免外部 URL 过期
      console.log('[Create] 开始处理所有执行结果...');
      const allOutputs = [];
      
      for (let i = 0; i < executionResults.value.length; i++) {
        const res = executionResults.value[i];
        console.log(`[Create] 处理结果 ${i + 1}/${executionResults.value.length}: ${res.nodeTitle} (${res.type})`);
        
        let processedOutput = res.output;
        
        // 如果是 base64 数据，需要上传
        if (typeof processedOutput === 'string' && processedOutput.startsWith('data:')) {
          console.log(`[Create]   检测到 base64 数据，准备上传...`);
          try {
            const { uploadBase64Image } = await import('@/api');
            const uploadResult: any = await uploadBase64Image(processedOutput);
            const rawPath = uploadResult.path || uploadResult.data?.path;
            
            if (rawPath) {
              processedOutput = normalizeOutputUrl(rawPath);
              console.log(`[Create]   ✓ base64 已上传: ${processedOutput}`);
            }
          } catch (uploadError) {
            console.error(`[Create]   ❌ 上传失败:`, uploadError);
            // 上传失败时使用原始 URL，不阻塞整个流程
          }
        } 
        // 如果是外部 HTTP URL，下载并保存到本地
        else if (typeof processedOutput === 'string' && (processedOutput.startsWith('http://') || processedOutput.startsWith('https://'))) {
          console.log(`[Create]   检测到外部 URL，准备下载...`);
          try {
            const { downloadExternalUrl } = await import('@/api');
            const fileType = res.type === 'video-gen' ? 'video' : 'image';
            const downloadResult: any = await downloadExternalUrl(processedOutput, fileType);
            const rawPath = downloadResult.path || downloadResult.data?.path;
            
            if (rawPath) {
              processedOutput = normalizeOutputUrl(rawPath);
              console.log(`[Create]   ✓ 外部 URL 已下载: ${processedOutput}`);
            }
          } catch (downloadError) {
            console.error(`[Create]   ❌ 下载失败:`, downloadError);
            // 下载失败时使用原始 URL
            processedOutput = normalizeOutputUrl(processedOutput);
          }
        } else if (typeof processedOutput === 'string') {
          // 标准化 URL（本地路径）
          processedOutput = normalizeOutputUrl(processedOutput);
        }
        
        allOutputs.push({
          nodeTitle: res.nodeTitle,
          type: res.type,
          output: processedOutput
        });
      }
      
      console.log(`[Create] ✓ 处理完成，共 ${allOutputs.length} 个结果`);
      
      console.log('[Create] 更新任务数据:', {
        task_id: savedTaskId.value,
        output_type: outputType,
        output_url: outputUrl,
        all_outputs_count: allOutputs.length
      });
      
      const { updateTaskResult } = await import('@/api');
      await updateTaskResult(savedTaskId.value!, {
        output_url: outputUrl,
        output_type: outputType,
        execution_log: JSON.stringify(allOutputs) // 保存所有中间结果
      });
      
      console.log('[Create] ✅ 任务结果已更新（包含所有中间输出）');
    } catch (updateError: any) {
      console.error('[Create] ⚠️ 更新任务结果失败:', updateError);
      console.error('[Create] 错误详情:', updateError.response?.data || updateError.message);
      
      // 如果是 431 错误，给出明确提示
      if (updateError.response?.status === 431) {
        error.value = '保存失败：图片数据过大。请联系管理员配置服务器。';
      } else {
        // 不影响主流程，用户已经看到结果了
        console.log('[Create] 虽然保存失败，但用户已经看到生成结果了');
      }
    }
    
  } catch (e: any) {
    console.error('[Create] ❌ 工作流执行失败');
    console.error('[Create] 错误:', e);
    
    executionStatus.value = 'failed';
    error.value = e.message || '工作流执行失败';
    
    // 如果任务已创建，尝试更新为失败状态
    if (savedTaskId.value) {
      try {
        console.log('[Create] 尝试更新任务状态为失败...');
        // TODO: 添加更新任务失败状态的 API
      } catch (updateError) {
        console.error('[Create] 更新任务失败状态出错:', updateError);
      }
    }
  } finally {
    isSubmitting.value = false;
    console.log('[Create] 工作流执行结束，isSubmitting:', isSubmitting.value);
  }
};

// 辅助函数：将 File 转换为 base64
const fileToBase64 = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      if (e.target?.result) {
        resolve(e.target.result as string);
      } else {
        reject(new Error('无法读取文件'));
      }
    };
    reader.onerror = () => reject(new Error('文件读取失败'));
    reader.readAsDataURL(file);
  });
};

const resetForNew = () => {
  executionStatus.value = 'idle';
  finalVideoUrl.value = null;
  savedTaskId.value = null;
  executionResults.value = []; // 清空执行结果
  // 保留原始输入，实现"使用相同参数重新生成"
  // userInputs.value = {}; // 注释掉，保留上次的输入
  
  // 清除图片预览（但保留值）
  for (const url of Object.values(imagePreviewUrls.value)) {
    if (url && !url.startsWith('/')) {
      URL.revokeObjectURL(url);
    }
  }
  // imagePreviewUrls.value = {}; // 也保留预览
  
  error.value = null;
  
  console.log('[Create] 重置完成，保留了上次的输入参数');
};

// 从 URL 参数加载"复刻同款"的数据
const loadRecreateData = async () => {
  const recreateTaskId = route.query.recreateTaskId as string;
  if (!recreateTaskId) {
    console.log('[Create] 没有检测到复刻任务ID');
    return;
  }
  
  try {
    console.log('[Create] ========== 开始加载复刻数据 ==========');
    console.log('[Create] 任务ID:', recreateTaskId);
    console.log('[Create] 当前模板:', selectedTemplate.value?.name);
    console.log('[Create] 工作流输入数:', workflowInputs.value.length);
    
    // 从后端加载任务数据
    const task: Task = await getTask(recreateTaskId);
    console.log('[Create] 加载的任务数据:', task);
    console.log('[Create] 任务的 user_inputs:', task.user_inputs);
    
    // 如果有 user_inputs，填充到表单
    if (task.user_inputs && typeof task.user_inputs === 'object') {
      console.log('[Create] 开始恢复用户输入...');
      
      let restoredCount = 0;
      let imageCount = 0;
      
      // 恢复所有输入
      for (const [key, value] of Object.entries(task.user_inputs)) {
        console.log(`[Create] 处理字段: ${key} = ${JSON.stringify(value)}`);
        
        // 跳过图片占位符
        if (typeof value === 'string' && (value === '[图片]' || value.startsWith('[图片文件:'))) {
          console.log(`[Create] - 跳过图片字段: ${key}`);
          imageCount++;
          continue;
        }
        
        // 跳过对象类型
        if (typeof value === 'object' && value !== null) {
          console.log(`[Create] - 跳过对象字段: ${key}`);
          continue;
        }
        
        // 恢复简单类型的值
        userInputs.value[key] = value;
        restoredCount++;
        console.log(`[Create] ✓ 已恢复: ${key} = ${value}`);
      }
      
      console.log('[Create] ========================================');
      console.log(`[Create] ✓ 成功恢复 ${restoredCount} 个文本参数`);
      if (imageCount > 0) {
        console.log(`[Create] ⚠️  ${imageCount} 个图片参数需要重新上传`);
      }
      console.log('[Create] 当前 userInputs:', userInputs.value);
      console.log('[Create] ========================================');
    } else {
      console.log('[Create] 任务没有保存用户输入数据');
    }
  } catch (e) {
    console.error('[Create] ❌ 加载复刻数据失败:', e);
  }
};

onMounted(() => {
  loadTemplate(); // loadRecreateData 会在 loadTemplate 完成后自动调用
});

onUnmounted(() => {
  // 清理所有预览URL
  for (const url of Object.values(imagePreviewUrls.value)) {
    if (url && !url.startsWith('/')) {
      URL.revokeObjectURL(url);
    }
  }
});
</script>
