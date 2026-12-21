import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'

describe('Halophyte app', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn((url) => {
      if (String(url).includes('/api/health')) return Promise.resolve({ ok: true, status: 200, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ data_mode:'empty' }) })
      if (String(url).includes('/api/dashboard')) return Promise.resolve({ ok: true, status: 200, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ data_mode:'empty', as_of:null, mangrove:{area_ha:null,delta_ha:null,delta_days:null,quality:null}, channels:{reference_segments:null,mean_width_m:null,disconnected_segments:null}, alerts:{high:0,review:0,low:0,needs_review:0}, trend:[], limitations:['No processed scene products are available.'] }) })
      if (String(url).includes('/api/alerts')) return Promise.resolve({ ok: true, status: 200, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ data_mode:'empty',items:[],total:0,page:1,page_size:20 }) })
      if (String(url).includes('/api/aoi')) return Promise.resolve({ ok: true, status: 200, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ type:'FeatureCollection',features:[] }) })
      if (String(url).includes('/api/scenes')) return Promise.resolve({ ok: true, status: 200, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ data_mode:'empty',items:[],total:0 }) })
      if (String(url).includes('/api/map/layers')) return Promise.resolve({ ok: true, status: 200, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ date:null,bounds:null,layers:[] }) })
      return Promise.resolve({ ok: false, status: 503, headers: new Headers({'content-type':'application/json'}), json: () => Promise.resolve({ detail:'Unavailable' }) })
    }))
  })

  it('renders honest empty overview', async () => {
    render(<App />)
    expect(await screen.findByText('No processed data yet')).toBeInTheDocument()
    expect(screen.getByText('No trend yet')).toBeInTheDocument()
  })

  it('fails if old demo literal remains', async () => {
    const sourceFiles = import.meta.glob('./**/*.{js,jsx}', { eager: true, query: '?raw', import: 'default' })
    const forbidden = ['184.6', 'Apr 25, 2026', 'Good morning, researcher']
    for (const [path, source] of Object.entries(sourceFiles)) {
      if (path.includes('/test/') || path.includes('.test.')) continue
      for (const literal of forbidden) expect(source, `${literal} in ${path}`).not.toContain(literal)
    }
  })
})
