import { useRef, useState } from 'react'
import type { DragEvent } from 'react'

function formatBytes(n: number) {
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / (1024 * 1024)).toFixed(1)} MB`
}

export default function PgnImportModal({
  title,
  hint,
  onClose,
  onImport,
}: {
  title: string
  hint?: string
  onClose: () => void
  onImport: (pgn: string) => Promise<string>
}) {
  const [pgn, setPgn] = useState('')
  const [fileMeta, setFileMeta] = useState<{ name: string; size: number } | null>(null)
  const [dragging, setDragging] = useState(false)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  async function loadFile(file: File) {
    setError(null)
    setResult(null)
    if (!/\.pgn$/i.test(file.name) && file.type && !file.type.startsWith('text')) {
      setError('Please choose a .pgn (text) file.')
      return
    }
    try {
      const text = await file.text()
      setPgn(text)
      setFileMeta({ name: file.name, size: file.size })
    } catch {
      setError('Could not read that file.')
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files?.[0]
    if (file) loadFile(file)
  }

  function clearFile() {
    setPgn('')
    setFileMeta(null)
    setError(null)
    setResult(null)
    if (inputRef.current) inputRef.current.value = ''
  }

  async function submit() {
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      setResult(await onImport(pgn))
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? 'Import failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-black/40 p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-xl bg-white p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold">{title}</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            ✕
          </button>
        </div>
        {hint && <p className="mt-1 text-sm text-slate-500">{hint}</p>}

        {/* Drag & drop / file picker */}
        <input
          ref={inputRef}
          type="file"
          accept=".pgn,text/plain"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) loadFile(file)
          }}
        />
        <div
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`mt-3 cursor-pointer rounded-lg border-2 border-dashed px-4 py-6 text-center transition-colors ${
            dragging
              ? 'border-blue-500 bg-blue-50'
              : 'border-slate-300 bg-slate-50 hover:border-blue-400 hover:bg-blue-50/40'
          }`}
        >
          {fileMeta ? (
            <div className="flex items-center justify-center gap-2 text-sm">
              <span className="text-xl">📄</span>
              <span className="font-medium text-slate-700">{fileMeta.name}</span>
              <span className="text-slate-400">({formatBytes(fileMeta.size)})</span>
              <button
                onClick={(e) => {
                  e.stopPropagation()
                  clearFile()
                }}
                className="ml-1 rounded px-1.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                title="Remove file"
              >
                ✕
              </button>
            </div>
          ) : (
            <div className="text-sm text-slate-500">
              <span className="text-2xl">⬆️</span>
              <div className="mt-1">
                <span className="font-medium text-blue-600">Click to upload</span> or drag &
                drop a <span className="font-mono">.pgn</span> file
              </div>
            </div>
          )}
        </div>

        <div className="my-3 flex items-center gap-3 text-xs uppercase tracking-wide text-slate-400">
          <div className="h-px flex-1 bg-slate-200" />
          or paste
          <div className="h-px flex-1 bg-slate-200" />
        </div>

        <textarea
          value={pgn}
          onChange={(e) => {
            setPgn(e.target.value)
            if (fileMeta) setFileMeta(null)
          }}
          placeholder="Paste PGN here — one or many games…"
          className="h-40 w-full resize-none rounded-md border border-slate-300 p-3 font-mono text-xs focus:border-blue-500 focus:outline-none"
        />
        {error && (
          <div className="mt-2 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}
        {result && (
          <div className="mt-2 rounded-md bg-green-50 px-3 py-2 text-sm text-green-700">
            {result}
          </div>
        )}
        <div className="mt-4 flex justify-end gap-2">
          <button
            onClick={onClose}
            className="rounded-md border border-slate-300 px-4 py-2 text-sm"
          >
            Close
          </button>
          <button
            onClick={submit}
            disabled={busy || !pgn.trim()}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            {busy ? 'Importing…' : 'Import'}
          </button>
        </div>
      </div>
    </div>
  )
}
