import { cream, dark, farSide, ginger, innerEar, taupe } from './colours.ts'
import { Drawing, Fur } from './parts.tsx'
import { SideHead } from './SideHead.tsx'

/** Licks a raised leg, sitting on a ledge at seven ninths of the height. */
export function GroomingCat({ className }: { className?: string }) {
  return (
    <Drawing viewBox="-72 -12 312 360" className={className}>
      <path
        d="M36 250C4 248 -8 268 -6 296C-4 326 -30 342 -50 330C-62 322 -62 308 -52 302"
        stroke={dark}
        strokeWidth="24"
      />
      <Fur
        name="grooming"
        shape="M36 268C16 258 6 232 10 202C14 180 19 164 26 144C36 114 50 78 62 46C65 38 68 30 69 22C70 6 95 6 95 22C94 34 91 46 89 56C85 70 80 80 77 94C74 110 72 126 71 144C80 137 88 130 94 122C98 114 100 104 102 96L150 56C168 76 187 108 187 138C187 156 181 168 177 180C180 198 183 216 186 236C196 243 206 243 214 240C238 236 242 268 220 268Z"
      >
        <path
          d="M174 60C160 84 138 118 162 142C176 148 190 140 200 130V60Z"
          fill={dark}
        />
        <path
          d="M200 126C186 144 172 142 164 146C152 156 156 178 170 184L200 190Z"
          fill={taupe}
        />
        <path
          d="M-4 150L28 140C48 150 56 172 50 196C46 216 58 232 54 270H-4Z"
          fill={ginger}
        />
        <path
          d="M84 98C100 120 140 118 158 92C156 126 108 134 84 98Z"
          fill={farSide}
        />
      </Fur>
      <path
        d="M71 144Q71 158 68 168M90 188C93 208 91 232 87 253C79 256 79 267 86 267M118 182C122 206 117 234 113 254C117 258 117 265 113 267M95 261v5M103 261v5M150 238Q168 236 187 238"
        stroke={dark}
        strokeWidth="1.6"
      />
      <path d="M28 231L38 241M38 231L28 241" stroke={dark} strokeWidth="2.6" />
      {/* The raised paw, toes spread. */}
      <path
        d="M72 15L66 9M78 10L75 0M87 10L90 0M93 15L99 9"
        stroke={cream}
        strokeWidth="11.5"
      />
      <path d="M75 20C75 12 90 12 90 20C90 27 75 27 75 20Z" fill={innerEar} />
      <path
        d="M66.5 9h.01M75.5 1h.01M89.5 1h.01M98.5 9h.01"
        stroke={innerEar}
        strokeWidth="5"
      />
      <path
        d="M225 248C231 248 231 259 225 259C220 259 220 248 225 248Z"
        fill={innerEar}
      />
      <g transform="translate(122 72) scale(1.1)">
        <SideHead licking />
      </g>
    </Drawing>
  )
}
