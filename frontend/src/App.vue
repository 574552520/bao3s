<template>
  <router-view v-slot="{ Component }">
    <transition name="fade" mode="out-in">
      <component :is="Component" />
    </transition>
  </router-view>
</template>

<script setup lang="ts">
import { useWindowSize } from '@vueuse/core';

// 响应式监听窗口大小，强制重绘防止布局错乱
useWindowSize();
</script>
