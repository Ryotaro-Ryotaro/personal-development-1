import { findMathErrors } from './math'

test('正しい数式ならエラーはない', () => {
  const text = '文中の $ax + b = 0$ と\n\n$$\nx = -\\frac{b}{a}\n$$\n\n$\\text{答え} = 2$'

  expect(findMathErrors(text, '本文')).toEqual([])
})

test('知らない命令を、場所と行と一緒に返す', () => {
  const text = '一行目\n\n二行目 $\\fracc{1}{2}$ です'

  const errors = findMathErrors(text, '本文')

  expect(errors).toHaveLength(1)
  expect(errors[0]).toMatchObject({ where: '本文', line: 3, expression: '\\fracc{1}{2}' })
  // 命令の名前だけを出し、KaTeX の説明の後ろの式（下線の記号つき）は出さない
  expect(errors[0].message).toBe('知らない命令です（\\fracc）')
})

test('閉じ忘れの括弧や環境もエラーにし、分かる言葉で説明する', () => {
  const brace = findMathErrors('$\\frac{1}{2$', '本文')
  const env = findMathErrors('$$\n\\begin{pmatrix} a \\end{bmatrix}\n$$', '本文')

  expect(brace).toHaveLength(1)
  expect(brace[0].message).toContain('括弧')
  expect(env).toHaveLength(1)
  expect(env[0].message).toContain('\\begin と \\end')
  for (const error of [...brace, ...env]) expect(error.message).not.toMatch(/\u0332|position/)
})

test('^ や _ の後ろが空なら、そう説明する', () => {
  expect(findMathErrors('$x^$', '本文')[0].message).toBe(
    '「^」の後ろに中身がありません（例: x^{2}）',
  )
})

test('数式の中の全角の文字はエラーにする', () => {
  const errors = findMathErrors('$x ＝ 1$ と $y = あ$', '問 1 の問題')

  expect(errors).toHaveLength(2)
  expect(errors[0].message).toContain('全角')
  expect(errors[0].where).toBe('問 1 の問題')
})

test('\\$ は数式ではないので検査しない', () => {
  expect(findMathErrors('値段は \\$5 です', '本文')).toEqual([])
})
