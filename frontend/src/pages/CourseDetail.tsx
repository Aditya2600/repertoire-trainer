import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Chapters as ChaptersApi, Courses as CoursesApi, Pgn } from '../api/client'
import PgnImportModal from '../components/PgnImportModal'
import type { Chapter, Course } from '../types'

export default function CourseDetail() {
  const { courseId } = useParams()
  const id = Number(courseId)
  const [course, setCourse] = useState<Course | null>(null)
  const [chapters, setChapters] = useState<Chapter[]>([])
  const [name, setName] = useState('')
  const [creating, setCreating] = useState(false)
  const [importing, setImporting] = useState(false)

  function load() {
    CoursesApi.get(id).then(setCourse).catch(() => setCourse(null))
    ChaptersApi.list(id).then(setChapters).catch(() => setChapters([]))
  }
  useEffect(() => {
    load()
  }, [id])

  async function createChapter() {
    if (!name.trim()) return
    await ChaptersApi.create(id, name.trim())
    setName('')
    setCreating(false)
    load()
  }

  async function removeChapter(cid: number) {
    if (!confirm('Delete this chapter and its lines?')) return
    await ChaptersApi.remove(cid)
    load()
  }

  return (
    <div className="mx-auto max-w-screen-xl px-4 py-8">
      <div className="text-sm text-slate-500">
        <Link to="/courses" className="hover:underline">
          Courses
        </Link>{' '}
        / <span className="text-slate-700">{course?.name ?? '…'}</span>
      </div>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">{course?.name ?? '…'}</h1>
          {course?.description && (
            <p className="text-sm text-slate-500">{course.description}</p>
          )}
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setImporting(true)}
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Import PGN
          </button>
          <button
            onClick={() => setCreating((v) => !v)}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            New chapter
          </button>
        </div>
      </div>

      {creating && (
        <div className="mt-4 flex gap-2 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && createChapter()}
            placeholder="Chapter name"
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
          />
          <button
            onClick={createChapter}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white"
          >
            Create
          </button>
        </div>
      )}

      {chapters.length === 0 ? (
        <div className="mt-10 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <h2 className="font-semibold text-slate-700">No chapters yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Add a chapter, or import a PGN to build chapters and lines automatically.
          </p>
        </div>
      ) : (
        <div className="mt-6 divide-y divide-slate-100 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          {chapters.map((ch) => (
            <div
              key={ch.id}
              className="flex items-center justify-between px-5 py-4 hover:bg-slate-50"
            >
              <Link to={`/chapters/${ch.id}`} className="min-w-0">
                <div className="truncate font-medium text-slate-800">{ch.name}</div>
                <div className="text-xs text-slate-500">{ch.lineCount} lines</div>
              </Link>
              <div className="flex items-center gap-2">
                <Link
                  to={`/chapters/${ch.id}`}
                  className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
                >
                  Open
                </Link>
                <button
                  onClick={() => removeChapter(ch.id)}
                  className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-50"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {importing && (
        <PgnImportModal
          title="Import PGN into this course"
          hint="Each game becomes a line, grouped into chapters by section header."
          onClose={() => {
            setImporting(false)
            load()
          }}
          onImport={async (pgn) => {
            const res = await Pgn.importIntoCourse(id, pgn)
            load()
            return `Imported ${res.gamesParsed} games → +${res.chaptersCreated} chapters, +${res.linesCreated} lines, +${res.movesCreated} moves.`
          }}
        />
      )}
    </div>
  )
}
