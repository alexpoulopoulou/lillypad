import { cream, dark, ginger, innerEar, shade, taupe } from './colours.ts'
import { Drawing, Fur } from './parts.tsx'

/** Asleep, draped over a ledge, which is at one third of the height. */
export function NappingCat({ className }: { className?: string }) {
  return (
    <Drawing viewBox="0 -4 350 252" className={className}>
      <Fur
        name="lounging"
        shape="M94 80V48C120 31 162 26 204 27C264 28 312 46 330 84C346 124 342 190 327 234C321 248 300 246 302 230C312 190 315 155 308 124C306 142 303 156 297 169C290 184 270 183 266 168C262 143 246 122 240 80H134C135 110 134 140 131 162C128 176 108 176 105 162C102 135 102 110 98 80Z"
      >
        <path d="M94 40C118 38 128 60 122 80H94Z" fill={shade} />
        <path
          d="M142 20H226C232 44 214 62 188 62C160 62 142 44 142 20Z"
          fill={dark}
        />
        <path
          d="M218 20H290L322 62C300 74 280 58 262 62C238 66 216 46 218 20Z"
          fill={taupe}
        />
        <path
          d="M350 60L322 60C304 72 284 57 264 63C252 80 262 104 280 112C294 118 304 112 310 128L296 250H350Z"
          fill={ginger}
        />
        <path
          d="M308 126C308 110 318 98 346 90V252H288L303 190L310 150Z"
          fill={dark}
        />
      </Fur>
      <path
        d="M134 80Q136 88 135 96M240 80Q242 92 247 102M114 164v5M122 164v5M277 170v5M286 170v5"
        stroke={dark}
        strokeWidth="1.8"
      />
      <Fur
        name="napping-head"
        shape="M22 80C12 74 13 56 20 45L18 21Q19 14 25 18L43 31Q59 26 76 28L95 9Q102 4 103 12L106 37C117 48 121 72 110 80Z"
      >
        <path
          d="M6 84V8H28L45 30C54 42 50 54 45 64C40 73 24 78 6 76Z"
          fill={dark}
        />
        <path
          d="M73 27L92 0H128V72C110 76 92 70 84 58C77 47 71 38 73 27Z"
          fill={ginger}
        />
      </Fur>
      <path d="M25 39L23 23L36 33Q29 34 25 39Z" fill={innerEar} />
      <path d="M101 34L99 16L85 30Q95 29 101 34Z" fill={innerEar} />
      <path d="M27 56q8 6 16 0" stroke={cream} strokeWidth="2.4" />
      <path d="M81 55q8 6 16 0" stroke={dark} strokeWidth="2.4" />
      <path d="M58.5 63h7q-1 4-3.5 4.5q-2.5-.5-3.5-4.5Z" fill={innerEar} />
      <path
        d="M62 68v2.5q-3 4-6 1M62 70.5q3 4 6 1"
        stroke={dark}
        strokeWidth="1.6"
      />
      <path
        d="M40 65Q22 61 5 64M40 69Q24 70 8 77M86 65Q102 62 118 64M86 69Q100 70 114 75"
        stroke={dark}
        strokeWidth="1.2"
      />
    </Drawing>
  )
}
