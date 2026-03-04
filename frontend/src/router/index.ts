import { createRouter, createWebHistory } from 'vue-router';
import Home from '../views/Home.vue';
import Create from '../views/Create.vue';
import History from '../views/History.vue';
import AdminDashboard from '../views/Admin/Dashboard.vue';
import TemplateForm from '../views/Admin/TemplateForm.vue';

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home,
  },
  {
    path: '/create',
    name: 'Create',
    component: Create,
  },
  {
    path: '/tasks',
    name: 'History',
    component: History,
  },
  {
    path: '/admin',
    name: 'AdminDashboard',
    component: AdminDashboard,
  },
  {
    path: '/admin/templates/new',
    name: 'NewTemplate',
    component: TemplateForm,
  },
  {
    path: '/admin/templates/:id',
    name: 'EditTemplate',
    component: TemplateForm,
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
