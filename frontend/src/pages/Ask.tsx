import { useEffect, useRef, useState } from 'react'
import { streamAsk } from '../lib/streamAsk'
import type { DoneEvent, SourcesEvent } from '../lib/streamAsk'
import ConfidenceBadge, { parseConfidence } from '../components/ConfidenceBadge'
import SourceChips from '../components/SourceChips'
import './Ask.css'

type Phase = 'idle' | 'retrieving' | 'generating' | 'done' | 'error'

const EXAMPLE_QUESTIONS = [
  'How does MVCC work in Postgres?',
  'What is a partition key in Cassandra?', // off-KB — exercises Rule 2
]

export default function Ask() {
  const [question, setQuestion] = useState('')
  const [phase, setPhase] = useState<Phase>('idle')
  const [sources, setSources] = useState<SourcesEvent | null>(null)
  const [streamedText, setStreamedText] = useState('')
  const [doneData, setDoneData] = useState<DoneEvent | null>(null)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [elapsedMs, setElapsedMs] = useState(0)

  const cancelRef = useRef<(() => void) | null>(null)
  const timerRef = useRef<number | null>(null)
  const startRef = useRef<number>(0)

  useEffect(() => {
    return () => {
      cancelRef.current?.()
      if (timerRef.current) window.clearInterval(timerRef.current)
    }
  }, [])

  function startTimer() {
    startRef.current = performance.now()
    setElapsedMs(0)
    timerRef.current = window.setInterval(() => {
      setElapsedMs(performance.now() - startRef.current)
    }, 200)
  }

  function stopTimer() {
    if (timerRef.current) {
      window.clearInterval(timerRef.current)
      timerRef.current = null
    }
  }

  function ask(q: string) {
    if (!q.trim() || phase === 'retrieving' || phase === 'generating') return
    cancelRef.current?.()
    setPhase('retrieving')
    setSources(null)
    setStreamedText('')
    setDoneData(null)
    setErrorMsg(null)
    startTimer()

    cancelRef.current = streamAsk(q, {
      onSources: (data) => {
        // Sources render now — long before the first answer token, since
        // retrieval is milliseconds and generation is 60-140s (verified
        // live during backend checkpoint: 7.48s vs 81.74s).
        setSources(data)
        setPhase('generating')
      },
      onToken: (text) => {
        setStreamedText((prev) => prev + text)
      },
      onDone: (data) => {
        // Binding contract: the closing `done` event is the source of
        // truth. If Rule 2 had to correct the model's own confidence line,
        // done.answer is what's authoritative — never leave the raw
        // streamed (potentially wrong-confidence) text as the displayed
        // answer. We render doneData.answer once present regardless, and
        // separately call out when a correction happened.
        setDoneData(data)
        setPhase('done')
        stopTimer()
      },
      onError: (message) => {
        setErrorMsg(message)
        setPhase('error')
        stopTimer()
      },
    })
  }

  const displayedAnswer = doneData ? doneData.answer : streamedText
  const confidence = parseConfidence(displayedAnswer)
  const busy = phase === 'retrieving' || phase === 'generating'

  return (
    <div>
      <div className="page-header">
        <h1>Ask</h1>
        <p>Grounded Q&amp;A, streamed live. Sources render before the first answer token.</p>
      </div>

      <form
        className="ask-form"
        onSubmit={(e) => {
          e.preventDefault()
          ask(question)
        }}
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="How does MVCC work in Postgres?"
          disabled={busy}
          autoFocus
        />
        <button type="submit" disabled={busy || !question.trim()}>
          {busy ? 'Asking…' : 'Ask'}
        </button>
      </form>

      <div className="ask-examples">
        {EXAMPLE_QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            className="example-chip"
            disabled={busy}
            onClick={() => {
              setQuestion(q)
              ask(q)
            }}
          >
            {q}
          </button>
        ))}
      </div>

      {phase === 'retrieving' && <p className="state-note">Retrieving context…</p>}

      {errorMsg && <p className="state-note error">{errorMsg}</p>}

      {sources && (
        <div className="ask-result">
          <div className="ask-result-meta">
            {!sources.context_used && (
              <span className="unverified-flag">
                ⚠ unverified — no matching documentation found
              </span>
            )}
            {confidence && <ConfidenceBadge level={confidence.level} basis={confidence.basis} />}
            {sources.cache_hit && (
              <span className="cache-pill">
                cache hit &middot; {(sources.cache_similarity ?? 0).toFixed(2)} sim
              </span>
            )}
            {busy && (
              <span className="elapsed mono">
                generating… {(elapsedMs / 1000).toFixed(1)}s
              </span>
            )}
            {doneData && (
              <span className="elapsed mono">
                {(doneData.timings.llm_ms / 1000).toFixed(1)}s total
              </span>
            )}
          </div>

          {doneData?.rule2_enforced && (
            <div className="correction-banner">
              <strong>Confidence corrected.</strong> The model's own answer
              claimed more certainty than the retrieved context supports —
              the confidence line shown below was rewritten by the backend
              guardrail (Rule 2 / NFR3), not left as generated.
            </div>
          )}

          <SourceChips sources={(doneData ?? sources).sources} />

          <div className="answer-body">
            {displayedAnswer || (phase === 'generating' && <span className="cursor-blink">▍</span>)}
            {phase === 'generating' && displayedAnswer && <span className="cursor-blink">▍</span>}
          </div>
        </div>
      )}
    </div>
  )
}
