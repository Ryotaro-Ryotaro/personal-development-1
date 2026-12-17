import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { testTopic } from '../../../test/server'
import { CheckQuestions } from './CheckQuestions'

test('答えは最初は閉じていて、押すとその問題のすぐ下に開き、もう一度で閉じる', async () => {
  render(<CheckQuestions questions={testTopic.questions} />)

  const items = within(screen.getByRole('region', { name: '確認問題' })).getAllByRole('listitem')
  expect(items).toHaveLength(2)
  const first = within(items[0])
  const button = first.getByRole('button', { name: /答えを見る/ })
  const answer = document.getElementById(button.getAttribute('aria-controls')!)!
  expect(answer).not.toBeVisible()

  await userEvent.click(button)
  expect(button).toHaveAttribute('aria-expanded', 'true')
  expect(button).toHaveTextContent('答えを閉じる')
  expect(answer).toBeVisible()
  expect(items[0]).toContainElement(answer)
  // ほかの問題の答えは閉じたまま
  expect(within(items[1]).getByRole('button')).toHaveAttribute('aria-expanded', 'false')

  await userEvent.click(button)
  expect(answer).not.toBeVisible()
})

test('問題と答えの数式を表示する', () => {
  const { container } = render(<CheckQuestions questions={testTopic.questions} />)

  expect(container.querySelectorAll('.katex').length).toBeGreaterThanOrEqual(4)
})

test('確認問題がなければ何も出さない', () => {
  const { container } = render(<CheckQuestions questions={[]} />)

  expect(container).toBeEmptyDOMElement()
})
