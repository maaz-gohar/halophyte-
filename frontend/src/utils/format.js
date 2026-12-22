import { API_BASE_URL } from '../api/client.js'

export function resolveApiUrl(url) {
  if (!url) return ''
  if (/^https?:\/\//i.test(url)) return url
  if (url.startsWith('/')) return `${API_BASE_URL}${url}`
  return `${API_BASE_URL}/${url}`
}

export function formatDate(value, options = { year: 'numeric', month: 'short', day: 'numeric' }) {
  if (!value) return 'Unavailable'
  const text = String(value).trim()
  const dateOnly = text.slice(0, 10)
  const parsed = new Date(`${dateOnly}T00:00:00Z`)
  if (Number.isNaN(parsed.getTime())) return text
  return new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', ...options }).format(parsed)
}

export function formatDateShort(value) {
  return formatDate(value, { month: 'short', day: 'numeric' })
}

export function formatNumber(value, decimals = 1) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return 'Unavailable'
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(Number(value))
}

export function formatHectares(value, decimals = 1) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return 'Unavailable'
  return `${formatNumber(value, decimals)} ha`
}

export function formatPercent(value, decimals = 2) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return 'Unavailable'
  return `${formatNumber(value, decimals)}%`
}

export function formatTide(value, decimals = 2) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return 'Unavailable'
  return `${formatNumber(value, decimals)} m`
}

export function formatScore(value, decimals = 1) {
  if (value == null || value === '' || Number.isNaN(Number(value))) return 'Unavailable'
  return `${formatNumber(value, decimals)}`
}

export function formatTideSource(source) {
  if (!source) return 'Unavailable'
  const map = {
    uhslc_harmonic_fit: 'UHSLC harmonic model',
    astronomical_prediction: 'Astronomical estimate',
  }
  return map[source] || String(source).replaceAll('_', ' ')
}

export function formatStatus(status) {
  if (!status) return 'Unknown'
  const map = {
    needs_review: 'Needs review',
    confirmed: 'Confirmed',
    dismissed: 'Dismissed',
    monitoring: 'Monitoring',
    astronomical_prediction: 'Astronomical estimate',
  }
  return map[status] || String(status).replaceAll('_', ' ')
}

export function formatClassName(name) {
  if (!name) return ''
  const map = {
    mangrove: 'Mangrove',
    water: 'Water',
    mudflat_bare: 'Mudflat / bare',
    other_vegetation: 'Other vegetation',
    built_up: 'Built-up',
  }
  return map[name] || String(name).replaceAll('_', ' ')
}
