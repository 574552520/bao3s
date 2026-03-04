<template>
  <MainLayout>
    <div class="fixed inset-0 top-[60px] flex flex-col bg-gray-950">
      <!-- FlowForge 全屏编辑器 - 完全固定 -->
      <div class="w-full h-full overflow-hidden">
        <iframe
          ref="flowforgeIframe"
          :src="flowforgeUrl"
          class="w-full h-full border-0"
          @load="handleIframeLoad"
        ></iframe>
        
        <!-- 加载提示 -->
        <div v-if="!iframeLoaded" class="absolute inset-0 bg-gray-950 flex items-center justify-center">
          <div class="text-center">
            <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-500 mx-auto mb-4"></div>
            <p class="text-gray-400">正在加载 FlowForge 工作流编辑器...</p>
          </div>
        </div>
      </div>
    </div>
  </MainLayout>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import MainLayout from '../../components/Layout/MainLayout.vue';
import { apiClient } from '../../api';

const route = useRoute();
const router = useRouter();

const templateId = computed(() => route.params.id as string | undefined);
const isEdit = computed(() => !!templateId.value);

const isSubmitting = ref(false);
const iframeLoaded = ref(false);
const flowforgeIframe = ref<HTMLIFrameElement | null>(null);

// 动态 FlowForge URL：开发模式使用 3000 端口，生产模式使用构建后的静态文件
const flowforgeUrl = computed(() => {
  // 检测是否是开发模式
  const isDev = import.meta.env.DEV;
  if (isDev) {
    // 开发模式：直接访问 FlowForge 开发服务器
    return 'http://localhost:3000/';
  } else {
    // 生产模式：使用构建后的静态文件
    return '/flowforge/index.html';
  }
});

interface TemplateForm {
  name: string;
  description?: string;
  category?: string;
  workflow_config?: any;
}

const form = ref<TemplateForm>({
  name: '',
  description: '',
  category: 'other',
  workflow_config: null
});

// 加载模板数据
const loadTemplate = async () => {
  if (!templateId.value) return;
  
  try {
    console.log('[TemplateForm] 开始加载模板:', templateId.value);
    const res = await apiClient.get(`/admin/templates/${templateId.value}`);
    console.log('[TemplateForm] 模板数据已加载:', res);
    console.log('[TemplateForm] preview_video:', res.preview_video);
    
    form.value = { 
      name: res.name,
      description: res.description,
      category: res.category,
      workflow_config: res.workflow_config
    };
    
    // 如果有工作流配置，发送给 iframe
    if (res.workflow_config) {
      console.log('[TemplateForm] ===== 准备发送工作流配置到 iframe =====');
      console.log('[TemplateForm] res.preview_video:', res.preview_video);
      console.log('[TemplateForm] res.workflow_config:', res.workflow_config);
      console.log('[TemplateForm] res.workflow_config.previewVideoUrl:', res.workflow_config.previewVideoUrl);
      
      // 确保 previewVideoUrl 存在（从 preview_video 字段补充）
      let previewUrl = res.workflow_config.previewVideoUrl || res.preview_video;
      console.log('[TemplateForm] 合并后的 previewUrl:', previewUrl);
      
      // 统一处理路径：清理并确保只有一个前导斜杠
      if (previewUrl && !previewUrl.startsWith('http')) {
        // 移除开头的所有斜杠和空格
        previewUrl = previewUrl.trim().replace(/^\/+/, '');
        // 添加一个斜杠
        previewUrl = '/' + previewUrl;
      }
      console.log('[TemplateForm] 处理后的 previewUrl:', previewUrl);
      
      const workflowToSend = {
        ...res.workflow_config,
        previewVideoUrl: previewUrl
      };
      
      console.log('[TemplateForm] 最终发送的 workflowToSend:', workflowToSend);
      console.log('[TemplateForm] 最终 previewVideoUrl:', workflowToSend.previewVideoUrl);
      console.log('[TemplateForm] =====================================');
      
      // 等待 iframe 完全加载
      if (iframeLoaded.value && flowforgeIframe.value?.contentWindow) {
        // iframe 已加载，延迟发送确保 iframe 完全就绪
        console.log('[TemplateForm] iframe 已加载，延迟 500ms 后发送');
        setTimeout(() => {
          sendWorkflowToIframe(workflowToSend);
        }, 500);
      } else {
        // iframe 未加载，等待加载完成后发送（在 handleIframeLoad 中）
        console.log('[TemplateForm] iframe 未加载，将在 handleIframeLoad 中发送');
      }
    } else {
      console.log('[TemplateForm] 警告: workflow_config 为空或未定义');
    }
  } catch (e) {
    console.error('加载模板失败', e);
    alert('加载模板失败');
  }
};

// iframe 加载完成
const handleIframeLoad = () => {
  console.log('[TemplateForm] FlowForge iframe 已加载');
  iframeLoaded.value = true;
  
  // 多次尝试发送工作流配置,确保数据加载完成
  const trySendWorkflow = (attempt = 1, maxAttempts = 10) => {
    if (form.value.workflow_config) {
      console.log('[TemplateForm] 第', attempt, '次尝试: 检测到工作流配置，发送中...', form.value.workflow_config);
      sendWorkflowToIframe(form.value.workflow_config);
    } else if (attempt < maxAttempts) {
      console.log('[TemplateForm] 第', attempt, '次尝试: 工作流配置尚未加载，', (500 * attempt), 'ms 后重试...');
      setTimeout(() => trySendWorkflow(attempt + 1, maxAttempts), 500);
    } else {
      console.log('[TemplateForm] 已达到最大重试次数，工作流配置仍为空');
    }
  };
  
  // 延迟开始第一次尝试
  setTimeout(() => trySendWorkflow(), 300);
};

// 向 iframe 发送工作流数据
const sendWorkflowToIframe = (workflowConfig: any) => {
  if (!flowforgeIframe.value?.contentWindow) {
    console.warn('[TemplateForm] contentWindow 不可用');
    return;
  }
  
  try {
    console.log('[TemplateForm] ===== 开始发送工作流配置 =====');
    console.log('[TemplateForm] 原始 workflowConfig:', workflowConfig);
    console.log('[TemplateForm] workflowConfig.previewVideoUrl:', workflowConfig?.previewVideoUrl);
    
    // 深拷贝数据,避免 DataCloneError
    const clonedConfig = JSON.parse(JSON.stringify(workflowConfig));
    
    console.log('[TemplateForm] 深拷贝后 clonedConfig:', clonedConfig);
    console.log('[TemplateForm] 深拷贝后 previewVideoUrl:', clonedConfig?.previewVideoUrl);
    
    flowforgeIframe.value.contentWindow.postMessage({
      type: 'LOAD_WORKFLOW',
      payload: clonedConfig
    }, '*');
    
    console.log('[TemplateForm] ✓ postMessage 已发送');
    console.log('[TemplateForm] =====================================');
  } catch (error) {
    console.error('[TemplateForm] ❌ 发送工作流配置失败:', error);
    console.error('[TemplateForm] 配置数据:', workflowConfig);
  }
};

// 从 iframe 获取工作流数据
const getWorkflowFromIframe = (): Promise<any> => {
  return new Promise((resolve, reject) => {
    if (!flowforgeIframe.value?.contentWindow) {
      reject(new Error('iframe 未加载'));
      return;
    }
    
    const timeout = setTimeout(() => {
      reject(new Error('获取工作流数据超时'));
    }, 5000);
    
    const handler = (event: MessageEvent) => {
      if (event.data.type === 'WORKFLOW_DATA') {
        clearTimeout(timeout);
        window.removeEventListener('message', handler);
        resolve(event.data.payload);
      }
    };
    
    window.addEventListener('message', handler);
    
    // 请求工作流数据
    flowforgeIframe.value.contentWindow.postMessage({
      type: 'GET_WORKFLOW'
    }, '*');
  });
};

// 监听来自 FlowForge 的消息
const handleFlowForgeMessage = async (event: MessageEvent) => {
  const { type, payload } = event.data;
  
  if (type === 'WORKFLOW_SAVED') {
    console.log('[TemplateForm] FlowForge 工作流已保存，准备保存模板:', payload);
    
    // FlowForge 保存时，自动保存为模板
    await saveTemplate(payload);
  } else if (type === 'WORKFLOW_SAVE_AS') {
    console.log('[TemplateForm] FlowForge 另存为新工作流:', payload);
    
    // 另存为：复制当前模板并使用新名称
    await saveAsNewTemplate(payload);
  }
};

// 保存模板到后端
const saveTemplate = async (workflowConfig: any) => {
  if (!workflowConfig?.name) {
    alert('工作流名称不能为空');
    return;
  }
  
  isSubmitting.value = true;
  
  try {
    // 准备保存的数据
    const saveData = {
      name: workflowConfig.name,
      description: workflowConfig.description || '',
      category: 'other', // 默认分类
      workflow_config: workflowConfig,
      // 为向后兼容，提供默认的 fallback 字段
      template_type: 'first_frame',
      image_prompt: '生成精美的图像',
      video_prompt: 'camera zoom in, cinematic',
      is_active: true
    };
    
    let res;
    if (templateId.value) {
      res = await apiClient.put(`/admin/templates/${templateId.value}`, saveData);
      console.log('[TemplateForm] 模板更新成功:', res);
      alert('✅ 模板更新成功！点击确定返回管理后台。');
      router.push('/admin');
    } else {
      res = await apiClient.post('/admin/templates', saveData);
      console.log('[TemplateForm] 模板创建成功:', res);
      alert('✅ 模板创建成功！点击确定返回管理后台。');
      
      // 创建成功后，跳转到管理后台列表
      router.push('/admin');
    }
    
    // 更新表单数据
    form.value.workflow_config = workflowConfig;
    
  } catch (e: any) {
    console.error('[TemplateForm] 保存失败', e);
    let errorMsg = '保存失败';
    if (e?.response?.data?.detail) {
      const detail = e.response.data.detail;
      if (typeof detail === 'string') {
        errorMsg = detail;
      } else if (Array.isArray(detail)) {
        errorMsg = detail.map((err: any) => `${err.loc?.join('.')}: ${err.msg}`).join('\n');
      }
    } else if (e?.message) {
      errorMsg = e.message;
    }
    alert(errorMsg);
  } finally {
    isSubmitting.value = false;
  }
};

// 另存为新模板
const saveAsNewTemplate = async (workflowConfig: any) => {
  if (!workflowConfig?.name) {
    alert('请先在 FlowForge 中设置工作流名称');
    return;
  }

  // 只在编辑模式下才能另存为
  if (!templateId.value) {
    alert('请使用"保存"按钮创建新模板');
    return;
  }

  isSubmitting.value = true;

  try {
    // 调用复制API
    const res = await apiClient.post(
      `/admin/templates/${templateId.value}/duplicate?new_name=${encodeURIComponent(workflowConfig.name)}`
    );
    
    console.log('[TemplateForm] 工作流另存为成功:', res);
    alert(`✅ 新工作流 "${workflowConfig.name}" 创建成功！`);
    
    // 跳转到新创建的模板编辑页面
    router.push(`/admin/templates/${res.id}`);
    
  } catch (e: any) {
    console.error('[TemplateForm] 另存为失败', e);
    let errorMsg = '另存为失败';
    if (e?.response?.data?.detail) {
      errorMsg = e.response.data.detail;
    } else if (e?.message) {
      errorMsg = e.message;
    }
    alert(errorMsg);
  } finally {
    isSubmitting.value = false;
  }
};

onMounted(() => {
  if (templateId.value) {
    loadTemplate();
  }
  
  // 监听来自 FlowForge 的消息
  window.addEventListener('message', handleFlowForgeMessage);
});

onBeforeUnmount(() => {
  window.removeEventListener('message', handleFlowForgeMessage);
});
</script>

<style scoped>
/* 移除滚动条 */
::-webkit-scrollbar {
  display: none;
}
</style>
