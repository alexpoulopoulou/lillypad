import { dark, ginger, innerEar } from './colours.ts'
import { Fur } from './parts.tsx'

/** The head from the side, facing left with its eye closed, centred on 0, 0. */
export function SideHead({ licking = false }: { licking?: boolean }) {
  return (
    <>
      <path d="M-5 -28L6 -52Q9 -57 12 -51L21 -26Z" fill={dark} />
      <Fur
        name="side-head"
        shape="M-30 -16C-24 -28 -10 -34 4 -33C18 -32 30 -26 36 -14C42 0 38 18 24 27C10 35 -12 34 -25 24C-33 18 -37 12 -39 6C-43 2 -43 -6 -38 -9C-35 -11 -32 -13 -30 -16Z"
      >
        <path d="M-34 -12C-27 -20 -12 -26 8 -27H24V-44H-40Z" fill={dark} />
        <path
          d="M20 -40C8 -24 -17 -20 -21 -7C-18 7 2 13 18 9C30 7 40 2 48 -4V-44Z"
          fill={ginger}
        />
      </Fur>
      <path d="M9 -23L28 -46Q32 -50 34 -44L38 -8Q24 -8 9 -23Z" fill={ginger} />
      <path d="M19 -24L30 -38L34 -13Q26 -15 19 -24Z" fill={innerEar} />
      <path d="M-17 -5q5.5 4.5 11 .5" stroke={dark} strokeWidth="1.8" />
      {licking && (
        <path
          d="M-32 1C-40 0 -47 3 -47 9C-47 14 -41 15 -39 11C-38 8 -35 6 -30 5Z"
          fill={innerEar}
        />
      )}
      <path
        d="M-42 -7q4 -3.5 8 -.5q-1 4 -4 5q-3.5 -1 -4 -4.5Z"
        fill={innerEar}
      />
      <path
        d="M-37 -2.5v2q-.5 3.5 -3.5 3.5M-37 -.5q1.5 5 7.5 2.5"
        stroke={dark}
        strokeWidth="1.3"
      />
      <path d="M-13 13Q-3 14 5 19M-16 17Q-8 20 -2 25" stroke={dark} />
      {!licking && (
        <path d="M-41 4Q-47 4 -52 7M-39 8Q-44 10 -47 14" stroke={dark} />
      )}
    </>
  )
}
