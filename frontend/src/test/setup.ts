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

// jsdom has the dialog element, but can't open or close it.
HTMLDialogElement.prototype.showModal = function () {
  this.open = true
}
HTMLDialogElement.prototype.close = function () {
  this.open = false
}

// jsdom has no layout, so a chart keeps the width that it starts with.
globalThis.ResizeObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
}
