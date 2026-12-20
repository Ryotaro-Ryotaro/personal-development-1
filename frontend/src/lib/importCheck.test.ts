import { checkDump, type Dump } from './importCheck'

function dumpOf(body: string, line = 10): Dump {
  return {
    topics: [
      {
        unit: 1,
        unit_title: '方程式の基本',
        order: 2,
        title: '二次方程式',
        texts: [
          { where: 'タイトル', line: 5, text: '二次方程式' },
          { where: '本文', line, text: body },
        ],
      },
    ],
    warnings: [],
  }
}

test('正しい数式なら、エラーも注意もない', () => {
  expect(checkDump(dumpOf('解は $x = \\frac{1}{2}$ である。\n\n$$\nx^2 = 4\n$$'))).toEqual({
    errors: [],
    notes: [],
  })
})

test('数式のエラーを、ファイルの行番号と場所つきで返す', () => {
  const { errors } = checkDump(dumpOf('一行目\n\n三行目の $\\fraq{1}{2}$', 10))

  expect(errors).toHaveLength(1)
  expect(errors[0]).toMatchObject({
    line: 12,
    where: '単元 1・テーマ 2「二次方程式」の本文',
    expression: '\\fraq{1}{2}',
  })
  expect(errors[0].message).toContain('\\fraq')
})

test('# や #### の見出しと HTML のタグは注意として返す', () => {
  const { errors, notes } = checkDump(dumpOf('# 大見出し\n\n#### 小さすぎる\n\n<br>', 20))

  expect(errors).toEqual([])
  expect(notes.map((n) => n.line)).toEqual([20, 22, 24])
})
