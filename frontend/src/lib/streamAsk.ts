// POST /ask/stream client. Deliberately NOT the browser's native EventSource
// — EventSource can only do GET with no body, and this endpoint is a POST
// carrying the question as JSON. Parses the same event/data SSE framing by
// hand over a fetch() ReadableStream, matching exactly what was verified
// live against the backend (see PROJECT.md Section 10 Phase 12 findings).

export interface SourceItem {
  id: string
  source: string
  heading: string
  distance: number | null
}

export interface SourcesEvent {
  context_used: boolean
  cache_hit: boolean
  cache_similarity: number | null
  retrieval_ms: number
  generation_started_at: string
  sources: SourceItem[]
}

export interface DoneEvent {
  answer: string
  context_used: boolean
  rule2_enforced: boolean
  cache_hit: boolean
  cache_similarity: number | null
  timings: { retrieval_ms: number; llm_ms: number }
  sources: SourceItem[]
}

export interface StreamAskHandlers {
  onSources?: (data: SourcesEvent) => void
  onToken?: (text: string) => void
  onDone?: (data: DoneEvent) => void
  onError?: (message: string) => void
}

/** Starts the stream; returns a function that aborts it. */
export function streamAsk(question: string, handlers: StreamAskHandlers): () => void {
  const controller = new AbortController()

  void (async () => {
    try {
      const res = await fetch('/api/ask/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
        signal: controller.signal,
      })
      if (!res.ok || !res.body) {
        const body = await res.text().catch(() => '')
        handlers.onError?.(`${res.status}: ${body || res.statusText}`)
        return
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      for (;;) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        let sepIdx: number
        while ((sepIdx = buffer.indexOf('\n\n')) !== -1) {
          const frame = buffer.slice(0, sepIdx)
          buffer = buffer.slice(sepIdx + 2)
          dispatchFrame(frame, handlers)
        }
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return
      handlers.onError?.(err instanceof Error ? err.message : String(err))
    }
  })()

  return () => controller.abort()
}

function dispatchFrame(frame: string, handlers: StreamAskHandlers): void {
  let eventType = 'message'
  let dataLine = ''
  for (const line of frame.split('\n')) {
    if (line.startsWith('event:')) eventType = line.slice(6).trim()
    else if (line.startsWith('data:')) dataLine += line.slice(5).trim()
  }
  if (!dataLine) return
  const payload = JSON.parse(dataLine)
  switch (eventType) {
    case 'sources':
      handlers.onSources?.(payload as SourcesEvent)
      break
    case 'token':
      handlers.onToken?.((payload as { text: string }).text)
      break
    case 'done':
      handlers.onDone?.(payload as DoneEvent)
      break
    case 'error':
      handlers.onError?.((payload as { message: string }).message)
      break
  }
}
