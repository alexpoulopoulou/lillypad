import { type RefObject, useEffect, useState } from 'react'

/** The width of an element, which changes with the window. */
export function useWidth(element: RefObject<HTMLElement | null>): number {
  const [width, setWidth] = useState(480)

  useEffect(() => {
    if (!element.current) return
    const observer = new ResizeObserver(([entry]) =>
      setWidth(entry.contentRect.width),
    )
    observer.observe(element.current)
    return () => observer.disconnect()
  }, [element])

  return width
}
