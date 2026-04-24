import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/',
    redirect: '/memo'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue')
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue')
  },
  {
    path: '/memo',
    name: 'Memo',
    component: () => import('@/views/Memo.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/gantt',
    name: 'Gantt',
    component: () => import('@/views/Gantt.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/task-square',
    name: 'TaskSquare',
    component: () => import('@/views/TaskSquare.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/admin',
    name: 'AdminPanel',
    component: () => import('@/views/AdminPanel.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(process.env.BASE_URL),
  routes
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  const token = localStorage.getItem('token')
  const userStr = localStorage.getItem('user')
  const user = userStr ? JSON.parse(userStr) : null
  
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.meta.requiresAdmin && (!user || !user.is_admin)) {
    next('/memo')
  } else if ((to.path === '/login' || to.path === '/register') && token) {
    next('/memo')
  } else {
    next()
  }
})

export default router
