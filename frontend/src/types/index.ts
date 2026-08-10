export interface Course {
  id: number
  name: string
  description?: string | null
  createdAt: string
  updatedAt: string
  chapterCount: number
  lineCount: number
}

export interface Chapter {
  id: number
  courseId: number
  name: string
  orderNo: number
  createdAt: string
  updatedAt: string
  lineCount: number
}

export interface Line {
  id: number
  chapterId: number
  name: string
  orderNo: number
  createdAt: string
  updatedAt: string
  moveCount: number
  completed: boolean
}

export interface Move {
  id: number
  san: string
  uci: string
  moveNumber: number
  plyIndex: number
  comment?: string | null
  isMainline: boolean
  sideToMove: string
  fromFen: string
  toFen: string
}

export interface ChapterDetail extends Chapter {
  lines: Line[]
}

export interface LineDetail extends Line {
  startFen?: string | null
  moves: Move[]
}

export type Mode = 'LEARN' | 'TRAIN'
export type Side = 'WHITE' | 'BLACK'
export type PromptKind = 'NORMAL' | 'MISTAKE' | 'LEARN'

export interface SessionState {
  sessionId: number
  lineId: number
  mode: Mode
  side: Side
  promptKind?: PromptKind | null
  fen?: string | null
  sideToMove?: string | null
  boardOrientation: 'white' | 'black'
  revealed: boolean
  expectedSan?: string | null
  expectedUci?: string | null
  comment?: string | null
  lastMoveSan?: string | null
  lastMoveUci?: string | null
  moveNumber?: number | null
  round: number
  targetRounds: number
  lineIndex: number
  lineLength: number
  mistakesTotal: number
  mistakesRemaining: number
  masteredCount: number
  message?: string | null
  finished: boolean
  canUndo: boolean
}

export interface MoveResult extends SessionState {
  correct: boolean
  advanced: boolean
  playedToFen?: string | null
  autoReplyUci?: string | null
  autoReplySan?: string | null
  autoReplyFen?: string | null
}

export interface Hint {
  fromSquare: string
  toSquare: string
  san: string
}

export interface Analysis {
  fen: string
  depth: number
  bestmoveUci?: string | null
  bestmoveSan?: string | null
  pvSan: string[]
  pvUci: string[]
  scoreCp?: number | null
  mateIn?: number | null
  evalText: string
}

export interface SessionSummary {
  id: number
  lineId: number
  lineName?: string | null
  side: string
  mode: string
  status: string
  roundsCompleted: number
  targetRounds: number
  createdAt: string
}

export interface Dashboard {
  totalCourses: number
  totalChapters: number
  totalLines: number
  totalMoves: number
  totalAttempts: number
  accuracy: number
  lastSessionMistakes: number
  lastSessionMastered: number
  lastSession?: SessionSummary | null
}

export interface CourseImportResult {
  courseId: number
  gamesParsed: number
  chaptersCreated: number
  linesCreated: number
  movesCreated: number
  positionsCreated: number
}

export interface LineImportResult {
  lineId: number
  positionsCreated: number
  movesCreated: number
}
