<template>
  <Teleport to="body">
    <Transition name="modal">
      <div 
        v-if="visible"
        class="fixed inset-0 z-[100] flex items-center justify-center bg-black/90 backdrop-blur-sm"
        @click.self="close"
      >
        <!-- 关闭按钮 -->
        <button 
          @click="close"
          class="absolute top-4 right-4 z-10 p-3 bg-white/10 hover:bg-white/20 rounded-full text-white transition-all"
        >
          <X class="w-6 h-6" />
        </button>

        <!-- 媒体容器 -->
        <div class="relative w-auto max-w-[95vw] mx-auto flex flex-col items-center">
          <!-- 视频 -->
          <!-- 移除 w-full 改为 w-auto 配合 max-h/max-w 实现自适应大小，消除黑边 -->
          <video
            v-if="mediaType === 'video'"
            ref="videoRef"
            :src="videoUrl"
            class="max-h-[75vh] max-w-full w-auto h-auto rounded-xl shadow-2xl ring-1 ring-white/10 bg-black/50"
            controls
            autoplay
            loop
            playsinline
          ></video>

          <!-- 图片 -->
          <img
            v-else-if="mediaType === 'image'"
            :src="videoUrl"
            class="max-h-[75vh] max-w-full w-auto h-auto rounded-xl shadow-2xl ring-1 ring-white/10 bg-black/50"
            alt="预览图片"
          />

          <!-- 爆款复刻按钮 -->
          <div class="mt-6 flex justify-center w-full">
            <button 
              @click="goToCreate"
              class="group relative inline-flex items-center justify-center px-8 py-3 font-semibold text-white transition-all duration-200 bg-gradient-to-r from-brand-primary to-purple-600 rounded-full hover:from-red-500 hover:to-purple-500 hover:scale-105 hover:shadow-xl focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-brand-primary"
            >
              <Sparkles class="w-5 h-5 mr-2 animate-pulse" />
              <span>爆款复刻</span>
              <!-- 光效 -->
              <div class="absolute inset-0 rounded-full ring-2 ring-white/20 group-hover:ring-white/40 transition-all"></div>
            </button>
          </div>
        </div>

        <!-- ESC 提示 -->
        <div class="absolute bottom-6 left-1/2 -translate-x-1/2 text-gray-500 text-sm">
          按 ESC 或点击空白处关闭
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, computed } from 'vue';
import { useRouter } from 'vue-router';
import { X, Sparkles } from 'lucide-vue-next';

interface Props {
  visible: boolean;
  videoUrl: string;
  templateId?: string | number;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
  (e: 'close'): void;
}>();

const router = useRouter();

const videoRef = ref<HTMLVideoElement | null>(null);

// 判断媒体类型
const mediaType = computed(() => {
  const url = props.videoUrl.toLowerCase();
  if (url.match(/\.(jpg|jpeg|png|gif|webp|bmp|svg)$/i)) {
    return 'image';
  }
  if (url.match(/\.(mp4|webm|ogg|mov)$/i)) {
    return 'video';
  }
  // 默认根据 URL 中的关键词判断
  if (url.includes('image') || url.includes('img')) {
    return 'image';
  }
  return 'video';
});

const close = () => {
  if (videoRef.value) {
    videoRef.value.pause();
  }
  emit('update:visible', false);
  emit('close');
};

// 跳转到创建页面
const goToCreate = () => {
  close();
  router.push({ name: 'Create', query: { templateId: String(props.templateId) } });
};

// ESC 键关闭
const handleKeydown = (e: KeyboardEvent) => {
  if (e.key === 'Escape' && props.visible) {
    close();
  }
};

// 打开时暂停页面滚动
watch(() => props.visible, (visible) => {
  if (visible) {
    document.body.style.overflow = 'hidden';
  } else {
    document.body.style.overflow = '';
  }
});

onMounted(() => {
  window.addEventListener('keydown', handleKeydown);
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown);
  document.body.style.overflow = '';
});
</script>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.3s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .relative,
.modal-leave-active .relative {
  transition: transform 0.3s ease;
}

.modal-enter-from .relative {
  transform: scale(0.9);
}

.modal-leave-to .relative {
  transform: scale(0.9);
}
</style>
