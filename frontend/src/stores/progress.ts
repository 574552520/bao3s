import { defineStore } from 'pinia';
import { ref } from 'vue';

export const useProgressStore = defineStore('progress', () => {
  const tasks = ref<Record<string, any>>({});
  const socket = ref<WebSocket | null>(null);
  const isConnected = ref(false);

  // 连接 WebSocket
  const connect = (taskId?: string) => {
    if (socket.value) {
      socket.value.close();
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host; // 使用当前 host，以便通过代理
    const url = taskId 
      ? `${protocol}//${host}/ws/progress/${taskId}`
      : `${protocol}//${host}/ws/progress`;

    console.log('Connecting to WebSocket:', url);
    socket.value = new WebSocket(url);

    socket.value.onopen = () => {
      console.log('WebSocket connected');
      isConnected.value = true;
    };

    socket.value.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.task_id) {
          tasks.value[data.task_id] = { ...tasks.value[data.task_id], ...data };
        }
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e);
      }
    };

    socket.value.onclose = () => {
      console.log('WebSocket disconnected');
      isConnected.value = false;
    };

    socket.value.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  };

  const disconnect = () => {
    if (socket.value) {
      socket.value.close();
      socket.value = null;
      isConnected.value = false;
    }
  };

  return {
    tasks,
    isConnected,
    connect,
    disconnect,
  };
});
