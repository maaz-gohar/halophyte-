import { useEffect, useRef, useState } from 'react'

const configuredApiBase = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
export const API_BASE_URL = import.meta.env.DEV
  ? 'http://127.0.0.1:8002'
  : (configuredApiBase === '/api' ? '' : configuredApiBase)

export class ApiError extends Error {
  constructor(message, status, detail) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export async function apiFetch(path, options = {}) {
  const controller = new AbortController()
  let timedOut = false
  const timeout = window.setTimeout(() => {
    timedOut = true
    controller.abort()
  }, 15000)
  let signal = controller.signal
  if (options.signal) {
    signal = typeof AbortSignal.any === 'function'
      ? AbortSignal.any([options.signal, controller.signal])
      : options.signal
  }
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal,
    })
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw new ApiError(body.detail || `Request failed (${response.status})`, response.status, body.detail)
    }
    if (response.status === 204) return null
    const contentType = response.headers.get('content-type') || ''
    if (contentType.includes('application/json')) return response.json()
    return response
  } catch (error) {
    if (timedOut) throw new ApiError('The request timed out', 0, 'timeout')
    if (error.name === 'AbortError') throw error
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}

export function useApi(path, options = {}) {
  const [data, setData] = useState(options.initialData ?? null)
  const [loading, setLoading] = useState(Boolean(path))
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const controller = useRef(null)

  useEffect(() => {
    if (!path) {
      return
    }
    controller.current = new AbortController()
    apiFetch(path, { signal: controller.current.signal })
      .then(setData)
      .catch((caught) => {
        if (caught.name !== 'AbortError') setError(caught)
      })
      .finally(() => setLoading(false))
    return () => controller.current?.abort()
  }, [path, attempt])

  return {
    data,
    loading,
    error,
    retry: () => {
      setLoading(true)
      setError(null)
      setAttempt((value) => value + 1)
    },
  }
}
