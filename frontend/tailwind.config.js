/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  darkMode: 'class', // 启用深色模式
  theme: {
    extend: {
      colors: {
        'brand-primary': '#FF0050', // 抖音红
        'brand-secondary': '#00F2EA', // 抖音蓝
      },
    },
  },
  plugins: [],
}
