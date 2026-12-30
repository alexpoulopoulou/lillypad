import { type RefObject, useEffect } from 'react'

/**
 * Calls a function when a press starts outside an element. On a touch screen, it
 * is the only sign that somebody is done with what they tapped.
 */
export function useOutsidePress(
  element: RefObject<Element | null>,
  isOpen: boolean,
  close: () => void,
) {
  useEffect(() => {
    if (!isOpen) return
    const check = ({ target }: PointerEvent) => {
      if (!element.current?.contains(target as Node)) close()
    }
    document.addEventListener('pointerdown', check)
    return () => document.removeEventListener('pointerdown', check)
  }, [element, isOpen, close])
}
