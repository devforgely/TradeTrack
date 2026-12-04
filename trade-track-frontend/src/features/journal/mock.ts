import type { JournalDay } from '@/features/journal/types'

export const MOCK_JOURNAL_DAYS: JournalDay[] = [
  {
    date: '2023-10-06',
    dateFormatted: 'Friday, Oct 06',
    mood: 'good',
    tradeCount: 3,
    pnl: 228.26,
    excerpt:
      'Followed my plan perfectly today. Waited for the BTC breakout confirmation.',
  },
  {
    date: '2023-10-05',
    dateFormatted: 'Thursday, Oct 05',
    mood: 'neutral',
    tradeCount: 1,
    pnl: 68.73,
    excerpt: 'Quiet day, took one solid setup on SOL but missed another entry.',
  },
  {
    date: '2023-10-04',
    dateFormatted: 'Wednesday, Oct 04',
    mood: 'bad',
    tradeCount: 4,
    pnl: -145.5,
    excerpt:
      'Terrible psychology. Revenge traded ETH after a small initial loss.',
  },
]
