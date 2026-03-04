import axios from 'axios';

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 30000,
  // 不要设置默认 Content-Type，让 axios 根据数据类型自动设置
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    // 如果发送的是 FormData，删除 Content-Type 让浏览器自动添加
    if (config.data instanceof FormData) {
      delete config.headers['Content-Type'];
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    // 统一错误处理
    console.error('API Error:', error.response?.data?.detail || error.message);
    return Promise.reject(error);
  }
);

export default apiClient;
