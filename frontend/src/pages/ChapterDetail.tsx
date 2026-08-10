import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Chapters as ChaptersApi, Lines as LinesApi } from '../api/client'
import type { ChapterDetail as ChapterData } from '../types'

export default function ChapterDetail() {
  const { chapterId } = useParams()
  const id = Number(chapterId)
  const [chapter, setChapter] = useState<ChapterData | null>(null)
  const [name, setName] = useState('')
  const [creating, setCreating] = useState(false)
  const navigate = useNavigate()

  const load = () => ChaptersApi.get(id).then(setChapter).catch(() => setChapter(null))
  useEffect(() => {
    load()
  }, [id])

  async function createLine() {
    if (!name.trim()) return
    await LinesApi.create(id, name.trim())
    setName('')
    setCreating(false)
    load()
  }

  const completed = chapter?.lines.filter((l) => l.completed).length ?? 0
  const total = chapter?.lines.length ?? 0
  const pct = total ? Math.round((completed / total) * 100) : 0

  function go(lineId: number, mode: string, side: string) {
    navigate(`/train/${lineId}?mode=${mode}&side=${side}`)
  }

  return (
    <div className="mx-auto max-w-screen-xl px-4 py-8">
      <div className="text-sm text-slate-500">
        <Link to="/courses" className="hover:underline">
          Courses
        </Link>{' '}
        /{' '}
        {chapter && (
          <Link to={`/courses/${chapter.courseId}`} className="hover:underline">
            course
          </Link>
        )}{' '}
        / <span className="text-slate-700">{chapter?.name ?? '…'}</span>
      </div>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">{chapter?.name ?? '…'}</h1>
          <p className="text-sm text-slate-500">
            {completed}/{total} lines completed · {pct}%
          </p>
        </div>
        <button
          onClick={() => setCreating((v) => !v)}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          New line
        </button>
      </div>

      {creating && (
        <div className="mt-4 flex gap-2 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && createLine()}
            placeholder="Line name (then import a PGN into it)"
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
          />
          <button
            onClick={createLine}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white"
          >
            Create
          </button>
        </div>
      )}

      {total === 0 ? (
        <div className="mt-10 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <h2 className="font-semibold text-slate-700">No lines yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Import a PGN at the course level to populate lines automatically.
          </p>
        </div>
      ) : (
        <div className="mt-6 divide-y divide-slate-100 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          {chapter!.lines.map((line) => (
            <div
              key={line.id}
              className="flex items-center gap-3 px-4 py-3 hover:bg-slate-50"
            >
              <span
                className={`grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] ${
                  line.completed
                    ? 'bg-blue-600 text-white'
                    : 'border border-slate-300 text-transparent'
                }`}
                title={line.completed ? 'Completed' : 'Not completed'}
              >
                ✓
              </span>
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium text-slate-800">
                  {line.name}
                </div>
                <div className="text-xs text-slate-500">{line.moveCount} moves</div>
              </div>
              <div className="flex shrink-0 gap-1.5">
                <button
                  onClick={() => go(line.id, 'LEARN', 'WHITE')}
                  className="rounded-md border border-slate-300 px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-100"
                >
                  Learn
                </button>
                <button
                  onClick={() => go(line.id, 'TRAIN', 'WHITE')}
                  className="rounded-md bg-slate-800 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-700"
                >
                  Train ♔
                </button>
                <button
                  onClick={() => go(line.id, 'TRAIN', 'BLACK')}
                  className="rounded-md bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-black"
                >
                  Train ♚
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
