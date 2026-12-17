import { render, screen } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'

import { routes } from '../../../app/routes'

test('ホームにアプリ名が出る', () => {
  const router = createMemoryRouter(routes, { initialEntries: ['/'] })
  render(<RouterProvider router={router} />)

  expect(screen.getByRole('heading', { name: 'tangen' })).toBeInTheDocument()
})
