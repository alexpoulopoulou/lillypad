import { useEffect } from 'react'

/** Sets the text of the browser tab. */
export function usePageTitle(title: string) {
  useEffect(() => {
    document.title = `${title} · Lillypad`
  }, [title])
}
