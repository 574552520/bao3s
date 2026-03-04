<template>
  <MainLayout>
    <div class="w-full">
      <div class="mb-8">
        <h1 class="text-3xl font-bold text-white mb-2">我的作品</h1>
        <p class="text-gray-400">查看所有生成任务和历史记录</p>
      </div>

      <!-- 加载状态 -->
      <div v-if="loading" class="flex items-center justify-center py-20">
        <Loader2 class="w-8 h-8 animate-spin text-brand-primary" />
        <span class="ml-3 text-gray-400">加载中...</span>
      </div>

      <!-- 空状态 -->
      <div v-else-if="tasks.length === 0" class="flex flex-col items-center justify-center py-20">
        <div class="w-24 h-24 rounded-full bg-gradient-to-br from-gray-800 to-gray-900 flex items-center justify-center mb-6">
          <Video class="w-10 h-10 text-gray-600" />
        </div>
        <h3 class="text-xl font-medium text-gray-300 mb-2">暂无生成记录</h3>
        <p class="text-gray-500 mb-6">选择一个模板开始生成您的第一个视频</p>
        <router-link 
          to="/" 
          class="inline-flex items-center px-6 py-3 bg-gradient-to-r from-brand-primary to-purple-600 hover:from-red-600 hover:to-purple-700 text-white rounded-xl transition-all shadow-lg shadow-brand-primary/20"
        >
          <Sparkles class="w-5 h-5 mr-2" />
          开始创作
        </router-link>
      </div>

      <!-- 任务列表 -->
      <div v-else class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
        <div 
          v-for="task in tasks" 
          :key="task.id"
          class="group bg-gray-900 rounded-2xl overflow-hidden border border-white/5 hover:border-white/20 transition-all duration-300 hover:shadow-xl hover:shadow-brand-primary/5 hover:-translate-y-1 flex flex-col"
        >
          <!-- 预览区域 -->
          <div class="relative flex-1">
            <!-- 删除按钮 -->
            <button 
              @click.stop="confirmDelete(task)"
              class="absolute top-2 right-2 z-20 p-2 bg-black/60 hover:bg-red-500 rounded-full text-white opacity-0 group-hover:opacity-100 transition-all backdrop-blur-sm"
              title="删除"
            >
              <X class="w-4 h-4" />
            </button>

            <!-- 完成状态：使用 VideoPreviewCard 组件 -->
            <VideoPreviewCard
              v-if="task.status === 'completed' && (task.output_video || task.generated_image)"
              :video-url="task.output_video ? getAssetUrl(task.output_video) : undefined"
              :thumbnail-url="getThumbnailUrl(task)"
              aspect-ratio="9/16"
              gradient-height="h-20"
              class="h-full"
              :show-play-icon="!!task.output_video"
              @click="openVideoModal(task)"
            >
              <!-- 状态徽章 -->
              <div class="absolute top-2 left-2 z-10 pointer-events-none">
                <span 
                  class="inline-flex items-center px-2.5 py-1 text-xs font-medium rounded-full backdrop-blur-sm"
                  :class="getStatusClass(task.status)"
                >
                  <span class="w-1.5 h-1.5 rounded-full mr-1.5" :class="getStatusDotClass(task.status)"></span>
                  {{ getStatusText(task.status) }}
                </span>
              </div>
              
              <!-- 放大提示 -->
              <div class="absolute bottom-2 right-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity">
                <div class="p-1.5 bg-black/50 hover:bg-black/70 rounded-full backdrop-blur-sm cursor-pointer">
                  <Maximize2 class="w-3.5 h-3.5 text-white" />
                </div>
              </div>
            </VideoPreviewCard>
            
            <!-- 处理中/待处理/失败：显示输入图片+状态 -->
            <div v-else class="aspect-[9/16] relative bg-gray-900 overflow-hidden h-full">
              <!-- 添加背景色填充 -->
              <div class="absolute inset-0 bg-black"></div>
              
              <img 
                v-if="task.input_image" 
                :src="getAssetUrl(task.input_image)" 
                class="absolute inset-0 w-full h-full object-cover opacity-40 blur-sm"
              />
              <div class="relative z-10 w-full h-full flex flex-col items-center justify-center text-center p-4">
                <!-- 处理中 -->
                <div v-if="task.status === 'processing' || task.status === 'pending'" class="flex flex-col items-center">
                  <div class="w-14 h-14 rounded-full bg-gradient-to-br from-brand-primary/20 to-purple-500/20 flex items-center justify-center mb-3 backdrop-blur-sm">
                    <Loader2 class="w-7 h-7 animate-spin text-brand-primary" />
                  </div>
                  <p class="text-white text-sm font-medium mb-2">{{ task.current_step || '生成中...' }}</p>
                  <div class="w-28 bg-gray-700/50 rounded-full h-2 overflow-hidden">
                    <div 
                      class="bg-gradient-to-r from-brand-primary to-purple-500 h-2 rounded-full transition-all duration-500"
                      :style="{ width: `${task.progress}%` }"
                    ></div>
                  </div>
                </div>
                
                <!-- 失败 -->
                <div v-else-if="task.status === 'failed'" class="flex flex-col items-center">
                  <div class="w-14 h-14 rounded-full bg-red-500/20 flex items-center justify-center mb-3">
                    <AlertCircle class="w-7 h-7 text-red-400" />
                  </div>
                  <p class="text-red-400 text-sm font-medium">生成失败</p>
                </div>
                
                <!-- 已取消 -->
                <div v-else-if="task.status === 'cancelled'" class="flex flex-col items-center">
                  <div class="w-14 h-14 rounded-full bg-gray-500/20 flex items-center justify-center mb-3">
                    <XCircle class="w-7 h-7 text-gray-400" />
                  </div>
                  <p class="text-gray-400 text-sm font-medium">已取消</p>
                </div>
              </div>

              <!-- 状态徽章 -->
              <div class="absolute top-2 left-2 z-10 pointer-events-none">
                <span 
                  class="inline-flex items-center px-2.5 py-1 text-xs font-medium rounded-full backdrop-blur-sm"
                  :class="getStatusClass(task.status)"
                >
                  <span class="w-1.5 h-1.5 rounded-full mr-1.5" :class="getStatusDotClass(task.status)"></span>
                  {{ getStatusText(task.status) }}
                </span>
              </div>

              <!-- 底部渐变 -->
              <div class="absolute inset-x-0 bottom-0 h-20 bg-gradient-to-t from-gray-900 to-transparent pointer-events-none"></div>
            </div>
          </div>

          <!-- 信息区域 -->
          <div class="relative z-10 -mt-px p-3 bg-gray-900 border-t border-white/5">
            <div class="text-gray-400 text-xs mb-3">{{ formatDate(task.created_at) }}</div>

            <!-- 操作按钮 -->
            <div class="flex space-x-2">
              <!-- 下载按钮 -->
              <a 
                v-if="task.status === 'completed' && (task.output_video || task.generated_image)"
                :href="getAssetUrl(task.output_video || task.generated_image)"
                download
                @click.stop
                class="flex-1 py-2 bg-gradient-to-r from-brand-primary to-purple-600 hover:from-red-600 hover:to-purple-700 text-white text-center rounded-lg transition-all flex items-center justify-center text-xs font-medium shadow-lg shadow-brand-primary/20"
              >
                <Download class="w-3.5 h-3.5 mr-1" />
                下载
              </a>

              <!-- 重试下载按钮（下载失败时显示） -->
              <button 
                v-else-if="task.status === 'failed' && task.error_message?.includes('下载失败')"
                @click="retryDownload(task)"
                :disabled="task.retrying"
                class="flex-1 py-2 bg-amber-500/20 hover:bg-amber-500/30 text-amber-400 text-center rounded-lg transition-all flex items-center justify-center text-xs font-medium border border-amber-500/30"
              >
                <Loader2 v-if="task.retrying" class="w-3.5 h-3.5 mr-1 animate-spin" />
                <RefreshCw v-else class="w-3.5 h-3.5 mr-1" />
                {{ task.retrying ? '重试中...' : '重试下载' }}
              </button>

              <!-- 重新生成按钮（其他失败情况） -->
              <button 
                v-else-if="task.status === 'failed'"
                @click="recreate(task)"
                class="flex-1 py-2 bg-white/5 hover:bg-white/10 text-white text-center rounded-lg transition-all flex items-center justify-center text-xs font-medium border border-white/10"
              >
                <RefreshCw class="w-3.5 h-3.5 mr-1" />
                重新生成
              </button>
              
              <!-- 再次复刻按钮 -->
              <button 
                v-if="task.status !== 'failed' || !task.error_message?.includes('下载失败')"
                @click="recreate(task)"
                class="flex-1 py-2 bg-white/5 hover:bg-white/10 text-white text-center rounded-lg transition-all flex items-center justify-center text-xs font-medium border border-white/10"
              >
                <RefreshCw class="w-3.5 h-3.5 mr-1" />
                复刻
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- 加载更多 -->
      <div v-if="hasMore && !loading" class="mt-10 text-center">
        <button 
          @click="loadMore"
          class="px-8 py-3 bg-white/5 hover:bg-white/10 text-white rounded-xl transition-all border border-white/10 hover:border-white/20"
        >
          加载更多
        </button>
      </div>
    </div>

    <!-- 删除确认弹窗 -->
    <Transition name="fade">
      <div 
        v-if="deleteConfirm.show" 
        class="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
        @click.self="deleteConfirm.show = false"
      >
        <div class="bg-gradient-to-br from-gray-800 to-gray-900 rounded-2xl p-6 max-w-sm w-full border border-white/10 shadow-2xl">
          <div class="w-12 h-12 rounded-full bg-red-500/20 flex items-center justify-center mb-4 mx-auto">
            <AlertCircle class="w-6 h-6 text-red-400" />
          </div>
          <h3 class="text-lg font-bold text-white text-center mb-2">确认删除</h3>
          <p class="text-gray-400 text-center mb-6">删除后无法恢复，确定要删除这个任务吗？</p>
          <div class="flex space-x-3">
            <button 
              @click="deleteConfirm.show = false"
              class="flex-1 py-3 bg-white/5 hover:bg-white/10 text-white rounded-xl transition-all border border-white/10"
            >
              取消
            </button>
            <button 
              @click="doDelete"
              :disabled="deleteConfirm.loading"
              class="flex-1 py-3 bg-red-500 hover:bg-red-600 text-white rounded-xl transition-all flex items-center justify-center font-medium"
            >
              <Loader2 v-if="deleteConfirm.loading" class="w-4 h-4 animate-spin mr-2" />
              删除
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- 视频全屏预览弹窗（旧版，保留兼容） -->
    <VideoModal 
      v-model:visible="videoModal.show"
      :video-url="videoModal.url"
    />
    
    <!-- 任务详情模态框（新版，显示所有输出） -->
    <TaskDetailModal
      :is-open="taskDetailModal.isOpen"
      :task="taskDetailModal.task"
      @close="taskDetailModal.isOpen = false; taskDetailModal.task = null"
    />
  </MainLayout>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import MainLayout from '../components/Layout/MainLayout.vue';
import VideoPreviewCard from '../components/VideoPreviewCard.vue';
import VideoModal from '../components/VideoModal.vue';
import TaskDetailModal from '../components/TaskDetailModal.vue';
import { getTasks, deleteTask, retryDownloadVideo, type Task } from '../api';
import { 
  Video, Sparkles, Loader2, AlertCircle, XCircle, 
  Download, RefreshCw, X, Maximize2 
} from 'lucide-vue-next';

const router = useRouter();

const tasks = ref<Task[]>([]);
const loading = ref(true);
const hasMore = ref(false);
const page = ref(1);
const pageSize = 18;

// 删除确认
const deleteConfirm = reactive({
  show: false,
  loading: false,
  taskId: null as string | null
});

// 视频弹窗
const videoModal = reactive({
  show: false,
  url: ''
});

// 任务详情模态框
const taskDetailModal = ref({
  isOpen: false,
  task: null as Task | null
});

// 轮询定时器
let pollTimer: number | null = null;

// 处理资源 URL
const getAssetUrl = (path: string | undefined) => {
  if (!path) return '';
  if (path.startsWith('http') || path.startsWith('/')) {
    return path;
  }
  return '/' + path;
};

// 获取缩略图 URL（只在真正有图片时返回）
const getThumbnailUrl = (task: Task): string | undefined => {
  const imageUrl = task.generated_image || task.input_image;
  if (!imageUrl) return undefined;
  
  // 过滤掉特殊标记
  if (imageUrl === 'frontend_workflow' || imageUrl === 'frontend_generated') {
    return undefined;
  }
  
  return getAssetUrl(imageUrl) || undefined;
};

// 打开视频/图片弹窗
const openVideoModal = (task: Task) => {
  // 新逻辑：打开任务详情模态框
  taskDetailModal.value.isOpen = true;
  taskDetailModal.value.task = task;
  
  // 保留旧的 videoModal 逻辑（如果需要简单预览）
  // const mediaUrl = task.output_video || task.generated_image;
  // if (mediaUrl) {
  //   videoModal.url = getAssetUrl(mediaUrl);
  //   videoModal.show = true;
  // }
};

// 状态样式
const getStatusClass = (status: string) => {
  switch (status) {
    case 'completed': return 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30';
    case 'processing': return 'bg-blue-500/20 text-blue-400 border border-blue-500/30';
    case 'pending': return 'bg-amber-500/20 text-amber-400 border border-amber-500/30';
    case 'failed': return 'bg-red-500/20 text-red-400 border border-red-500/30';
    case 'cancelled': return 'bg-gray-500/20 text-gray-400 border border-gray-500/30';
    default: return 'bg-gray-500/20 text-gray-400 border border-gray-500/30';
  }
};

// 状态点样式
const getStatusDotClass = (status: string) => {
  switch (status) {
    case 'completed': return 'bg-emerald-400';
    case 'processing': return 'bg-blue-400 animate-pulse';
    case 'pending': return 'bg-amber-400 animate-pulse';
    case 'failed': return 'bg-red-400';
    case 'cancelled': return 'bg-gray-400';
    default: return 'bg-gray-400';
  }
};

// 状态文字
const getStatusText = (status: string) => {
  switch (status) {
    case 'completed': return '完成';
    case 'processing': return '生成中';
    case 'pending': return '排队中';
    case 'failed': return '失败';
    case 'cancelled': return '已取消';
    default: return status;
  }
};

// 格式化日期
const formatDate = (dateStr: string) => {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  
  if (diff < 60000) return '刚刚';
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`;
  if (diff < 604800000) return `${Math.floor(diff / 86400000)} 天前`;
  
  return date.toLocaleDateString('zh-CN');
};

// 加载任务列表
const loadTasks = async (reset = false) => {
  if (reset) {
    page.value = 1;
    tasks.value = [];
  }
  
  loading.value = true;
  try {
    const res = await getTasks({ 
      page: page.value, 
      page_size: pageSize,
      order_by: 'created_at',
      order_dir: 'desc'
    });
    
    if (reset) {
      tasks.value = res.items || res;
    } else {
      tasks.value = [...tasks.value, ...(res.items || res)];
    }
    
    hasMore.value = (res.items || res).length >= pageSize;
  } catch (e) {
    console.error('Failed to load tasks', e);
  } finally {
    loading.value = false;
  }
};

// 加载更多
const loadMore = () => {
  page.value++;
  loadTasks();
};

// 再次复刻
const recreate = (task: Task) => {
  router.push({
    path: '/create',
    query: { 
      templateId: task.template_id,
      recreateTaskId: task.id
    }
  });
};

// 重试下载视频
const retryDownload = async (task: Task) => {
  task.retrying = true;
  try {
    await retryDownloadVideo(task.id);
    // 重新加载任务列表
    await loadTasks(true);
  } catch (e: any) {
    console.error('重试下载失败:', e);
    alert(e.response?.data?.detail || '重试下载失败，请稍后重试');
  } finally {
    task.retrying = false;
  }
};

// 确认删除
const confirmDelete = (task: Task) => {
  deleteConfirm.taskId = task.id;
  deleteConfirm.show = true;
};

// 执行删除
const doDelete = async () => {
  if (!deleteConfirm.taskId) return;
  
  deleteConfirm.loading = true;
  try {
    await deleteTask(deleteConfirm.taskId);
    tasks.value = tasks.value.filter(t => t.id !== deleteConfirm.taskId);
    deleteConfirm.show = false;
  } catch (e) {
    console.error('Failed to delete task', e);
  } finally {
    deleteConfirm.loading = false;
  }
};

// 轮询检查进行中的任务
const startPolling = () => {
  pollTimer = window.setInterval(async () => {
    const processingTasks = tasks.value.filter(
      t => t.status === 'processing' || t.status === 'pending'
    );
    
    if (processingTasks.length > 0) {
      try {
        const res = await getTasks({ 
          page: 1, 
          page_size: pageSize,
          order_by: 'created_at',
          order_dir: 'desc'
        });
        tasks.value = res.items || res;
      } catch (e) {
        console.error('Failed to refresh tasks', e);
      }
    }
  }, 8000);
};

onMounted(() => {
  // 强制刷新任务列表（确保获取最新任务）
  loadTasks(true);
  startPolling();
});

onUnmounted(() => {
  if (pollTimer) {
    clearInterval(pollTimer);
  }
});
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
