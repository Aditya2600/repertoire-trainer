import { useMemo } from 'react'
import type { CSSProperties } from 'react'
import { Chessboard, defaultPieces } from 'react-chessboard'
import { Chess } from 'chess.js'

interface Arrow {
  startSquare: string
  endSquare: string
  color: string
}

interface Props {
  fen: string
  orientation: 'white' | 'black'
  onMove: (uci: string, optimisticFen: string) => void
  highlight?: Record<string, CSSProperties>
  arrows?: Arrow[]
  interactive?: boolean
}

// Refined "brown" palette — softer and lighter than react-chessboard's
// default f0d9b5/b58863, closer to a printed tournament board.
const LIGHT_SQUARE = '#edd6b0'
const DARK_SQUARE = '#b08660'

// Inset the piece art slightly so it doesn't kiss the square edges — the clean
// chessable/lichess look. The scale lands on the inner <svg>; react-chessboard
// applies its drag scale to a *separate* wrapper element, so the two transforms
// compose (a dragged piece still lifts) instead of overwriting each other.
const PIECE_SCALE = 0.86

const insetPieces = Object.fromEntries(
  Object.entries(defaultPieces).map(([key, render]) => [
    key,
    (props?: { fill?: string; square?: string; svgStyle?: CSSProperties }) =>
      render({
        ...props,
        svgStyle: {
          ...props?.svgStyle,
          transform: `scale(${PIECE_SCALE})${
            props?.svgStyle?.transform ? ` ${props.svgStyle.transform}` : ''
          }`,
          transformOrigin: 'center',
        },
      }),
  ]),
) as typeof defaultPieces

/**
 * react-chessboard v5 board controlled entirely by the `fen` prop. The drop
 * handler validates the move with chess.js, builds a UCI string (queen-default
 * promotion) and hands it to the parent along with the optimistic resulting FEN.
 */
export default function ChessTrainerBoard({
  fen,
  orientation,
  onMove,
  highlight,
  arrows,
  interactive = true,
}: Props) {
  const options = useMemo(
    () => ({
      id: 'trainer-board',
      position: fen,
      boardOrientation: orientation,
      allowDragging: interactive,
      animationDurationInMs: 200,

      // Edge-clean, inset pieces.
      pieces: insetPieces,

      boardStyle: {
        borderRadius: '4px',
        // Tighter, softer shadow than the previous 0 4px 16px /0.18.
        boxShadow:
          '0 1px 2px rgba(15, 23, 42, 0.10), 0 8px 24px rgba(15, 23, 42, 0.10)',
        // Backstop colour so any residual sub-pixel seam reads as board, not page.
        backgroundColor: DARK_SQUARE,
      },
      // The 1px same-colour outset shadow makes each square spill into the
      // hairline gaps left by react-chessboard's `1fr` grid + aspect-ratio
      // rounding, eliminating the white stripes between squares.
      darkSquareStyle: {
        backgroundColor: DARK_SQUARE,
        boxShadow: `0 0 0 1px ${DARK_SQUARE}`,
      },
      lightSquareStyle: {
        backgroundColor: LIGHT_SQUARE,
        boxShadow: `0 0 0 1px ${LIGHT_SQUARE}`,
      },

      // Coordinates: subtle, low-contrast, lichess/chessable feel. We only
      // recolour + bolden; the library keeps the default corner positioning.
      showNotation: true,
      darkSquareNotationStyle: { color: 'rgba(237, 214, 176, 0.7)', fontWeight: 600 },
      lightSquareNotationStyle: { color: 'rgba(120, 85, 55, 0.6)', fontWeight: 600 },
      alphaNotationStyle: { fontSize: '11px' },
      numericNotationStyle: { fontSize: '11px' },

      // Soft white ring on the hovered drop target instead of the default hard
      // black inset line.
      dropSquareStyle: { boxShadow: 'inset 0 0 0 3px rgba(255, 255, 255, 0.55)' },
      // Net drag lift ≈ 1.3 × 0.86 ≈ 1.12 (drag scale is on a separate wrapper).
      draggingPieceStyle: { transform: 'scale(1.3)', cursor: 'grabbing' as const },

      squareStyles: highlight ?? {},
      // Engine prediction arrows (controlled). Keep manual right-click arrow
      // drawing available too.
      arrows: arrows ?? [],
      onPieceDrop: ({
        sourceSquare,
        targetSquare,
      }: {
        piece: unknown
        sourceSquare: string
        targetSquare: string | null
      }) => {
        if (!targetSquare || !interactive) return false
        try {
          const game = new Chess(fen)
          const move = game.move({
            from: sourceSquare,
            to: targetSquare,
            promotion: 'q',
          })
          if (!move) return false
          const uci = move.from + move.to + (move.promotion ?? '')
          onMove(uci, game.fen())
        } catch {
          return false
        }
        // Board stays controlled by `fen`; the parent advances it on success.
        return false
      },
    }),
    [fen, orientation, highlight, arrows, interactive, onMove],
  )

  return <Chessboard options={options} />
}
