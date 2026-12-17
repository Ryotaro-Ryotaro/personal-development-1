import { formatDate, formatDateTime } from './date'

test('UTC の日時を日本時間で出す（日付が変わる時刻でも）', () => {
  expect(formatDateTime('2026-12-16T15:30:00Z')).toBe('2026/12/17 00:30')
  expect(formatDate('2026-12-16T15:30:00Z')).toBe('2026/12/17')
  expect(formatDate(null)).toBe('')
})
