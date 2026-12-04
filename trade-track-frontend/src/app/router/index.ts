import { createRouter, createWebHistory } from 'vue-router'
import { pages } from '@/app/pages'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      redirect: '/dashboard',
    },
    ...pages.map((page) => ({
      path: page.path,
      name: page.id,
      component: page.component,
      meta: { title: page.title },
    })),
  ],
})

export default router
