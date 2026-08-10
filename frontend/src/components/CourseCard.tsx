import { Link } from 'react-router-dom'
import type { Course } from '../types'

export default function CourseCard({
  course,
  onDelete,
}: {
  course: Course
  onDelete: (id: number) => void
}) {
  return (
    <div className="flex flex-col rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-start gap-3">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-lg bg-blue-100 text-2xl">
          ♟
        </div>
        <div className="min-w-0">
          <Link
            to={`/courses/${course.id}`}
            className="line-clamp-2 font-semibold text-slate-800 hover:text-blue-600"
          >
            {course.name}
          </Link>
          {course.description && (
            <p className="mt-1 line-clamp-2 text-sm text-slate-500">
              {course.description}
            </p>
          )}
        </div>
      </div>
      <div className="mt-3 flex items-center gap-2 text-xs text-slate-500">
        <span>{course.chapterCount} chapters</span>
        <span>·</span>
        <span>{course.lineCount} lines</span>
      </div>
      <div className="mt-4 flex gap-2">
        <Link
          to={`/courses/${course.id}`}
          className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
        >
          Open
        </Link>
        <button
          onClick={() => onDelete(course.id)}
          className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-50"
        >
          Delete
        </button>
      </div>
    </div>
  )
}
