import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(() =>
    Promise.resolve({
      ok: false,
      status: 503,
      json: () => Promise.resolve({ detail: 'Unavailable' }),
    }),
  ))
})

describe('Halophyte app', () => {
  it('renders the overview in demo/offline mode', async () => {
    render(<App />)
    expect(await screen.findByText(/Good morning, researcher/i)).toBeInTheDocument()
  })
})
