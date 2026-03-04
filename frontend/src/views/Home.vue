<template>
  <MainLayout>
    <!-- Hero Section -->
    <div class="mb-12 text-center relative">
      <!-- 背景装饰 -->
      <div class="absolute inset-0 -z-10 overflow-hidden">
        <div class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-gradient-to-r from-brand-primary/20 via-purple-500/20 to-pink-500/20 rounded-full blur-3xl"></div>
      </div>
      
      <h1 class="text-4xl md:text-6xl font-black mb-6 tracking-tight">
        <span class="bg-clip-text text-transparent bg-gradient-to-r from-brand-primary via-purple-400 to-pink-400">
          一键复刻抖音爆款
        </span>
      </h1>
      <p class="text-gray-400 text-lg max-w-2xl mx-auto leading-relaxed">
        上传你的产品图，AI 自动生成爆款视频开头，抓住黄金前 3 秒，提升转化率。
      </p>
      
      <!-- 统计数据 -->
      <div class="flex items-center justify-center space-x-8 mt-8">
        <div class="text-center">
          <div class="text-2xl font-bold text-white">{{ templateCount }}+</div>
          <div class="text-gray-500 text-sm">爆款模板</div>
        </div>
        <div class="w-px h-10 bg-gray-700"></div>
        <div class="text-center">
          <div class="text-2xl font-bold text-white">3秒</div>
          <div class="text-gray-500 text-sm">快速生成</div>
        </div>
        <div class="w-px h-10 bg-gray-700"></div>
        <div class="text-center">
          <div class="text-2xl font-bold text-white">AI</div>
          <div class="text-gray-500 text-sm">智能创作</div>
        </div>
      </div>
    </div>

    <!-- 过滤器 -->
    <div class="flex justify-center mb-8">
      <div class="inline-flex bg-gray-800/50 backdrop-blur-sm rounded-2xl p-1.5 border border-white/5 flex-wrap gap-2">
        <button 
          v-for="tag in allTags" 
          :key="tag.value"
          @click="filterTag = tag.value"
          class="px-5 py-2.5 rounded-xl text-sm font-medium transition-all relative"
          :class="filterTag === tag.value 
            ? 'bg-gradient-to-r from-brand-primary to-purple-600 text-white shadow-lg' 
            : 'text-gray-400 hover:text-white hover:bg-white/5'"
        >
          {{ tag.label }}
        </button>
      </div>
    </div>

    <!-- 模板列表 -->
    <div v-if="loading" class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
      <div v-for="i in 12" :key="i" class="bg-gradient-to-br from-gray-800 to-gray-900 rounded-2xl aspect-[9/16] animate-pulse"></div>
    </div>

    <div v-else-if="filteredTemplates.length > 0" class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
      <TemplateCard 
        v-for="template in filteredTemplates" 
        :key="template.id" 
        :template="template"
        @select="selectTemplate(template)"
      />
    </div>

    <div v-else class="text-center py-20">
      <div class="inline-flex items-center justify-center w-20 h-20 rounded-full bg-gradient-to-br from-gray-800 to-gray-900 mb-6">
        <Inbox class="w-10 h-10 text-gray-500" />
      </div>
      <h3 class="text-xl font-medium text-white mb-2">暂无模板</h3>
      <p class="text-gray-400">请稍后再来看看，或联系管理员添加模板。</p>
    </div>
  </MainLayout>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import MainLayout from '../components/Layout/MainLayout.vue';
import TemplateCard from '../components/TemplateCard.vue';
import { getTemplates, getTags, type Template, type Tag } from '../api';
import { Inbox } from 'lucide-vue-next';

const router = useRouter();
const templates = ref<Template[]>([]);
const tags = ref<Tag[]>([]);
const loading = ref(true);
const filterTag = ref('all');

// 所有标签（包括"全部"）
const allTags = computed(() => {
  const tagList = [{ label: '全部', value: 'all' }];
  tags.value.forEach(tag => {
    tagList.push({ label: tag.name, value: tag.name });
  });
  return tagList;
});

const templateCount = computed(() => templates.value.length);

const filteredTemplates = computed(() => {
  if (filterTag.value === 'all') {
    return templates.value;
  }
  // 根据标签筛选模板
  return templates.value.filter(t => {
    // 如果模板有标签，检查是否包含选中的标签
    if (t.tag_list && Array.isArray(t.tag_list) && t.tag_list.length > 0) {
      return t.tag_list.some((tag: any) => tag.name === filterTag.value);
    }
    // 如果模板没有标签，不显示在任何筛选结果中（只在"全部"中显示）
    return false;
  });
});

const fetchTemplates = async () => {
  loading.value = true;
  try {
    const res = await getTemplates();
    templates.value = res.items || [];
  } catch (error) {
    console.error('Failed to fetch templates:', error);
  } finally {
    loading.value = false;
  }
};

const fetchTags = async () => {
  try {
    const res = await getTags();
    tags.value = res || [];
  } catch (error) {
    console.error('Failed to fetch tags:', error);
  }
};

const selectTemplate = (template: Template) => {
  router.push({ name: 'Create', query: { templateId: template.id } });
};

onMounted(() => {
  fetchTags();
  fetchTemplates();
});
</script>
