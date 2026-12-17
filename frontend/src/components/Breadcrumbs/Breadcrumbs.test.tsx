import { render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'

import { Breadcrumbs } from './Breadcrumbs'

test('ホームから順にリンクを並べる', () => {
  render(
    <MemoryRouter>
      <Breadcrumbs
        items={[
          { label: '線形代数学', to: '/subjects/1' },
          { label: '行列', to: '/units/2' },
        ]}
      />
    </MemoryRouter>,
  )

  const links = within(screen.getByRole('navigation', { name: 'パンくず' })).getAllByRole('link')
  expect(links.map((a) => [a.textContent, a.getAttribute('href')])).toEqual([
    ['ホーム', '/'],
    ['線形代数学', '/subjects/1'],
    ['行列', '/units/2'],
  ])
})
