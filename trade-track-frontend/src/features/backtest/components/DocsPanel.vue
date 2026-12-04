<script setup lang="ts">
import { Button } from '@/components/ui/button'
import type { StrategyCatalog } from '@/features/backtest/types'

defineProps<{
  catalog: StrategyCatalog | null
}>()

const emit = defineEmits<{
  close: []
}>()
</script>

<template>
  <div class="fixed inset-0 z-40 bg-black/40" @click="emit('close')">
    <aside
      class="absolute inset-y-0 right-0 flex w-full max-w-md flex-col overflow-y-auto border-l bg-card p-6 text-card-foreground shadow-xl"
      @click.stop
    >
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-semibold">Docs</h2>
        <Button type="button" variant="outline" size="sm" @click="emit('close')">Close</Button>
      </div>
      <p v-if="!catalog" class="mt-6 text-sm text-muted-foreground">Docs are unavailable until the API responds.</p>
      <div v-else class="mt-6 flex flex-col gap-6 text-sm">
        <section>
          <h3 class="font-medium">Syntax</h3>
          <pre class="mt-2 overflow-auto rounded-lg bg-muted p-3 text-xs leading-5">{{ catalog.syntax }}</pre>
        </section>
        <section v-for="group in catalog.groups" :key="group">
          <h3 class="font-medium">{{ group }}</h3>
          <div
            v-for="fn in catalog.functions.filter((item) => item.group === group)"
            :key="fn.name"
            class="mt-3"
          >
            <p class="font-mono text-xs">{{ fn.signature }}</p>
            <p class="text-muted-foreground">{{ fn.description }}</p>
            <p class="mt-1 leading-5">{{ fn.detail }}</p>
          </div>
        </section>
        <section>
          <h3 class="font-medium">Actions</h3>
          <div v-for="action in catalog.actions" :key="action.name" class="mt-3">
            <p class="font-mono text-xs">{{ action.name }}</p>
            <p class="leading-5">{{ action.detail }}</p>
          </div>
        </section>
        <section v-for="concept in catalog.concepts" :key="concept.title">
          <h3 class="font-medium">{{ concept.title }}</h3>
          <p class="mt-1 leading-5">{{ concept.body }}</p>
        </section>
      </div>
    </aside>
  </div>
</template>
