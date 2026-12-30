import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { CatFace } from './CatFace.tsx'
import { NappingCat } from './NappingCat.tsx'
import { StretchingCat } from './StretchingCat.tsx'

test.each([
  ['face', CatFace],
  ['napping cat', NappingCat],
  ['stretching cat', StretchingCat],
])('screen readers skip the %s', (_, Cat) => {
  const { container } = render(<Cat className="size" />)

  const drawing = container.querySelector('svg')
  expect(drawing).toHaveAttribute('aria-hidden', 'true')
  expect(drawing).toHaveClass('size')
})
