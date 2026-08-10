import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Courses as CoursesApi, Pgn } from '../api/client'
import CourseCard from '../components/CourseCard'
import PgnImportModal from '../components/PgnImportModal'
import type { Course } from '../types'

export default function Courses() {
  const [courses, setCourses] = useState<Course[]>([])
  const [creating, setCreating] = useState(false)
  const [name, setName] = useState('')
  const [importing, setImporting] = useState(false)
  const navigate = useNavigate()

  const load = () => CoursesApi.list().then(setCourses).catch(() => setCourses([]))
  useEffect(() => {
    load()
  }, [])

  async function create() {
    if (!name.trim()) return
    await CoursesApi.create(name.trim())
    setName('')
    setCreating(false)
    load()
  }

  async function remove(id: number) {
    if (!confirm('Delete this course and all its chapters, lines and moves?')) return
    await CoursesApi.remove(id)
    load()
  }

  return (
    <div className="mx-auto max-w-screen-xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-800">Courses</h1>
        <div className="flex gap-2">
          <button
            onClick={() => setImporting(true)}
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Import PGN as course
          </button>
          <button
            onClick={() => setCreating((v) => !v)}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            New course
          </button>
        </div>
      </div>

      {creating && (
        <div className="mt-4 flex gap-2 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && create()}
            placeholder="Course name"
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
          />
          <button
            onClick={create}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white"
          >
            Create
          </button>
        </div>
      )}

      {courses.length === 0 ? (
        <div className="mt-10 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <div className="text-4xl">♟</div>
          <h2 className="mt-3 font-semibold text-slate-700">No courses yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Create one, or import a PGN (Chessable-style multi-game exports work).
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {courses.map((c) => (
            <CourseCard key={c.id} course={c} onDelete={remove} />
          ))}
        </div>
      )}

      {importing && (
        <PgnImportModal
          title="Import a course from PGN"
          hint="Each game becomes a line; games are grouped into chapters by their section header."
          onClose={() => {
            setImporting(false)
            load()
          }}
          onImport={async (pgn) => {
            const res = await Pgn.importNewCourse(pgn)
            load()
            setTimeout(() => navigate(`/courses/${res.courseId}`), 600)
            return `Imported ${res.gamesParsed} games → ${res.chaptersCreated} chapters, ${res.linesCreated} lines, ${res.movesCreated} moves.`
          }}
        />
      )}
    </div>
  )
}
