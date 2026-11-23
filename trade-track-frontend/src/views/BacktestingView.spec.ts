import { mount, flushPromises } from '@vue/test-utils'
import { createRouter, createWebHistory } from 'vue-router'
import { describe, expect, it } from 'vitest'
import BacktestingView from '@/views/BacktestingView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [{ path: '/backtesting', name: 'backtesting', component: BacktestingView }],
})

describe('BacktestingView', () => {
  it('renders the backtesting placeholder', async () => {
    await router.push('/backtesting')
    await router.isReady()

    const wrapper = mount(BacktestingView, {
      global: {
        plugins: [router],
      },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('Backtesting')
    expect(wrapper.text()).toContain('Strategy Backtesting')
    expect(wrapper.text()).toContain('Run Backtest')
  })
})
