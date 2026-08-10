import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Seed, Stats } from '../api/client'
import StatsCard from '../components/StatsCard'
import type { Dashboard as DashboardData } from '../types'

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [seeding, setSeeding] = useState(false)

  const load = () => Stats.dashboard().then(setData).catch(() => setData(null))
  useEffect(() => {
    load()
  }, [])

  async function seed() {
    setSeeding(true)
    try {
      await Seed.run()
      await load()
    } finally {
      setSeeding(false)
    }
  }

  return (
    <div className="mx-auto max-w-screen-xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Dashboard</h1>
          <p className="text-sm text-slate-500">
            Your repertoire at a glance — train lines, drill mistakes, master them.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/courses"
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Browse courses
          </Link>
          <button
            onClick={seed}
            disabled={seeding}
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            {seeding ? 'Seeding…' : 'Load sample'}
          </button>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <StatsCard label="Courses" value={data?.totalCourses ?? '—'} />
        <StatsCard label="Chapters" value={data?.totalChapters ?? '—'} />
        <StatsCard label="Lines" value={data?.totalLines ?? '—'} />
        <StatsCard label="Moves" value={data?.totalMoves ?? '—'} />
        <StatsCard label="Attempts" value={data?.totalAttempts ?? '—'} />
        <StatsCard
          label="Accuracy"
          value={data ? `${data.accuracy}%` : '—'}
          valueClass="text-green-600"
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-slate-800">Last session</h2>
          {data?.lastSession ? (
            <div className="mt-3 space-y-1 text-sm text-slate-600">
              <div className="font-medium text-slate-800">
                {data.lastSession.lineName ?? `Line #${data.lastSession.lineId}`}
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-1">
                <span>Side: {data.lastSession.side}</span>
                <span>Mode: {data.lastSession.mode}</span>
                <span>
                  Rounds: {data.lastSession.roundsCompleted}/
                  {data.lastSession.targetRounds}
                </span>
                <span
                  className={
                    data.lastSession.status === 'COMPLETED'
                      ? 'text-green-600'
                      : 'text-amber-600'
                  }
                >
                  {data.lastSession.status}
                </span>
              </div>
              <div className="flex gap-4 pt-2">
                <span className="text-red-600">
                  {data.lastSessionMistakes} mistakes
                </span>
                <span className="text-green-600">
                  {data.lastSessionMastered} mastered
                </span>
              </div>
            </div>
          ) : (
            <p className="mt-3 text-sm text-slate-500">
              No training yet. Open a course and start a line.
            </p>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-slate-800">Getting started</h2>
          <ol className="mt-3 list-decimal space-y-1 pl-5 text-sm text-slate-600">
            <li>
              <Link to="/courses" className="text-blue-600 hover:underline">
                Create a course
              </Link>{' '}
              or import a PGN.
            </li>
            <li>Open a chapter and pick a line.</li>
            <li>Train as White or Black — the line repeats 3× and drills your misses.</li>
          </ol>
        </div>
      </div>
    </div>
  )
}
