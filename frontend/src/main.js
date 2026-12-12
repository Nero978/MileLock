import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import 'tdesign-vue-next/es/style/index.css'
import App from './App.vue'
import HomeView from './HomeView.vue'
import StatusView from './StatusView.vue'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: HomeView },
    { path: '/status', component: StatusView },
  ],
})

createApp(App).use(router).mount('#app')
