import apiClient from './client';

// 导出 apiClient 供其他组件直接使用
export { apiClient };

// 类型定义
export interface Template {
  id: string;
  name: string;
  description?: string;
  thumbnail?: string;
  preview_video?: string;
  template_type: 'first_frame' | 'first_last_frame';
  use_count: number;
  [key: string]: any;
}

export interface Task {
  id: string;
  template_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  current_step?: string;
  input_image: string;
  generated_image?: string;
  output_video?: string;
  error_message?: string;
  created_at: string;
}

// 模板相关 API
export const getTemplates = (params?: any) => {
  return apiClient.get('/templates', { params });
};

export const getTemplate = (id: string) => {
  return apiClient.get(`/templates/${id}`);
};

export const createTemplate = (data: any) => {
  return apiClient.post('/admin/templates', data);
};

export const updateTemplate = (id: string, data: any) => {
  return apiClient.put(`/admin/templates/${id}`, data);
};

// 另存为工作流（复制模板）
export const duplicateTemplate = (id: string, newName: string) => {
  return apiClient.post(`/admin/templates/${id}/duplicate?new_name=${encodeURIComponent(newName)}`);
};

export const uploadTemplateAssets = (id: string, formData: FormData) => {
  return apiClient.post(`/admin/templates/${id}/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

export const uploadFile = (file: File) => {
  const formData = new FormData();
  formData.append('file', file);
  return apiClient.post('/admin/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// 上传 base64 图片
export const uploadBase64Image = (imageData: string) => {
  console.log('[API] uploadBase64Image 调用，数据大小:', Math.round(imageData.length / 1024), 'KB');
  
  const formData = new FormData();
  formData.append('image_data', imageData);
  
  return apiClient.post('/tasks/upload-base64-image', formData, {
    timeout: 120000,  // 120秒超时，给大图片更多时间
    maxContentLength: 50 * 1024 * 1024,  // 最大 50MB
    maxBodyLength: 50 * 1024 * 1024
  });
};

// 下载外部 URL 并保存到本地
export const downloadExternalUrl = (url: string, fileType: 'image' | 'video') => {
  console.log('[API] downloadExternalUrl 调用:', url.substring(0, 100), '...');
  
  const formData = new FormData();
  formData.append('url', url);
  formData.append('file_type', fileType);
  
  return apiClient.post('/tasks/download-external-url', formData, {
    timeout: 180000,  // 180秒超时，视频文件可能很大
    maxContentLength: 500 * 1024 * 1024,  // 最大 500MB
    maxBodyLength: 500 * 1024 * 1024
  });
};

// 任务相关 API
export const createTask = (templateId: string, imageFile: File, userInputs?: Record<string, any>) => {
  const formData = new FormData();
  formData.append('template_id', templateId);
  formData.append('product_image', imageFile);
  
  // 如果有用户输入，添加到 FormData
  if (userInputs) {
    formData.append('user_inputs', JSON.stringify(userInputs));
  }
  
  return apiClient.post('/tasks', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// 创建前端工作流任务（先创建记录）
export const createFrontendTask = (data: {
  template_id: string;
  user_inputs?: Record<string, any>;
}) => {
  console.log('[API] createFrontendTask 参数:', data);
  
  const formData = new FormData();
  formData.append('template_id', data.template_id);
  
  if (data.user_inputs && Object.keys(data.user_inputs).length > 0) {
    const userInputsJson = JSON.stringify(data.user_inputs);
    console.log('[API] user_inputs JSON:', userInputsJson);
    formData.append('user_inputs', userInputsJson);
  } else {
    console.log('[API] 没有 user_inputs，不添加该字段');
  }
  
  console.log('[API] FormData 字段:', Array.from(formData.keys()));
  
  // 不要手动设置 Content-Type，让浏览器自动添加 boundary
  return apiClient.post('/tasks/create-frontend-task', formData);
};

// 更新任务结果（执行完成后更新）
export const updateTaskResult = (taskId: string, data: {
  output_url: string;
  output_type: 'image' | 'video';
}) => {
  const formData = new FormData();
  formData.append('output_url', data.output_url);
  formData.append('output_type', data.output_type);
  
  return apiClient.put(`/tasks/${taskId}/result`, formData);
};

// 保存前端生成的结果到"我的作品" - 简化版
export const saveGeneratedTask = (data: {
  template_id: string;
  output_url: string;
  output_type: 'image' | 'video';
  user_inputs?: Record<string, any>;
}) => {
  console.log('[API] saveGeneratedTask 发送数据:', data);
  
  const formData = new FormData();
  formData.append('template_id', data.template_id);
  formData.append('output_url', data.output_url);
  formData.append('output_type', data.output_type);
  
  if (data.user_inputs) {
    formData.append('user_inputs', JSON.stringify(data.user_inputs));
  }
  
  return apiClient.post('/tasks/save-generated', formData, {
    timeout: 30000  // 30秒足够了
  });
};

export const getTask = (id: string) => {
  return apiClient.get(`/tasks/${id}`);
};

export const getTasks = (params?: any) => {
  return apiClient.get('/tasks', { params });
};

export const deleteTask = (id: string) => {
  return apiClient.delete(`/tasks/${id}`);
};

export const retryDownloadVideo = (taskId: string) => {
  return apiClient.post(`/tasks/${taskId}/retry-download`);
};

// 标签相关 API
export interface Tag {
  id: string;
  name: string;
  color?: string;
  created_at: string;
  updated_at: string;
}

export const getTags = () => {
  return apiClient.get<Tag[]>('/admin/tags');
};

export const createTag = (data: { name: string; color?: string }) => {
  return apiClient.post<Tag>('/admin/tags', data);
};

export const updateTag = (id: string, data: { name?: string; color?: string }) => {
  return apiClient.put<Tag>(`/admin/tags/${id}`, data);
};

export const deleteTag = (id: string) => {
  return apiClient.delete(`/admin/tags/${id}`);
};
