export type JournalMood = 'good' | 'bad' | 'neutral'

export interface JournalDay {
  date: string
  dateFormatted: string
  mood: JournalMood
  tradeCount: number
  pnl: number
  excerpt: string
}
