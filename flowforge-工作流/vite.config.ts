import path from 'path';
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
    const env = loadEnv(mode, '.', '');
    return {
      base: mode === 'production' ? '/flowforge/' : '/', // 生产模式使用绝对路径
      server: {
        port: 3000,
        host: '0.0.0.0',
        proxy: {
          // 代理 API 请求到后端
          '/api': {
            target: 'http://localhost:8000',
            changeOrigin: true,
          },
          // 代理静态资源（视频、图片等）到后端
          '/storage': {
            target: 'http://localhost:8000',
            changeOrigin: true,
          },
        },
      },
      plugins: [react()],
      define: {
        'process.env.API_KEY': JSON.stringify(env.GEMINI_API_KEY),
        'process.env.GEMINI_API_KEY': JSON.stringify(env.GEMINI_API_KEY)
      },
      resolve: {
        alias: {
          '@': path.resolve(__dirname, '.'),
        }
      }
    };
});
