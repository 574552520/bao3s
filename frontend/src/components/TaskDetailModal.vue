<template>
  <div 
    v-if="isOpen && task"
    class="fixed inset-0 z-50 flex flex-col bg-black/95 backdrop-blur-md transition-all duration-300"
  >
    <!-- 顶部导航栏 (悬浮) -->
    <div class="absolute top-0 left-0 right-0 z-20 p-4 flex items-center justify-between bg-gradient-to-b from-black/80 to-transparent">
      <div class="flex items-center gap-3">
        <!-- 状态点 -->
        <div class="h-2 w-2 rounded-full" 
          :class="task.status === 'completed' ? 'bg-emerald-400' : 'bg-amber-400'">
        </div>
        <div>
          <h2 class="text-white font-medium text-shadow">{{ currentPreview.title || '生成结果' }}</h2>
          <p class="text-xs text-gray-400">{{ formatDate(task.created_at) }}</p>
        </div>
      </div>
      
      <!-- 右侧操作区 -->
      <div class="flex items-center gap-2">
         <!-- 下载按钮 -->
        <a 
          v-if="currentPreview.url && currentPreview.type !== 'text'"
          :href="currentPreview.url"
          download
          class="p-2 text-gray-300 hover:text-white hover:bg-white/10 rounded-full transition-all"
          title="下载当前文件"
        >
          <Download class="w-5 h-5" />
        </a>

        <button 
          @click="$emit('close')"
          class="p-2 text-gray-300 hover:text-white hover:bg-white/10 rounded-full transition-all"
        >
          <X class="w-6 h-6" />
        </button>
      </div>
    </div>

    <!-- 中间主内容区 -->
    <div class="flex-1 flex overflow-hidden relative" @click.self="$emit('close')">
      <!-- 左侧切换 -->
      <button 
        v-if="previews.length > 1"
        @click.stop="previousPreview"
        class="absolute left-4 top-1/2 -translate-y-1/2 p-3 text-white/50 hover:text-white hover:bg-white/10 rounded-full transition-all z-10 disabled:opacity-0"
        :disabled="currentIndex === 0"
      >
        <ChevronLeft class="w-8 h-8" />
      </button>

      <!-- 主预览内容 -->
      <div 
        class="flex-1 flex items-center justify-center p-4 w-full h-full"
        @click.self="$emit('close')"
      >
         <transition name="fade" mode="out-in">
            <!-- 视频 -->
            <video 
              v-if="currentPreview.type === 'video' && currentPreview.url"
              :key="currentPreview.url"
              :src="currentPreview.url" 
              controls
              autoplay
              loop
              class="max-w-full max-h-[85vh] h-auto w-auto object-contain rounded-lg shadow-2xl ring-1 ring-white/10"
            />
            
            <!-- 图片 -->
            <img 
              v-else-if="currentPreview.type === 'image' && currentPreview.url"
              :key="currentPreview.url"
              :src="currentPreview.url"
              class="max-w-full max-h-[85vh] h-auto w-auto object-contain rounded-lg shadow-2xl ring-1 ring-white/10"
            />
            
            <!-- 文本 -->
            <div 
              v-else-if="currentPreview.type === 'text'"
              :key="currentPreview.content"
              class="w-full max-w-3xl max-h-[80vh] bg-gray-900/90 border border-gray-700/50 rounded-2xl p-8 overflow-y-auto custom-scrollbar shadow-2xl backdrop-blur-sm"
            >
              <h3 class="text-xl font-bold text-white mb-4 sticky top-0 bg-gray-900/90 pb-4 border-b border-gray-700/50">生成文本</h3>
              <p class="text-gray-300 whitespace-pre-wrap leading-relaxed font-mono text-sm">{{ currentPreview.content }}</p>
            </div>
            
            <!-- 无内容 -->
            <div v-else class="text-center text-gray-500">
              <AlertCircle class="w-16 h-16 mx-auto mb-4 opacity-50" />
              <p>无法显示预览</p>
            </div>
         </transition>
      </div>

      <!-- 右侧切换 -->
      <button 
        v-if="previews.length > 1"
        @click.stop="nextPreview"
        class="absolute right-4 top-1/2 -translate-y-1/2 p-3 text-white/50 hover:text-white hover:bg-white/10 rounded-full transition-all z-10 disabled:opacity-0"
        :disabled="currentIndex === previews.length - 1"
      >
        <ChevronRight class="w-8 h-8" />
      </button>
    </div>

    <!-- 底部缩略图栏 (如果有多张) -->
    <div 
      v-if="previews.length > 1"
      class="h-24 bg-black/80 backdrop-blur-md border-t border-white/5 flex items-center justify-center p-2 relative z-20"
    >
      <div class="flex gap-3 overflow-x-auto custom-scrollbar px-4 h-full items-center max-w-full">
         <div 
            v-for="(preview, index) in previews"
            :key="index"
            @click="currentIndex = index"
            class="relative flex-shrink-0 group cursor-pointer rounded-lg overflow-hidden border-2 transition-all w-24 h-16"
            :class="currentIndex === index ? 'border-primary ring-2 ring-primary/50 scale-105' : 'border-transparent opacity-60 hover:opacity-100 hover:scale-105'"
          >
            <!-- 视频缩略图 -->
            <div v-if="preview.type === 'video'" class="w-full h-full bg-gray-800 flex items-center justify-center">
              <Film class="w-5 h-5 text-white/70" />
            </div>
            <!-- 图片缩略图 -->
            <img v-else-if="preview.type === 'image'" :src="preview.url" class="w-full h-full object-cover" />
            <!-- 文本缩略图 -->
            <div v-else class="w-full h-full bg-gray-800 flex items-center justify-center">
              <FileText class="w-5 h-5 text-blue-400" />
            </div>
            
            <!-- 标题 Tooltip -->
            <div class="absolute bottom-0 inset-x-0 bg-black/60 text-[8px] text-white text-center truncate px-1 py-0.5">
              {{ preview.title }}
            </div>
         </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { X, Download, ChevronLeft, ChevronRight, Film, FileText, AlertCircle, Check } from 'lucide-vue-next';

interface Task {
  id: string;
  status: string;
  created_at: string;
  output_video?: string;
  generated_image?: string;
  input_image?: string;
  user_inputs?: Record<string, any>;
  execution_log?: string; // JSON 字符串，包含所有输出
}

interface Preview {
  title: string;
  description: string;
  type: 'video' | 'image' | 'text';
  url?: string;
  content?: string;
}

interface Props {
  isOpen: boolean;
  task: Task | null;
}

const props = defineProps<Props>();
defineEmits<{
  close: [];
}>();

const currentIndex = ref(0);

// 构建预览列表
const previews = computed<Preview[]>(() => {
  if (!props.task) return [];
  
  const result: Preview[] = [];
  
  // 优先从 execution_log 中读取所有输出（最新的保存方式）
  if (props.task.execution_log) {
    try {
      const allOutputs = JSON.parse(props.task.execution_log);
      if (Array.isArray(allOutputs)) {
        console.log('[TaskDetailModal] 从 execution_log 加载输出:', allOutputs);
        allOutputs.forEach((item: any) => {
          if (item.type === 'video-gen') {
            result.push({
              title: item.nodeTitle || '生成视频',
              description: '视频输出',
              type: 'video',
              url: normalizeUrl(item.output)
            });
          } else if (item.type === 'image-gen') {
            result.push({
              title: item.nodeTitle || '生成图片',
              description: '图片输出',
              type: 'image',
              url: normalizeUrl(item.output)
            });
          } else if (item.type === 'llm') {
            result.push({
              title: item.nodeTitle || '文本生成',
              description: '文本输出',
              type: 'text',
              content: item.output
            });
          }
        });
        
        // 如果成功从 execution_log 加载，直接返回
        if (result.length > 0) {
          console.log('[TaskDetailModal] 成功加载', result.length, '个输出');
          return result;
        }
      }
    } catch (e) {
      console.warn('[TaskDetailModal] 解析 execution_log 失败:', e);
    }
  }
  
  // Fallback: 使用旧的单个字段方式
  console.log('[TaskDetailModal] 使用 fallback 方式加载输出');
  
  // 添加视频输出
  if (props.task.output_video) {
    result.push({
      title: '生成视频',
      description: '最终视频输出',
      type: 'video',
      url: normalizeUrl(props.task.output_video)
    });
  }
  
  // 添加生成的图片
  if (props.task.generated_image) {
    result.push({
      title: '生成图片',
      description: '中间生成的图片',
      type: 'image',
      url: normalizeUrl(props.task.generated_image)
    });
  }
  
  // 添加输入图片
  if (props.task.input_image && props.task.input_image !== 'frontend_workflow' && props.task.input_image !== 'frontend_generated') {
    result.push({
      title: '输入图片',
      description: '用户上传的原始图片',
      type: 'image',
      url: normalizeUrl(props.task.input_image)
    });
  }
  
  return result;
});

const currentPreview = computed(() => {
  return previews.value[currentIndex.value] || {
    title: '无预览',
    description: '',
    type: 'text' as const,
    content: '暂无内容'
  };
});

const nextPreview = () => {
  if (currentIndex.value < previews.value.length - 1) {
    currentIndex.value++;
  }
};

const previousPreview = () => {
  if (currentIndex.value > 0) {
    currentIndex.value--;
  }
};

// 监听任务变化，重置索引
watch(() => props.task, () => {
  currentIndex.value = 0;
});

const normalizeUrl = (path: string): string => {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('data:')) {
    return path;
  }
  return path.startsWith('/') ? path : '/' + path;
};

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);
  
  if (minutes < 1) return '刚刚';
  if (minutes < 60) return `${minutes} 分钟前`;
  if (hours < 24) return `${hours} 小时前`;
  if (days < 7) return `${days} 天前`;
  
  return date.toLocaleDateString('zh-CN', { 
    year: 'numeric', 
    month: 'long', 
    day: 'numeric' 
  });
};
</script>

<style scoped>
.custom-scrollbar::-webkit-scrollbar {
  width: 6px;
}

.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}

.custom-scrollbar::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
}

.custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.2);
}
</style>
