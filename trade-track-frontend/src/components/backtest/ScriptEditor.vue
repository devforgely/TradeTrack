<script setup lang="ts">
import { basicSetup } from 'codemirror'
import { StreamLanguage, syntaxHighlighting, HighlightStyle } from '@codemirror/language'
import { Compartment, EditorState } from '@codemirror/state'
import { EditorView } from '@codemirror/view'
import { tags } from '@lezer/highlight'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps<{
  modelValue: string
  names: string[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const host = ref<HTMLElement | null>(null)
const language = new Compartment()
let view: EditorView | undefined

const highlight = HighlightStyle.define([
  { tag: tags.comment, color: '#737373' },
  { tag: tags.keyword, color: '#f59e0b' },
  { tag: tags.atom, color: '#34d399' },
  { tag: tags.number, color: '#7dd3fc' },
  { tag: tags.variableName, color: '#c4b5fd' },
])

function strategyLanguage(names: string[]) {
  const known = new Set(names.map((name) => name.toUpperCase()))
  const keywords = new Set(['IF', 'THEN', 'ELSE', 'AND', 'OR', 'STOPLOSS', 'TAKEPROFIT'])
  const actions = new Set(['BUY', 'SELL', 'SHORT', 'COVER'])
  return StreamLanguage.define({
    token(stream) {
      if (stream.eatSpace()) return null
      if (stream.match('#')) {
        stream.skipToEnd()
        return 'comment'
      }
      if (stream.match(/^[A-Za-z_][A-Za-z0-9_]*/)) {
        const word = stream.current().toUpperCase()
        if (keywords.has(word)) return 'keyword'
        if (actions.has(word)) return 'atom'
        if (known.has(word)) return 'variableName'
        return null
      }
      if (stream.match(/^[0-9]+(\.[0-9]+)?%?/)) return 'number'
      stream.next()
      return null
    },
  })
}

onMounted(() => {
  if (!host.value) return
  view = new EditorView({
    parent: host.value,
    state: EditorState.create({
      doc: props.modelValue,
      extensions: [
        basicSetup,
        syntaxHighlighting(highlight),
        language.of(strategyLanguage(props.names)),
        EditorView.theme({
          '&': { backgroundColor: 'transparent', color: 'var(--foreground)', fontSize: '13px' },
          '.cm-scroller': { fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace' },
          '.cm-gutters': { backgroundColor: 'transparent', border: 'none', color: '#737373' },
          '.cm-activeLine': { backgroundColor: 'transparent' },
          '.cm-activeLineGutter': { backgroundColor: 'transparent' },
        }),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) emit('update:modelValue', update.state.doc.toString())
        }),
      ],
    }),
  })
})

watch(
  () => props.modelValue,
  (value) => {
    if (!view || value === view.state.doc.toString()) return
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } })
  },
)

watch(
  () => props.names,
  (names) => {
    view?.dispatch({ effects: language.reconfigure(strategyLanguage(names)) })
  },
)

onBeforeUnmount(() => view?.destroy())
</script>

<template>
  <div ref="host" class="max-h-80 overflow-auto" />
</template>
