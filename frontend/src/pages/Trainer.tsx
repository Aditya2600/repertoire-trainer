import { useCallback, useEffect, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Analysis, Chapters, Lines, Training } from '../api/client'
import ChessTrainerBoard from '../components/ChessTrainerBoard'
import type {
  Analysis as AnalysisResult,
  ChapterDetail,
  LineDetail,
  Mode,
  SessionState,
  Side,
} from '../types'

const GREEN: CSSProperties = { background: 'rgba(130, 202, 114, 0.55)' }
const YELLOW: CSSProperties = { background: 'rgba(250, 204, 21, 0.6)' }

const BTN =
  'inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-600 shadow-sm transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-40'
// Filled variant for the live "Stop" state while the engine is running.
const BTN_ACTIVE =
  'inline-flex items-center gap-1.5 rounded-lg border border-blue-600 bg-blue-600 px-3 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-40'

type BoardArrow = { startSquare: string; endSquare: string; color: string }

// Best move boldest, then the predicted replies fade out.
const ARROW_COLORS = ['#2563eb', '#0ea5e9', '#94a3b8']

function arrowsFromPv(pvUci: string[]): BoardArrow[] {
  return pvUci.slice(0, 3).map((uci, i) => ({
    startSquare: uci.slice(0, 2),
    endSquare: uci.slice(2, 4),
    color: ARROW_COLORS[i] ?? '#cbd5e1',
  }))
}

function squares(uci?: string | null, style: CSSProperties = GREEN): Record<string, CSSProperties> {
  if (!uci || uci.length < 4) return {}
  return { [uci.slice(0, 2)]: style, [uci.slice(2, 4)]: style }
}

type Reveal = { san: string; uci: string; comment: string | null } | null

function Ring({ pct }: { pct: number }) {
  const r = 16
  const c = 2 * Math.PI * r
  return (
    <svg width="42" height="42" viewBox="0 0 40 40">
      <circle cx="20" cy="20" r={r} fill="none" stroke="#e2e8f0" strokeWidth="4" />
      <circle
        cx="20"
        cy="20"
        r={r}
        fill="none"
        stroke="#2563eb"
        strokeWidth="4"
        strokeDasharray={c}
        strokeDashoffset={c * (1 - pct / 100)}
        strokeLinecap="round"
        transform="rotate(-90 20 20)"
      />
      <text x="20" y="24" textAnchor="middle" fontSize="10" fontWeight="700" fill="#334155">
        {pct}%
      </text>
    </svg>
  )
}

export default function Trainer() {
  const { lineId } = useParams()
  const id = Number(lineId)
  const [params] = useSearchParams()
  const mode = (params.get('mode') as Mode) || 'TRAIN'
  const side = (params.get('side') as Side) || 'WHITE'
  const navigate = useNavigate()

  const [session, setSession] = useState<SessionState | null>(null)
  const [boardFen, setBoardFen] = useState('start')
  const [highlight, setHighlight] = useState<Record<string, CSSProperties>>({})
  const [feedback, setFeedback] = useState<'idle' | 'correct' | 'wrong'>('idle')
  const [reveal, setReveal] = useState<Reveal>(null)
  const [hintMsg, setHintMsg] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [flip, setFlip] = useState(false)
  const [tab, setTab] = useState<'lines' | 'mistakes'>('lines')
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [arrows, setArrows] = useState<BoardArrow[]>([])
  const analysisAbort = useRef<AbortController | null>(null)

  const [chapter, setChapter] = useState<ChapterDetail | null>(null)
  const [line, setLine] = useState<LineDetail | null>(null)

  const initSession = useCallback(() => {
    setFeedback('idle')
    setReveal(null)
    setHintMsg(null)
    setAnalysis(null)
    analysisAbort.current?.abort()
    analysisAbort.current = null
    setAnalyzing(false)
    setArrows([])
    setBusy(false)
    Training.create(id, mode, side).then((s) => {
      setSession(s)
      setBoardFen(s.fen ?? 'start')
      setHighlight(squares(s.lastMoveUci))
      if (s.mode === 'LEARN' && s.expectedSan) {
        setReveal({ san: s.expectedSan, uci: s.expectedUci ?? '', comment: s.comment ?? null })
      }
    })
  }, [id, mode, side])

  useEffect(() => {
    initSession()
    Lines.get(id)
      .then((l) => {
        setLine(l)
        return Chapters.get(l.chapterId)
      })
      .then(setChapter)
      .catch(() => undefined)
  }, [id, initSession])

  // Stop any running engine stream when the trainer unmounts.
  useEffect(() => () => analysisAbort.current?.abort(), [])

  const handleMove = useCallback(
    async (uci: string, optimisticFen: string) => {
      if (!session || session.finished || busy) return
      setBusy(true)
      setHintMsg(null)
      setAnalysis(null)
      analysisAbort.current?.abort()
      analysisAbort.current = null
      setAnalyzing(false)
      setArrows([])
      setBoardFen(optimisticFen)
      setHighlight(squares(uci))
      try {
        const res = await Training.move(session.sessionId, uci)
        setSession(res)
        if (res.correct) {
          setFeedback('correct')
          setReveal(
            res.comment
              ? { san: res.expectedSan, uci: res.expectedUci, comment: res.comment }
              : null,
          )
          if (res.finished) {
            setBoardFen(res.fen ?? optimisticFen)
            setBusy(false)
          } else {
            window.setTimeout(
              () => {
                setBoardFen(res.fen ?? optimisticFen)
                setHighlight(squares(res.autoReplyUci ?? uci))
                setBusy(false)
              },
              res.autoReplyUci ? 260 : 60,
            )
          }
        } else {
          setFeedback('wrong')
          setReveal({ san: res.expectedSan, uci: res.expectedUci, comment: res.comment ?? null })
          window.setTimeout(() => {
            setBoardFen(res.fen ?? optimisticFen)
            setHighlight(squares(res.lastMoveUci))
            setBusy(false)
          }, 450)
        }
      } catch (e: any) {
        setBusy(false)
        if (e?.response?.status === 404) initSession()
      }
    },
    [session, busy, initSession],
  )

  async function onContinue() {
    if (!session) return
    clearAnalysis()
    const s = await Training.skip(session.sessionId)
    setSession(s)
    setBoardFen(s.fen ?? boardFen)
    setHighlight(squares(s.lastMoveUci))
    setFeedback('idle')
    setReveal(null)
  }

  async function onUndo() {
    if (!session || !session.canUndo) return
    clearAnalysis()
    const s = await Training.undo(session.sessionId)
    setSession(s)
    setBoardFen(s.fen ?? boardFen)
    setHighlight(squares(s.lastMoveUci))
    setFeedback('idle')
    setReveal(null)
    setHintMsg(null)
  }

  async function onHint() {
    if (!session) return
    const h = await Training.hint(session.sessionId)
    setHighlight(squares(h.fromSquare + h.toSquare, YELLOW))
    setHintMsg(`Hint: move the piece on ${h.fromSquare}`)
  }

  function stopAnalysis() {
    analysisAbort.current?.abort()
    analysisAbort.current = null
    setAnalyzing(false)
  }

  function clearAnalysis() {
    stopAnalysis()
    setAnalysis(null)
    setArrows([])
  }

  async function onAnalyze() {
    if (analyzing) {
      // Toggle off: stop the engine but leave the last eval + arrows on screen.
      stopAnalysis()
      return
    }
    if (!session?.fen) return
    const fen = session.fen
    const ctrl = new AbortController()
    analysisAbort.current = ctrl
    setAnalyzing(true)
    setHintMsg(null)
    try {
      await Analysis.stream(
        fen,
        (a) => {
          setAnalysis(a)
          setArrows(arrowsFromPv(a.pvUci))
        },
        ctrl.signal,
      )
    } catch (e: any) {
      if (e?.name !== 'AbortError') {
        setArrows([])
        setHintMsg(
          e?.status === 503
            ? 'Stockfish is not available — check STOCKFISH_PATH on the server.'
            : 'Analysis failed.',
        )
      }
    } finally {
      if (analysisAbort.current === ctrl) analysisAbort.current = null
      setAnalyzing(false)
    }
  }

  if (!session) {
    return <div className="p-10 text-center text-slate-500">Loading trainer…</div>
  }

  const orientation: 'white' | 'black' = flip
    ? session.boardOrientation === 'white'
      ? 'black'
      : 'white'
    : session.boardOrientation
  const interactive = !busy && !session.finished && !!session.fen
  const sideLabel = session.side === 'WHITE' ? 'White' : 'Black'
  const kindLabel =
    session.promptKind === 'MISTAKE'
      ? 'Mistake drill'
      : session.promptKind === 'LEARN'
        ? 'Study'
        : 'New move'
  const roundFill = session.lineLength
    ? Math.round((session.lineIndex / session.lineLength) * 100)
    : 0

  const completedLines = chapter?.lines.filter((l) => l.completed).length ?? 0
  const totalLines = chapter?.lines.length ?? 0
  const chapterPct = totalLines ? Math.round((completedLines / totalLines) * 100) : 0

  return (
    <div className="flex h-[calc(100vh-3.5rem)] overflow-hidden">
      {/* LEFT: line list */}
      <aside className="hidden w-72 shrink-0 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="flex border-b border-slate-200 text-sm font-semibold">
          <button
            onClick={() => setTab('lines')}
            className={`flex-1 border-b-2 py-3 transition ${
              tab === 'lines'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-400 hover:text-slate-600'
            }`}
          >
            Lines
          </button>
          <button
            onClick={() => setTab('mistakes')}
            className={`flex-1 border-b-2 py-3 transition ${
              tab === 'mistakes'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-400 hover:text-slate-600'
            }`}
          >
            Mistakes{' '}
            <span className="ml-1 rounded-full bg-slate-100 px-1.5 py-0.5 text-xs font-semibold text-slate-500">
              {session.mistakesRemaining}
            </span>
          </button>
        </div>

        <div className="flex items-center gap-3 border-b border-slate-100 p-4">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-blue-100 text-xl">
            ♟
          </div>
          <div className="min-w-0">
            <div className="truncate text-sm font-semibold text-slate-800">
              {chapter?.name ?? 'Chapter'}
            </div>
            <div className="text-xs text-slate-500">{totalLines} lines</div>
          </div>
          <div className="ml-auto">
            <Ring pct={chapterPct} />
          </div>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto p-2">
          {tab === 'lines' ? (
            <ul className="space-y-0.5">
              {chapter?.lines.map((l) => {
                const selected = l.id === id
                return (
                  <li key={l.id}>
                    <button
                      onClick={() => navigate(`/train/${l.id}?mode=${mode}&side=${side}`)}
                      className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-sm transition ${
                        selected
                          ? 'bg-blue-600 font-medium text-white shadow-sm'
                          : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                      }`}
                    >
                      <span className="min-w-0 flex-1 truncate">{l.name}</span>
                      <span
                        className={`grid h-4 w-4 shrink-0 place-items-center rounded-full text-[10px] ${
                          l.completed
                            ? selected
                              ? 'bg-white text-blue-600'
                              : 'bg-blue-600 text-white'
                            : selected
                              ? 'border border-white/60 text-transparent'
                              : 'border border-slate-300 text-transparent'
                        }`}
                      >
                        ✓
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          ) : (
            <div className="p-3 text-sm text-slate-600">
              <p>
                <span className="font-semibold text-red-600">{session.mistakesTotal}</span> moves
                missed this session.
              </p>
              <p className="mt-1">
                <span className="font-semibold text-green-600">{session.masteredCount}</span> mastered
                · <span className="font-semibold text-amber-600">{session.mistakesRemaining}</span>{' '}
                still to drill (3 correct each).
              </p>
            </div>
          )}
        </div>
      </aside>

      {/* CENTER: board */}
      <main className="flex min-w-0 flex-1 flex-col items-center justify-start gap-4 overflow-y-auto bg-slate-100 p-4 sm:p-6">
        <div
          className="flex flex-col"
          style={{
            // Cap the board by the height budget (viewport − topnav − padding −
            // the progress/controls/analysis stack) as well as width, so a
            // square board can never overflow and clip its top edge.
            width: 'min(100%, 600px, calc(100vh - 3.5rem - 3rem - 9.5rem))',
          }}
        >
          <ChessTrainerBoard
            fen={boardFen}
            orientation={orientation}
            onMove={handleMove}
            highlight={highlight}
            arrows={arrows}
            interactive={interactive}
          />
          {/* progress bar */}
          <div className="mt-4 flex items-center gap-3">
            <div className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200">
              <div
                className="absolute left-0 top-0 h-full rounded-full bg-emerald-500 transition-all duration-300"
                style={{ width: `${roundFill}%` }}
              />
            </div>
            <span className="shrink-0 text-xs font-semibold tabular-nums text-slate-400">
              {session.lineIndex}/{session.lineLength}
            </span>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <button onClick={onHint} disabled={session.finished} className={BTN}>
              <span aria-hidden>💡</span> Hint
            </button>
            <button
              onClick={onAnalyze}
              disabled={!session.fen}
              className={analyzing ? BTN_ACTIVE : BTN}
            >
              {analyzing ? (
                <>
                  <span className="h-2 w-2 animate-pulse rounded-full bg-white" /> Stop
                </>
              ) : (
                <>
                  <span aria-hidden>🔍</span> Analyze
                </>
              )}
            </button>
            <span className="mx-0.5 hidden h-5 w-px self-center bg-slate-200 sm:block" />
            <button onClick={onUndo} disabled={!session.canUndo} className={BTN}>
              <span aria-hidden>↺</span> Undo
            </button>
            <button onClick={() => setFlip((v) => !v)} className={BTN}>
              <span aria-hidden>⇅</span> Flip
            </button>
            <button onClick={initSession} className={BTN}>
              <span aria-hidden>⟳</span> Restart
            </button>
            {line && (
              <Link to={`/chapters/${line.chapterId}`} className={`${BTN} ml-auto`}>
                <span aria-hidden>✕</span> Exit
              </Link>
            )}
          </div>

          {/* Stockfish analysis */}
          {analysis && (
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
              <div className="flex items-center gap-2">
                <span
                  className={`rounded-md px-2 py-0.5 font-mono text-sm font-bold tabular-nums ${
                    (analysis.mateIn ?? analysis.scoreCp ?? 0) >= 0
                      ? 'bg-slate-900 text-white'
                      : 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {analysis.evalText}
                </span>
                {analysis.bestmoveSan && (
                  <span className="text-sm text-slate-600">
                    Best{' '}
                    <span className="font-semibold text-slate-900">{analysis.bestmoveSan}</span>
                  </span>
                )}
                <span className="ml-auto flex items-center gap-1.5 text-xs font-medium text-slate-400">
                  {analyzing && (
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-blue-500" />
                  )}
                  Stockfish · d{analysis.depth}
                </span>
                <button
                  onClick={clearAnalysis}
                  className="rounded p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
                  title="Dismiss"
                >
                  ✕
                </button>
              </div>
              {analysis.pvSan.length > 0 && (
                <div className="mt-2 truncate border-t border-slate-100 pt-2 font-mono text-xs text-slate-500">
                  {analysis.pvSan.slice(0, 12).join(' ')}
                </div>
              )}
            </div>
          )}
        </div>
      </main>

      {/* RIGHT: quiz panel */}
      <aside className="hidden w-80 shrink-0 flex-col border-l border-slate-200 bg-white lg:flex">
        <div className="border-b border-slate-100 p-4">
          <div className="line-clamp-2 text-sm font-semibold text-slate-900">
            {line?.name ?? `Line #${id}`}
          </div>
          <div className="mt-1.5 flex items-center gap-2">
            <span className="text-xs font-medium text-slate-500">
              {session.mode === 'TRAIN'
                ? `Quiz ${session.round}/${session.targetRounds}`
                : 'Learn mode'}
            </span>
            <span className="rounded-full bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700">
              {kindLabel}
            </span>
          </div>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto p-4">
          {session.finished ? (
            <div className="rounded-lg bg-green-50 p-4 text-center">
              <div className="text-3xl">🎉</div>
              <div className="mt-2 font-semibold text-green-700">Line complete!</div>
              <p className="mt-1 text-sm text-green-700/80">
                {session.mode === 'TRAIN'
                  ? `${session.targetRounds} rounds done · ${session.masteredCount} mistakes mastered`
                  : 'You have previewed every move.'}
              </p>
              <div className="mt-4 flex justify-center gap-2">
                <button
                  onClick={initSession}
                  className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
                >
                  Train again
                </button>
                {line && (
                  <Link
                    to={`/chapters/${line.chapterId}`}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
                  >
                    Back to chapter
                  </Link>
                )}
              </div>
            </div>
          ) : (
            <>
              <div className="flex items-center gap-2">
                <span
                  className={`h-3 w-3 rounded-full ring-2 ring-slate-200 ${
                    session.side === 'WHITE' ? 'bg-white' : 'bg-slate-800'
                  }`}
                />
                <span className="text-xl font-bold text-slate-900">{sideLabel} to play</span>
              </div>
              {session.lastMoveSan && (
                <div className="mt-1 text-sm text-slate-500">
                  Opponent played{' '}
                  <span className="font-semibold text-slate-700">{session.lastMoveSan}</span>
                </div>
              )}

              {feedback === 'correct' && (
                <div className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-sm font-semibold text-emerald-700">
                  ✓ Correct{session.message?.includes('complete') ? ' — line complete!' : '!'}
                </div>
              )}
              {feedback === 'wrong' && reveal && (
                <div className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">
                  <div className="font-semibold">✗ Not quite</div>
                  <div className="mt-0.5">
                    Correct move <span className="font-bold">{reveal.san}</span>{' '}
                    <span className="font-mono text-xs text-rose-500">{reveal.uci}</span>
                  </div>
                </div>
              )}
              {hintMsg && (
                <div className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-700">
                  {hintMsg}
                </div>
              )}
              {session.mode === 'LEARN' && reveal && feedback === 'idle' && (
                <div className="mt-3 rounded-lg bg-blue-50 px-3 py-2 text-sm text-blue-700">
                  Play <span className="font-bold">{reveal.san}</span>{' '}
                  <span className="font-mono text-xs text-blue-500">{reveal.uci}</span>
                </div>
              )}

              {reveal?.comment && (
                <div className="mt-3">
                  <div className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                    Annotation
                  </div>
                  <div className="mt-1 max-h-60 overflow-y-auto whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm leading-relaxed text-slate-700">
                    {reveal.comment}
                  </div>
                </div>
              )}

              {feedback === 'wrong' && (
                <button
                  onClick={onContinue}
                  className="mt-4 w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700"
                >
                  Continue →
                </button>
              )}
            </>
          )}
        </div>

        <div className="grid grid-cols-3 gap-px border-t border-slate-100 bg-slate-100 text-center">
          <div className="bg-white py-3">
            <div className="text-lg font-bold tabular-nums text-slate-900">
              {session.round}/{session.targetRounds}
            </div>
            <div className="mt-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">
              Round
            </div>
          </div>
          <div className="bg-white py-3">
            <div className="text-lg font-bold tabular-nums text-rose-600">
              {session.mistakesRemaining}
            </div>
            <div className="mt-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">
              To drill
            </div>
          </div>
          <div className="bg-white py-3">
            <div className="text-lg font-bold tabular-nums text-emerald-600">
              {session.masteredCount}
            </div>
            <div className="mt-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">
              Mastered
            </div>
          </div>
        </div>
      </aside>
    </div>
  )
}
