import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { CatFace } from './CatFace.tsx'
import { StretchingCat } from './StretchingCat.tsx'

test.each([
  ['face', CatFace],
  ['stretching cat', StretchingCat],
])('screen readers skip the %s', (_, Cat) => {
  const { container } = render(<Cat className="size" />)

  const drawing = container.querySelector('svg')
  expect(drawing).toHaveAttribute('aria-hidden', 'true')
  expect(drawing).toHaveClass('size')
})
