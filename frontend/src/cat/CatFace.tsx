import { dark, ginger, innerEar, olive, shade } from './colours.ts'
import { Drawing, Fur } from './parts.tsx'

const headShape =
  'M43 58C41 49 42 42 44 36L40 12Q41 5 47 9L66 25Q78 21 90 25L109 7Q115 4 115 11L112 37C115 45 116 54 113 64C108 79 94 87 78 87C62 87 47 77 43 58Z'

/** The face of the cat. `public/favicon.svg` is the same drawing. */
export function CatFace({ className }: { className?: string }) {
  return (
    <Drawing viewBox="28 -4 100 100" className={className}>
      <Fur name="head" shape={headShape}>
        <path
          d="M36 70V0H50L68 25C76 36 72 46 70 54C66 66 52 72 36 70Z"
          fill={dark}
        />
        <path
          d="M88 26L106 0H122V68C108 72 95 66 91 55C87 46 84 36 88 26Z"
          fill={ginger}
        />
        <path
          d="M58 84C72 88 90 86 110 70L108 92H58Z"
          fill={shade}
          opacity="0.6"
        />
      </Fur>
      <path d="M47 32L45 15L58 27Q51 28 47 32Z" fill={innerEar} />
      <path d="M109 33L110 14L97 27Q104 28 109 33Z" fill={innerEar} />
      <path d="M50 57C52 46 63 44 70 55C66 64 54 65 50 57Z" fill={olive} />
      <path d="M106 57C104 46 93 44 86 55C90 64 102 65 106 57Z" fill={olive} />
      <path d="M106 57C104 46 93 44 86 55" stroke={dark} strokeWidth="2.2" />
      <ellipse cx="60" cy="54.5" rx="3.6" ry="6.4" fill="#2f2927" />
      <ellipse cx="96" cy="54.5" rx="3.6" ry="6.4" fill="#2f2927" />
      <circle cx="61.5" cy="51.5" r="1.4" fill="#ffffff" />
      <circle cx="97.5" cy="51.5" r="1.4" fill="#ffffff" />
      <path d="M74.5 66h7q-1 4-3.5 4.5q-2.5-.5-3.5-4.5Z" fill={innerEar} />
      <path
        d="M78 71v3q-3 4-6 1M78 74q3 4 6 1"
        stroke={dark}
        strokeWidth="1.5"
      />
      <path
        d="M58 68Q44 66 31 69M58 72Q45 73 34 79M98 68Q112 66 125 69M98 72Q111 73 122 79"
        stroke={dark}
        strokeWidth="1.1"
      />
    </Drawing>
  )
}
