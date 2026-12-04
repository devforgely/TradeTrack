import type { Component } from 'vue'
import {
  BookOpen,
  CalendarDays,
  ChartLine,
  Code2,
  Eclipse,
  LayoutGrid,
  List,
} from 'lucide-vue-next'

export interface AppPage {
  id: string
  label: string
  path: string
  title: string
  icon: Component
  component: () => Promise<unknown>
}

export const pages: AppPage[] = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    path: '/dashboard',
    title: 'Dashboard',
    icon: LayoutGrid,
    component: () => import('@/features/dashboard/DashboardView.vue'),
  },
  {
    id: 'daily',
    label: 'Daily Overview',
    path: '/daily',
    title: 'Daily Overview',
    icon: Eclipse,
    component: () => import('@/features/daily/DailyView.vue'),
  },
  {
    id: 'calendar',
    label: 'Calendar',
    path: '/calendar',
    title: 'Calendar',
    icon: CalendarDays,
    component: () => import('@/features/calendar/CalendarView.vue'),
  },
  {
    id: 'trades',
    label: 'Trades & Imports',
    path: '/trades',
    title: 'Trades & Imports',
    icon: List,
    component: () => import('@/features/trades/TradesView.vue'),
  },
  {
    id: 'journal',
    label: 'Daily Diary',
    path: '/journal',
    title: 'Daily Diary',
    icon: BookOpen,
    component: () => import('@/features/journal/JournalView.vue'),
  },
  {
    id: 'backtesting',
    label: 'Backtesting',
    path: '/backtesting',
    title: 'Backtesting',
    icon: ChartLine,
    component: () => import('@/features/backtest/BacktestingView.vue'),
  },
  {
    id: 'algorithms',
    label: 'Visual Scripting',
    path: '/algorithms',
    title: 'Visual Scripting',
    icon: Code2,
    component: () => import('@/features/algorithms/AlgorithmsView.vue'),
  },
]
