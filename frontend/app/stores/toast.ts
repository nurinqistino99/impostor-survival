import { defineStore } from 'pinia'

export interface Toast {
  id: number
  kind: 'success' | 'error' | 'info'
  text: string
}

let nextId = 1

export const useToastStore = defineStore('toast', {
  state: () => ({ items: [] as Toast[] }),
  actions: {
    push(kind: Toast['kind'], text: string, ms = 3800) {
      const id = nextId++
      this.items.push({ id, kind, text })
      setTimeout(() => this.dismiss(id), ms)
    },
    success(text: string) {
      this.push('success', text)
    },
    error(text: string) {
      this.push('error', text, 5200)
    },
    info(text: string) {
      this.push('info', text)
    },
    dismiss(id: number) {
      this.items = this.items.filter((t) => t.id !== id)
    },
  },
})
