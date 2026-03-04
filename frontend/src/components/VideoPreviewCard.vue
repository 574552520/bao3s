<template>
  <div 
    class="relative overflow-hidden cursor-pointer"
    :class="containerClass"
    :style="{ aspectRatio: aspectRatio }"
    @mouseenter="handleMouseEnter"
    @mouseleave="handleMouseLeave"
    @click="$emit('click', $event)"
  >
    <!-- 背景色填充 -->
    <div class="absolute inset-0 bg-black"></div>
    
    <!-- 缩略图 - 居中放大确保覆盖边缘 -->
    <img 
      v-if="thumbnailUrl"
      :src="thumbnailUrl" 
      :alt="alt"
      loading="lazy"
      class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 min-w-[102%] min-h-[102%] w-auto h-auto object-cover transition-opacity duration-300"
      :class="{ 'opacity-0': isPlaying && videoUrl }"
    />
    
    <!-- 无缩略图但有视频时：显示视频首帧作为预览 -->
    <video
      v-else-if="videoUrl"
      :src="videoUrl"
      muted
      playsinline
      preload="metadata"
      class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 min-w-[102%] min-h-[102%] w-auto h-auto object-cover transition-opacity duration-300"
      :class="{ 'opacity-0': isPlaying }"
    ></video>
    
    <!-- 既无缩略图也无视频时的占位背景 -->
    <div 
      v-else 
      class="absolute inset-0 bg-gray-900"
    ></div>
    
    <!-- 视频播放器 - 居中放大确保覆盖边缘 -->
    <video
      v-if="videoUrl"
      ref="videoRef"
      :src="videoUrl"
      loop
      muted
      playsinline
      preload="metadata"
      class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 min-w-[102%] min-h-[102%] w-auto h-auto object-cover opacity-0 transition-opacity duration-300"
      :class="{ 'opacity-100': isPlaying }"
    ></video>

    <!-- 播放图标 -->
    <div 
      v-if="showPlayIcon && videoUrl" 
      class="absolute inset-0 flex items-center justify-center transition-all duration-300 pointer-events-none"
      :class="isPlaying ? 'opacity-0' : 'opacity-100'"
    >
      <div class="w-14 h-14 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center transform transition-transform duration-300 group-hover:scale-110">
        <Play class="w-7 h-7 text-white ml-1" />
      </div>
    </div>

    <!-- 底部渐变 -->
    <div 
      v-if="showGradient"
      class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-gray-900 to-transparent pointer-events-none"
      :class="gradientHeight"
    ></div>

    <!-- 默认插槽：用于覆盖内容（标签、状态等） -->
    <slot :isPlaying="isPlaying"></slot>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { Play } from 'lucide-vue-next';

interface Props {
  thumbnailUrl?: string;
  videoUrl?: string;
  alt?: string;
  aspectRatio?: string;
  showPlayIcon?: boolean;
  showGradient?: boolean;
  gradientHeight?: string;
  containerClass?: string;
}

const props = withDefaults(defineProps<Props>(), {
  aspectRatio: '9/16',
  showPlayIcon: true,
  showGradient: true,
  gradientHeight: 'h-1/2',
  alt: '',
  containerClass: 'bg-gray-900'
});

defineEmits<{
  (e: 'click', event: MouseEvent): void;
  (e: 'play'): void;
  (e: 'pause'): void;
}>();

const videoRef = ref<HTMLVideoElement | null>(null);
const isPlaying = ref(false);

const handleMouseEnter = () => {
  if (videoRef.value && props.videoUrl) {
    videoRef.value.play().catch(() => {});
    isPlaying.value = true;
  }
};

const handleMouseLeave = () => {
  if (videoRef.value) {
    videoRef.value.pause();
    videoRef.value.currentTime = 0;
    isPlaying.value = false;
  }
};

defineExpose({
  play: handleMouseEnter,
  pause: handleMouseLeave,
  isPlaying
});
</script>
