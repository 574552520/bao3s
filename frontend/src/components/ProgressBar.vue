<template>
  <div class="w-full">
    <div class="flex justify-between items-center mb-2">
      <span class="text-sm font-medium text-gray-300">{{ label || '处理中...' }}</span>
      <span class="text-sm font-bold text-white">{{ Math.round(progress) }}%</span>
    </div>
    <div class="w-full bg-gray-700/50 rounded-full h-3 overflow-hidden relative">
      <!-- 背景动画 -->
      <div class="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent animate-shimmer"></div>
      <!-- 进度条 -->
      <div 
        class="h-3 rounded-full transition-all duration-500 ease-out relative overflow-hidden"
        :class="progressClass"
        :style="{ width: `${progress}%` }"
      >
        <!-- 发光效果 -->
        <div class="absolute inset-0 bg-gradient-to-r from-transparent via-white/30 to-transparent animate-shimmer"></div>
        <!-- 闪烁点 -->
        <div class="absolute right-0 top-0 bottom-0 w-3 bg-white/50 rounded-full blur-sm"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  progress: number;
  label?: string;
}>();

const progressClass = computed(() => {
  if (props.progress >= 100) {
    return 'bg-gradient-to-r from-emerald-500 to-green-400';
  }
  return 'bg-gradient-to-r from-brand-primary via-purple-500 to-pink-500';
});
</script>

<style scoped>
@keyframes shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}

.animate-shimmer {
  animation: shimmer 2s infinite;
}
</style>
