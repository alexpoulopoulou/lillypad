import { dark, farSide, ginger, taupe } from './colours.ts'
import { Drawing, Fur } from './parts.tsx'
import { SideHead } from './SideHead.tsx'

/** In a deep stretch, tail curled overhead. It stands on the bottom edge. */
export function StretchingCat({ className }: { className?: string }) {
  return (
    <Drawing viewBox="-6 10 296 262" className={className}>
      {/* The far legs match the near ones, a little behind them, on the same floor. */}
      <path
        d="M8 272C-7 272 -8 257 6 254C36 249 66 240 94 226L110 272Z"
        fill={farSide}
      />
      <path
        d="M210 190C221 212 220 238 216 256C205 257 205 272 215 272H232C239 272 239 266 238 257C238 242 241 228 246 216V190Z"
        fill={farSide}
      />
      <path
        d="M252 128C258 72 234 26 178 24C146 23 124 36 118 54"
        stroke={dark}
        strokeWidth="22"
      />
      <Fur
        name="bowing"
        shape="M24 272C8 273 5 258 18 255C50 250 80 246 104 236C128 226 140 212 152 196C172 166 186 134 214 118C232 108 258 110 270 130C282 150 282 178 276 200C271 216 272 238 274 260C275 268 272 272 266 272H250C239 272 239 258 249 256C250 238 240 224 224 208C212 236 186 262 146 268C136 271 124 272 112 272H24Z"
      >
        <path
          d="M132 192L186 106L212 104C222 132 212 162 190 176C172 187 148 202 132 192Z"
          fill={dark}
        />
        <path
          d="M206 98H254C258 126 254 150 238 156C222 158 208 142 210 122Z"
          fill={taupe}
        />
        <path
          d="M246 96L300 100V212C284 214 264 206 256 190C246 172 236 158 243 142C250 128 252 112 246 96Z"
          fill={ginger}
        />
        <path
          d="M82 238C100 252 134 246 144 214C146 252 104 262 82 238Z"
          fill={farSide}
        />
      </Fur>
      <path
        d="M224 208C219 196 219 184 224 174M20 264v4M27 264v4M253 264v4M260 264v4M2 264v4M215 264v4M222 264v4"
        stroke={dark}
        strokeWidth="1.6"
      />
      <g transform="translate(106 211)">
        <SideHead />
      </g>
    </Drawing>
  )
}
