import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { CatFace } from './CatFace.tsx'

test.each([['face', CatFace]])('screen readers skip the %s', (_, Cat) => {
  const { container } = render(<Cat className="size" />)

  const drawing = container.querySelector('svg')
  expect(drawing).toHaveAttribute('aria-hidden', 'true')
  expect(drawing).toHaveClass('size')
})
