const baseUrl = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:5205'

export class ApiError extends Error {
  status: number
  body: unknown

  constructor(message: string, status: number, body: unknown) {
    super(message)
    this.status = status
    this.body = body
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...init?.headers,
    },
  })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    const record = body as { detail?: unknown; errors?: Array<{ message?: string }> }
    const detail = typeof record.detail === 'string' ? record.detail : record.errors?.[0]?.message
    throw new ApiError(detail || response.statusText, response.status, body)
  }
  return body as T
}
