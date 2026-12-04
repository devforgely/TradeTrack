<script setup lang="ts">
import { computed, ref } from 'vue'
import { Button } from '@/components/ui/button'
import type { StrategyPreset } from '@/features/backtest/types'

const props = defineProps<{
  presets: StrategyPreset[]
  categories: string[]
}>()

const emit = defineEmits<{
  select: [preset: StrategyPreset]
}>()

const open = ref(false)
const category = ref('All')

const visible = computed(() => {
  if (category.value === 'All') return props.presets
  return props.presets.filter((preset) => preset.category === category.value)
})

function choose(preset: StrategyPreset) {
  emit('select', preset)
  open.value = false
}
</script>

<template>
  <div class="relative">
    <Button type="button" variant="outline" size="sm" @click="open = !open">Presets</Button>
    <div
      v-if="open"
      class="absolute right-0 z-30 mt-2 w-80 rounded-xl border bg-popover p-3 text-popover-foreground shadow-lg"
    >
      <div class="flex flex-wrap gap-1">
        <button
          type="button"
          class="rounded-md px-2 py-1 text-xs"
          :class="category === 'All' ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'"
          @click="category = 'All'"
        >
          All
        </button>
        <button
          v-for="name in categories"
          :key="name"
          type="button"
          class="rounded-md px-2 py-1 text-xs"
          :class="category === name ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'"
          @click="category = name"
        >
          {{ name }}
        </button>
      </div>
      <div class="mt-3 flex max-h-72 flex-col gap-1 overflow-auto">
        <button
          v-for="preset in visible"
          :key="preset.id"
          type="button"
          class="rounded-lg px-2 py-2 text-left hover:bg-accent"
          @click="choose(preset)"
        >
          <span class="block text-sm font-medium">{{ preset.name }}</span>
          <span class="block text-xs text-muted-foreground">{{ preset.description }}</span>
        </button>
        <p v-if="visible.length === 0" class="px-2 py-3 text-xs text-muted-foreground">No presets in this category.</p>
      </div>
    </div>
  </div>
</template>
