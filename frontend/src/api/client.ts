import axios from 'axios'
import type {
  Analysis,
  Chapter,
  ChapterDetail,
  Course,
  CourseImportResult,
  Dashboard,
  Hint,
  Line,
  LineDetail,
  LineImportResult,
  Mode,
  MoveResult,
  SessionState,
  Side,
} from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api',
})

export const Courses = {
  list: () => api.get<Course[]>('/courses').then((r) => r.data),
  get: (id: number) => api.get<Course>(`/courses/${id}`).then((r) => r.data),
  create: (name: string, description?: string) =>
    api.post<Course>('/courses', { name, description }).then((r) => r.data),
  update: (id: number, data: { name?: string; description?: string }) =>
    api.put<Course>(`/courses/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/courses/${id}`).then(() => undefined),
}

export const Chapters = {
  list: (courseId: number) =>
    api.get<Chapter[]>(`/courses/${courseId}/chapters`).then((r) => r.data),
  get: (id: number) => api.get<ChapterDetail>(`/chapters/${id}`).then((r) => r.data),
  create: (courseId: number, name: string) =>
    api.post<Chapter>(`/courses/${courseId}/chapters`, { name }).then((r) => r.data),
  remove: (id: number) => api.delete(`/chapters/${id}`).then(() => undefined),
}

export const Lines = {
  list: (chapterId: number) =>
    api.get<Line[]>(`/chapters/${chapterId}/lines`).then((r) => r.data),
  get: (id: number) => api.get<LineDetail>(`/lines/${id}`).then((r) => r.data),
  create: (chapterId: number, name: string) =>
    api.post<Line>(`/chapters/${chapterId}/lines`, { name }).then((r) => r.data),
  remove: (id: number) => api.delete(`/lines/${id}`).then(() => undefined),
}

export const Pgn = {
  importNewCourse: (pgn: string, courseName?: string) =>
    api
      .post<CourseImportResult>('/courses/import-pgn', { pgn, courseName })
      .then((r) => r.data),
  importIntoCourse: (courseId: number, pgn: string) =>
    api
      .post<CourseImportResult>(`/courses/${courseId}/import-pgn`, { pgn })
      .then((r) => r.data),
  importIntoLine: (lineId: number, pgn: string) =>
    api.post<LineImportResult>(`/lines/${lineId}/import-pgn`, { pgn }).then((r) => r.data),
}

export const Training = {
  create: (lineId: number, mode: Mode, side: Side) =>
    api
      .post<SessionState>('/training/session', { lineId, mode, side })
      .then((r) => r.data),
  current: (sessionId: number) =>
    api.get<SessionState>(`/training/session/${sessionId}/current`).then((r) => r.data),
  move: (sessionId: number, uci: string, timeTakenMs?: number) =>
    api
      .post<MoveResult>(`/training/session/${sessionId}/move`, { uci, timeTakenMs })
      .then((r) => r.data),
  skip: (sessionId: number) =>
    api.post<SessionState>(`/training/session/${sessionId}/skip`).then((r) => r.data),
  undo: (sessionId: number) =>
    api.post<SessionState>(`/training/session/${sessionId}/undo`).then((r) => r.data),
  hint: (sessionId: number) =>
    api.get<Hint>(`/training/session/${sessionId}/hint`).then((r) => r.data),
}

// Reuse the axios instance's configured base URL for the raw fetch() stream.
const API_BASE = api.defaults.baseURL ?? 'http://localhost:8000/api'

export const Analysis = {
  analyze: (fen: string, depth?: number) =>
    api.post<Analysis>('/analysis', { fen, depth }).then((r) => r.data),
  /**
   * Open an infinite-analysis stream. Each deeper engine result is delivered to
   * `onUpdate`; the search runs until `signal` is aborted (the Stop button).
   * Resolves when the stream ends, rejects on transport/engine error.
   */
  stream: (
    fen: string,
    onUpdate: (a: Analysis) => void,
    signal: AbortSignal,
  ): Promise<void> =>
    fetch(`${API_BASE}/analysis/stream?fen=${encodeURIComponent(fen)}`, { signal }).then(
      async (res) => {
        if (!res.ok || !res.body) {
          const err = new Error(`analysis stream failed (${res.status})`) as Error & {
            status?: number
          }
          err.status = res.status
          throw err
        }
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buf = ''
        for (;;) {
          const { done, value } = await reader.read()
          if (done) break
          buf += decoder.decode(value, { stream: true })
          let nl: number
          while ((nl = buf.indexOf('\n')) >= 0) {
            const line = buf.slice(0, nl).trim()
            buf = buf.slice(nl + 1)
            if (!line) continue
            const obj = JSON.parse(line)
            if (obj && typeof obj === 'object' && 'detail' in obj && 'status' in obj) {
              const err = new Error(String(obj.detail)) as Error & { status?: number }
              err.status = Number(obj.status)
              throw err
            }
            onUpdate(obj as Analysis)
          }
        }
      },
    ),
}

export const Stats = {
  dashboard: () => api.get<Dashboard>('/stats/dashboard').then((r) => r.data),
}

export const Seed = {
  run: () => api.post('/seed').then((r) => r.data),
}

export default api
