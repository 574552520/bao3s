<template>
  <div class="group relative bg-gray-900 rounded-2xl overflow-hidden shadow-lg transition-all duration-300 hover:-translate-y-2 hover:shadow-2xl hover:shadow-brand-primary/10 border border-white/5 hover:border-white/20 flex flex-col gpu-accelerated">
    <!-- 视频预览区域 -->
    <VideoPreviewCard
      :thumbnail-url="thumbnailUrl"
      :video-url="previewVideoUrl"
      :alt="template.name"
      aspect-ratio="9/16"
      gradient-height="h-1/2"
      class="flex-1"
      @click="handlePreviewClick"
    >
      <template #default="{ isPlaying }">
        <!-- 标签区域 -->
        <div class="absolute bottom-4 left-4 right-4 z-10 pointer-events-none">
           <h3 class="text-lg font-bold text-white truncate mb-1 text-shadow">{{ template.name }}</h3>
           <div class="flex items-center text-xs text-gray-300">
             <div class="flex items-center bg-black/40 backdrop-blur-md rounded-full px-2 py-1 border border-white/10">
               <Video class="w-3 h-3 mr-1" />
               <span>{{ template.use_count || 0 }} 次使用</span>
             </div>
           </div>
        </div>

        <!-- 热门标签 -->
        <div v-if="template.use_count > 10" class="absolute top-3 left-3 z-10 pointer-events-none">
          <span class="px-2 py-1 bg-gradient-to-r from-amber-500 to-orange-500 text-white text-xs font-medium rounded-full flex items-center shadow-lg">
            <Flame class="w-3 h-3 mr-1" />
            热门
          </span>
        </div>

        <!-- 放大提示 -->
        <div v-if="previewVideoUrl" class="absolute top-3 right-3 z-10 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
          <div class="p-1.5 bg-black/50 hover:bg-black/70 rounded-full backdrop-blur-sm transition-colors cursor-pointer">
            <Maximize2 class="w-3.5 h-3.5 text-white" />
          </div>
        </div>
      </template>
    </VideoPreviewCard>

    <!-- 操作栏 - 添加相对定位和负边距以消除缝隙 -->
    <div class="relative z-10 -mt-px p-4 flex justify-end items-center bg-gray-900 border-t border-white/5">
      <button 
        @click.stop="$emit('select')"
        class="bg-gradient-to-r from-brand-primary to-purple-600 hover:from-red-600 hover:to-purple-700 text-white px-5 py-2 rounded-full text-sm font-medium transition-all flex items-center shadow-lg shadow-brand-primary/20 hover:shadow-brand-primary/40 hover:scale-105"
      >
        <Sparkles class="w-4 h-4 mr-1.5" />
        同款
      </button>
    </div>

    <!-- 视频全屏预览弹窗 -->
    <VideoModal 
      v-model:visible="showModal"
      :video-url="previewVideoUrl"
      :template-id="template.id"
    />
  </div>
</template>

<style scoped>
.text-shadow {
  text-shadow: 0 2px 4px rgba(0,0,0,0.5);
}
</style>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { Video, Sparkles, Flame, Maximize2 } from 'lucide-vue-next';
import VideoPreviewCard from './VideoPreviewCard.vue';
import VideoModal from './VideoModal.vue';

const props = defineProps<{
  template: any;
}>();

defineEmits(['select']);

const showModal = ref(false);

// 处理资源 URL - 首页直接使用相对路径即可
const getAssetUrl = (path: string | undefined) => {
  if (!path) return '';
  // 如果已经是完整URL,直接返回
  if (path.startsWith('http://') || path.startsWith('https://')) {
    return path;
  }
  // 确保有前导斜杠
  return path.startsWith('/') ? path : '/' + path;
};

const thumbnailUrl = computed(() => getAssetUrl(props.template.thumbnail) || '/placeholder-thumb.svg');
const previewVideoUrl = computed(() => getAssetUrl(props.template.preview_video));

// 点击预览区域
const handlePreviewClick = () => {
  if (previewVideoUrl.value) {
    showModal.value = true;
  }
};
</script>
