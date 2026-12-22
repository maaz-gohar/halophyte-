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
  const [attempt, setAttempt] = useState(0)
  const requestKey = path ? `${path}::${attempt}` : ''
  const [state, setState] = useState({
    key: '',
    data: options.initialData ?? null,
    error: null,
  })
  const controller = useRef(null)

  useEffect(() => {
    if (!path) {
      return
    }
    const activeController = new AbortController()
    controller.current = activeController
    apiFetch(path, { signal: activeController.signal })
      .then((data) => {
        if (!activeController.signal.aborted) {
          setState({ key: requestKey, data, error: null })
        }
      })
      .catch((caught) => {
        if (caught.name !== 'AbortError' && !activeController.signal.aborted) {
          setState({ key: requestKey, data: null, error: caught })
        }
      })
    return () => activeController.abort()
  }, [path, requestKey])

  const settled = Boolean(path) && state.key === requestKey
  return {
    data: path && settled ? state.data : (path ? (options.initialData ?? null) : null),
    loading: Boolean(path) && !settled,
    error: path && settled ? state.error : null,
    retry: () => {
      setAttempt((value) => value + 1)
    },
  }
}
