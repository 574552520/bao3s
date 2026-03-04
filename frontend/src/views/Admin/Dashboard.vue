<template>
  <MainLayout>
    <div class="container mx-auto px-4 py-8">
      <div class="flex justify-between items-center mb-8">
        <h1 class="text-3xl font-bold">管理后台</h1>
        <div class="flex gap-4">
          <button
            @click="showTagsModal = true"
            class="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg flex items-center transition-colors"
          >
            <Tag class="w-5 h-5 mr-2" /> 管理标签
          </button>
          <router-link 
            to="/admin/templates/new" 
            class="bg-brand-primary hover:bg-red-600 text-white px-4 py-2 rounded-lg flex items-center transition-colors"
          >
            <Plus class="w-5 h-5 mr-2" /> 新增模板
          </router-link>
        </div>
      </div>

      <!-- 统计卡片 -->
      <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-12">
        <div class="bg-gray-800 p-6 rounded-xl shadow-lg border border-gray-700">
          <div class="text-gray-400 text-sm mb-1">总模板数</div>
          <div class="text-3xl font-bold">{{ stats.templates?.total || 0 }}</div>
        </div>
        <div class="bg-gray-800 p-6 rounded-xl shadow-lg border border-gray-700">
          <div class="text-gray-400 text-sm mb-1">启用模板</div>
          <div class="text-3xl font-bold text-green-400">{{ stats.templates?.active || 0 }}</div>
        </div>
        <div class="bg-gray-800 p-6 rounded-xl shadow-lg border border-gray-700">
          <div class="text-gray-400 text-sm mb-1">总任务数</div>
          <div class="text-3xl font-bold">{{ stats.tasks?.total || 0 }}</div>
        </div>
        <div class="bg-gray-800 p-6 rounded-xl shadow-lg border border-gray-700">
          <div class="text-gray-400 text-sm mb-1">完成任务</div>
          <div class="text-3xl font-bold text-brand-secondary">{{ stats.tasks?.completed || 0 }}</div>
        </div>
      </div>

      <!-- 模板列表 -->
      <h2 class="text-xl font-bold mb-4">模板列表</h2>
      <div class="bg-gray-800 rounded-xl overflow-hidden shadow-lg border border-gray-700">
        <table class="w-full text-left">
          <thead class="bg-gray-900/50 text-gray-400 text-sm uppercase">
            <tr>
              <th class="px-6 py-3">封面</th>
              <th class="px-6 py-3">名称</th>
              <th class="px-6 py-3">类型</th>
              <th class="px-6 py-3">标签</th>
              <th class="px-6 py-3">使用次数</th>
              <th class="px-6 py-3">状态</th>
              <th class="px-6 py-3">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-700">
            <tr v-for="template in templates" :key="template.id" class="hover:bg-gray-700/50 transition-colors">
              <td class="px-6 py-4">
                <img 
                  :src="getAssetUrl(template.thumbnail)" 
                  @error="handleImageError"
                  class="w-16 h-20 rounded object-cover bg-gray-900" 
                />
              </td>
              <td class="px-6 py-4">
                <div class="font-medium">{{ template.name }}</div>
                <div class="text-xs text-gray-500 mt-1">{{ template.description || '暂无描述' }}</div>
              </td>
              <td class="px-6 py-4">
                <span class="px-2 py-1 text-xs rounded-full bg-gray-700 text-gray-300">
                  {{ template.template_type === 'first_frame' ? '首帧生成' : '首尾帧' }}
                </span>
              </td>
              <td class="px-6 py-4">
                <div class="flex flex-wrap gap-1">
                  <span 
                    v-for="tag in template.tag_list" 
                    :key="tag.id"
                    class="px-2 py-1 text-xs rounded-full bg-purple-900/30 text-purple-400 border border-purple-500/30"
                  >
                    {{ tag.name }}
                  </span>
                  <button
                    @click="openTagEditor(template)"
                    class="px-2 py-1 text-xs rounded-full bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
                    title="编辑标签"
                  >
                    + 编辑
                  </button>
                </div>
              </td>
              <td class="px-6 py-4">
                <span class="text-gray-400">{{ template.use_count || 0 }}</span>
              </td>
              <td class="px-6 py-4">
                <span 
                  class="px-2 py-1 text-xs rounded-full cursor-pointer"
                  :class="template.is_active ? 'bg-green-900/30 text-green-400' : 'bg-red-900/30 text-red-400'"
                  @click="toggleStatus(template)"
                >
                  {{ template.is_active ? '启用' : '禁用' }}
                </span>
              </td>
              <td class="px-6 py-4">
                <div class="flex space-x-3">
                  <router-link :to="`/admin/templates/${template.id}`" class="text-brand-secondary hover:text-white transition-colors" title="编辑">
                    <Edit class="w-5 h-5" />
                  </router-link>
                  <button @click="openDuplicateModal(template)" class="text-blue-500 hover:text-blue-400 transition-colors" title="另存为">
                    <Copy class="w-5 h-5" />
                  </button>
                  <button @click="deleteTemplate(template.id)" class="text-red-500 hover:text-red-400 transition-colors" title="删除">
                    <Trash2 class="w-5 h-5" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        
        <div v-if="templates.length === 0" class="p-8 text-center text-gray-500">
          暂无模板，点击右上角"新增模板"开始创建
        </div>
      </div>
    </div>

    <!-- 标签管理模态框 -->
    <Teleport to="body">
      <div 
        v-if="showTagsModal" 
        class="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4"
        @click.self="showTagsModal = false"
      >
        <div class="bg-gray-900 rounded-2xl w-full max-w-2xl border border-gray-700 shadow-2xl">
          <div class="p-6 border-b border-gray-700 flex justify-between items-center">
            <h3 class="text-2xl font-bold text-white">标签管理</h3>
            <button @click="showTagsModal = false" class="text-gray-400 hover:text-white transition-colors">
              <X class="w-6 h-6" />
            </button>
          </div>
          
          <div class="p-6">
            <!-- 新增标签表单 -->
            <div class="flex gap-3 mb-6">
              <input 
                v-model="newTagName"
                @keyup.enter="createNewTag"
                type="text"
                placeholder="输入新标签名称..."
                class="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-purple-500"
              />
              <button 
                @click="createNewTag"
                :disabled="!newTagName.trim()"
                class="px-6 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                添加
              </button>
            </div>

            <!-- 标签列表 -->
            <div class="space-y-2 max-h-96 overflow-y-auto">
              <div 
                v-for="tag in allTags" 
                :key="tag.id"
                class="flex items-center justify-between p-3 bg-gray-800 rounded-lg border border-gray-700 hover:border-gray-600 transition-colors"
              >
                <div class="flex items-center gap-3">
                  <Tag class="w-5 h-5 text-purple-400" />
                  <span class="text-white font-medium">{{ tag.name }}</span>
                </div>
                <button 
                  @click="deleteSelectedTag(tag.id)"
                  class="text-red-400 hover:text-red-300 transition-colors"
                  title="删除标签"
                >
                  <Trash2 class="w-5 h-5" />
                </button>
              </div>
              
              <div v-if="allTags.length === 0" class="text-center text-gray-500 py-8">
                暂无标签，添加第一个标签吧
              </div>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- 标签编辑器模态框 -->
    <Teleport to="body">
      <div
        v-if="showTagEditorModal"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm"
        @click.self="showTagEditorModal = false"
      >
        <div class="bg-gray-900 rounded-2xl w-full max-w-lg border border-gray-700 shadow-2xl">
          <div class="p-6 border-b border-gray-700 flex justify-between items-center">
            <h3 class="text-2xl font-bold text-white">
              编辑标签 - {{ editingTemplate?.name }}
            </h3>
            <button @click="showTagEditorModal = false" class="text-gray-400 hover:text-white transition-colors">
              <X class="w-6 h-6" />
            </button>
          </div>
          
          <div class="p-6">
            <p class="text-gray-400 mb-4">选择要分配给此模板的标签（可多选）：</p>
            
            <!-- 标签多选列表 -->
            <div class="space-y-2 max-h-96 overflow-y-auto mb-6">
              <label 
                v-for="tag in allTags" 
                :key="tag.id"
                class="flex items-center gap-3 p-3 bg-gray-800 rounded-lg border-2 transition-all cursor-pointer hover:bg-gray-750"
                :class="selectedTagIds.includes(tag.id) ? 'border-purple-500 bg-purple-500/10' : 'border-gray-700'"
              >
                <input 
                  type="checkbox"
                  :checked="selectedTagIds.includes(tag.id)"
                  @change="toggleTagSelection(tag.id)"
                  class="w-5 h-5 rounded border-gray-600 bg-gray-700 text-purple-600 focus:ring-purple-500 focus:ring-offset-gray-900"
                />
                <Tag class="w-5 h-5 text-purple-400" />
                <span class="text-white font-medium">{{ tag.name }}</span>
              </label>
              
              <div v-if="allTags.length === 0" class="text-center text-gray-500 py-8">
                暂无标签，请先在标签管理中创建标签
              </div>
            </div>

            <!-- 操作按钮 -->
            <div class="flex gap-3 justify-end">
              <button 
                @click="showTagEditorModal = false"
                class="px-6 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition-colors border border-gray-700"
              >
                取消
              </button>
              <button 
                @click="saveTemplateTags"
                class="px-6 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors"
              >
                保存
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- 另存为模态框 -->
    <Teleport to="body">
      <div
        v-if="showDuplicateModal"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm"
        @click.self="showDuplicateModal = false"
      >
        <div class="bg-gray-900 rounded-2xl w-full max-w-md border border-gray-700 shadow-2xl">
          <div class="p-6 border-b border-gray-700 flex justify-between items-center">
            <h3 class="text-2xl font-bold text-white">
              另存为新工作流
            </h3>
            <button @click="showDuplicateModal = false" class="text-gray-400 hover:text-white transition-colors">
              <X class="w-6 h-6" />
            </button>
          </div>
          
          <div class="p-6 space-y-4">
            <div class="space-y-2">
              <label class="block text-sm font-medium text-gray-300">
                原工作流名称
              </label>
              <input 
                type="text"
                :value="duplicatingTemplate?.name"
                disabled
                class="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-gray-500 cursor-not-allowed"
              />
            </div>

            <div class="space-y-2">
              <label class="block text-sm font-medium text-gray-300">
                新工作流名称 <span class="text-red-400">*</span>
              </label>
              <input 
                v-model="newWorkflowName"
                type="text"
                placeholder="请输入新的工作流名称"
                class="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500"
                @keyup.enter="confirmDuplicate"
              />
            </div>

            <div class="text-xs text-gray-500 bg-gray-800/50 p-3 rounded-lg">
              <p>💡 提示：将复制所有工作流配置、标签和设置</p>
            </div>

            <!-- 操作按钮 -->
            <div class="flex gap-3 justify-end pt-2">
              <button 
                @click="showDuplicateModal = false"
                class="px-6 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition-colors border border-gray-700"
              >
                取消
              </button>
              <button 
                @click="confirmDuplicate"
                :disabled="!newWorkflowName.trim()"
                class="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                确认复制
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>
  </MainLayout>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import MainLayout from '../../components/Layout/MainLayout.vue';
import { Plus, Edit, Trash2, Tag, X, Copy } from 'lucide-vue-next';
import apiClient from '../../api/client';
import { getTags, createTag, deleteTag, duplicateTemplate, type Tag as TagType } from '../../api';

const stats = ref<any>({});
const templates = ref<any[]>([]);
const showTagsModal = ref(false);
const allTags = ref<TagType[]>([]);
const newTagName = ref('');

// 标签编辑器状态
const showTagEditorModal = ref(false);
const editingTemplate = ref<any>(null);
const selectedTagIds = ref<string[]>([]);

// 另存为状态
const showDuplicateModal = ref(false);
const duplicatingTemplate = ref<any>(null);
const newWorkflowName = ref('');

// 处理资源 URL
const getAssetUrl = (path: string) => {
  if (!path) return '/placeholder-thumb.svg';
  if (path.startsWith('http') || path.startsWith('/')) {
    return path;
  }
  return '/' + path;
};

// 图片加载失败时显示占位图
const handleImageError = (e: Event) => {
  const img = e.target as HTMLImageElement;
  // 防止无限循环：如果已经是占位图了就不再替换
  if (img.src.includes('placeholder-thumb.svg')) {
    return;
  }
  img.src = '/placeholder-thumb.svg';
};

const fetchStats = async () => {
  try {
    const res = await apiClient.get('/admin/stats');
    stats.value = res;
  } catch (e) {
    console.error('Failed to fetch stats', e);
  }
};

const fetchTemplates = async () => {
  try {
    const res = await apiClient.get('/admin/templates?include_inactive=true');
    console.log('API Response:', res); // 调试日志
    templates.value = res.items || [];
    console.log('Templates loaded:', templates.value.length); // 调试日志
  } catch (e) {
    console.error('Failed to fetch templates', e);
  }
};

const fetchAllTags = async () => {
  try {
    const res = await getTags();
    allTags.value = res;
  } catch (e) {
    console.error('Failed to fetch tags', e);
  }
};

const createNewTag = async () => {
  const tagName = newTagName.value.trim();
  if (!tagName) return;
  
  try {
    await createTag({ name: tagName });
    newTagName.value = '';
    await fetchAllTags();
    alert(`标签 "${tagName}" 创建成功！`);
  } catch (e: any) {
    if (e.response?.status === 400) {
      alert('标签名称已存在！');
    } else {
      console.error('Failed to create tag', e);
      alert('创建标签失败');
    }
  }
};

const deleteSelectedTag = async (tagId: string) => {
  if (!confirm('确定要删除此标签吗？将会从所有模板中移除。')) return;
  
  try {
    await deleteTag(tagId);
    await fetchAllTags();
    await fetchTemplates(); // 重新加载模板以更新标签显示
    alert('标签已删除');
  } catch (e) {
    console.error('Failed to delete tag', e);
    alert('删除标签失败');
  }
};

const toggleStatus = async (template: any) => {
  try {
    await apiClient.post(`/admin/templates/${template.id}/toggle`);
    template.is_active = !template.is_active;
  } catch (e) {
    console.error('Failed to toggle status', e);
  }
};

const deleteTemplate = async (id: string) => {
  if (!confirm('确定要删除这个模板吗？')) return;
  try {
    await apiClient.delete(`/admin/templates/${id}`);
    fetchTemplates();
    fetchStats();
  } catch (e) {
    alert('删除失败，可能有关联任务');
  }
};

// 打开标签编辑器
const openTagEditor = (template: any) => {
  editingTemplate.value = template;
  selectedTagIds.value = template.tag_list?.map((t: any) => t.id) || [];
  showTagEditorModal.value = true;
};

// 切换标签选择
const toggleTagSelection = (tagId: string) => {
  const index = selectedTagIds.value.indexOf(tagId);
  if (index > -1) {
    selectedTagIds.value.splice(index, 1);
  } else {
    selectedTagIds.value.push(tagId);
  }
};

// 保存标签分配
const saveTemplateTags = async () => {
  if (!editingTemplate.value) return;
  
  try {
    await apiClient.put(`/admin/templates/${editingTemplate.value.id}`, {
      tag_ids: selectedTagIds.value
    });
    
    showTagEditorModal.value = false;
    await fetchTemplates(); // 重新加载模板列表
    alert('标签更新成功！');
  } catch (e) {
    console.error('Failed to update template tags', e);
    alert('更新标签失败');
  }
};

// 打开另存为模态框
const openDuplicateModal = (template: any) => {
  duplicatingTemplate.value = template;
  newWorkflowName.value = `${template.name} - 副本`;
  showDuplicateModal.value = true;
};

// 确认复制工作流
const confirmDuplicate = async () => {
  if (!duplicatingTemplate.value || !newWorkflowName.value.trim()) return;
  
  try {
    await duplicateTemplate(duplicatingTemplate.value.id, newWorkflowName.value.trim());
    
    showDuplicateModal.value = false;
    await fetchTemplates(); // 重新加载模板列表
    alert(`工作流 "${newWorkflowName.value}" 创建成功！`);
  } catch (e: any) {
    console.error('Failed to duplicate template', e);
    alert('复制工作流失败：' + (e.response?.data?.detail || e.message));
  }
};

onMounted(() => {
  fetchStats();
  fetchTemplates();
  fetchAllTags();
});
</script>
