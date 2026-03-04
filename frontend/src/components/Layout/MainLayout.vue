<template>
  <div class="min-h-screen flex flex-col bg-gray-950 text-white">
    <!-- Header -->
    <header class="border-b border-gray-800/50 bg-gray-900/90 backdrop-blur-xl sticky top-0 z-50">
      <div class="w-full px-4 lg:px-8 h-16 flex items-center justify-between">
        <router-link to="/" class="flex items-center space-x-3 group">
          <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-primary via-purple-500 to-purple-600 flex items-center justify-center shadow-lg shadow-brand-primary/20 group-hover:shadow-brand-primary/40 transition-shadow">
            <Video class="w-5 h-5 text-white" />
          </div>
          <span class="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-brand-primary to-purple-400">
            爆款复刻
          </span>
        </router-link>
        
        <nav class="hidden md:flex items-center space-x-1">
          <router-link to="/" class="px-4 py-2 text-gray-300 hover:text-white hover:bg-white/5 rounded-lg transition-all">首页</router-link>
          <router-link to="/tasks" class="px-4 py-2 text-gray-300 hover:text-white hover:bg-white/5 rounded-lg transition-all">我的作品</router-link>
        </nav>

        <div class="flex items-center space-x-3">
          <router-link 
            to="/admin" 
            class="px-4 py-2 text-sm bg-white/5 hover:bg-white/10 rounded-xl transition-all border border-white/10 hover:border-white/20"
          >
            管理后台
          </router-link>
        </div>
      </div>
    </header>

    <!-- Main Content Wrapper -->
    <div class="flex-grow flex relative">
      <!-- Main Content -->
      <main class="flex-grow w-full px-4 lg:px-8 py-8">
        <slot />
      </main>
    </div>

    <!-- Footer -->
    <footer class="border-t border-white/5 py-6 bg-gray-900/50">
      <div class="w-full px-4 lg:px-8 text-center text-gray-500 text-sm">
        <p>&copy; 2026 爆款复刻工具. All rights reserved.</p>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { Video } from 'lucide-vue-next';
</script>

<style scoped>
/* 无需额外的样式 */
</style>
