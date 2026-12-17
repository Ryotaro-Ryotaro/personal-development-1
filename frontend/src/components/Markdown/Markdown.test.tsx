import { render } from '@testing-library/react'

import { Providers } from '../../app/providers'
import { mockApi } from '../../test/server'
import { Markdown } from './Markdown'

function html(markdown: string) {
  return render(
    <Providers>
      <Markdown source={markdown} />
    </Providers>,
  ).container
}

test('見出し・リスト・表・太字を表示する', () => {
  const container = html('## 考え方\n\n- **大事**\n- 次\n\n| 式 | 解 |\n| :-- | :-- |\n| a | b |')

  expect(container.querySelector('h2')).toHaveTextContent('考え方')
  expect(container.querySelectorAll('li')).toHaveLength(2)
  expect(container.querySelector('strong')).toHaveTextContent('大事')
  expect(container.querySelector('table td')).toHaveTextContent('a')
})

test('文中の数式と別の行の数式を KaTeX で表示する', () => {
  const container = html('文中の $ax + b = 0$ と\n\n$$\nx = -\\frac{b}{a}\n$$\n')

  expect(container.querySelector('.katex')).not.toBeNull()
  expect(container.querySelector('.katex-display')).not.toBeNull()
  expect(container.querySelector('.katex-display .mfrac')).not.toBeNull()
})

test('行列と単位も表示できる', () => {
  const container = html(
    '$$\n\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}\n$$\n\n$10\\,\\mathrm{k\\Omega}$',
  )

  expect(container.querySelectorAll('.katex')).toHaveLength(2)
  expect(container.querySelector('.katex-error')).toBeNull()
})

test('\\$ はドル記号そのものになり、数式にならない', () => {
  const container = html('値段は \\$5 です')

  expect(container).toHaveTextContent('値段は $5 です')
  expect(container.querySelector('.katex')).toBeNull()
})

test('壊れた数式があっても画面全体は壊れない', () => {
  const container = html('前 $\\fracc{1}{2}$ 後')

  expect(container).toHaveTextContent('前')
  expect(container).toHaveTextContent('後')
  // 間違えた命令は、エラーの印として命令の文字のまま出る
  expect(container.querySelector('.katex')).toHaveTextContent('\\fracc')
})

test('危険な HTML とリンクを取り除く', () => {
  const container = html(
    '<script>alert(1)</script>\n\n<img src="x" onerror="alert(1)">\n\n[link](javascript:alert(1))\n\n<a href="#" onclick="alert(1)">a</a>',
  )

  expect(container.querySelector('script')).toBeNull()
  expect(container.querySelector('[onerror]')).toBeNull()
  expect(container.querySelector('[onclick]')).toBeNull()
  expect(container.querySelector('a[href^="javascript"]')).toBeNull()
})

test('図は image:番号 だけを出し、外の画像は読み込まない', () => {
  mockApi({})
  const container = html('![グラフ](image:12)\n\n![外](https://example.com/x.png)')

  expect(container.querySelector('[role="img"]')).toHaveAttribute('aria-label', 'グラフ')
  expect(container.querySelector('img[src^="https"]')).toBeNull()
})
