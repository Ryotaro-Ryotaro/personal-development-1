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
  expect(errors[0].message).toContain('知らない命令')
})

test('閉じ忘れの括弧や環境もエラーにする', () => {
  expect(findMathErrors('$\\frac{1}{2$', '本文')).toHaveLength(1)
  expect(findMathErrors('$$\n\\begin{pmatrix} a \\end{bmatrix}\n$$', '本文')).toHaveLength(1)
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
