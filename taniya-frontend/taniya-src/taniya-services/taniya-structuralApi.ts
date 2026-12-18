import type {
  BlockRemovalAnalysisRequest,
  BlockRemovalAnalysisResponse,
  RubbleScene,
} from '../taniya-types'

function errorDetail(body: unknown, status: number): string {
  if (typeof body !== 'object' || body === null || !('detail' in body)) {
    return `Request failed with status ${status}.`
  }

  const { detail } = body
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item) => {
      if (
        typeof item === 'object' &&
        item !== null &&
        'msg' in item &&
        typeof item.msg === 'string'
      ) {
        return [item.msg]
      }
      return []
    })
    if (messages.length > 0) return messages.join('; ')
  }
  return `Request failed with status ${status}.`
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  })

  const body: unknown = await response.json()
  if (!response.ok) {
    throw new Error(errorDetail(body, response.status))
  }
  return body as T
}

export function loadScenario(sceneId: string): Promise<RubbleScene> {
  return requestJson(`/api/structure/scenarios/${encodeURIComponent(sceneId)}`)
}

export function analyzeRemovals(
  request: BlockRemovalAnalysisRequest,
): Promise<BlockRemovalAnalysisResponse> {
  return requestJson('/api/structure/analyze-removals', {
    method: 'POST',
    body: JSON.stringify(request),
  })
}
