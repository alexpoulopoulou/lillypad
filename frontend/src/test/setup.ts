import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterAll, afterEach, beforeAll } from 'vitest'
import { resetFakeApi, startFakeApi, stopFakeApi } from './fakeApi.ts'

beforeAll(startFakeApi)
afterEach(() => {
  cleanup()
  resetFakeApi()
})
afterAll(stopFakeApi)
