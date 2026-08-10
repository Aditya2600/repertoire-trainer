import type { ReactNode } from 'react'

export default function StatsCard({
  label,
  value,
  valueClass = 'text-slate-800',
}: {
  label: string
  value: ReactNode
  valueClass?: string
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className={`text-3xl font-bold ${valueClass}`}>{value}</div>
      <div className="mt-1 text-sm text-slate-500">{label}</div>
    </div>
  )
}
