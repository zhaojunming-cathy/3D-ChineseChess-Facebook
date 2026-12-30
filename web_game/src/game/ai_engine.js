// Fast Tactical Alpha-Beta + Quiescence Xiangqi Search Engine with Personality Profiles
import { PIECE_VALUE } from './xiangqi_engine.js';

// Positional bonuses from Red's perspective (row 0 = Red back rank .. row 9 = Black back rank)
const PAWN_BONUS = [
  [0,  0,  0,  0,  0,  0,  0,  0,  0],
  [0,  0,  0,  0,  0,  0,  0,  0,  0],
  [0,  0,  0,  0,  0,  0,  0,  0,  0],
  [8,  0, 12,  0, 18,  0, 12,  0,  8],
  [14, 0, 22,  0, 28,  0, 22,  0, 14],
  [34, 42, 52, 62, 68, 62, 52, 42, 34],
  [48, 62, 76, 92, 98, 92, 76, 62, 48],
  [54, 72, 88,108,118,108, 88, 72, 54],
  [50, 68, 85,105,112,105, 85, 68, 50],
  [20, 30, 40, 50, 55, 50, 40, 30, 20],
];

const KNIGHT_BONUS = [
  [-20, -10,  0,  0,  0,  0,  0, -10, -20],
  [-10,   5, 12, 15,  8, 15, 12,   5, -10],
  [  0,  10, 24, 22, 26, 22, 24,  10,   0],
  [  4,  14, 22, 28, 30, 28, 22,  14,   4],
  [  8,  18, 28, 36, 38, 36, 28,  18,   8],
  [ 10,  22, 34, 44, 46, 44, 34,  22,  10],
  [ 12,  26, 40, 52, 54, 52, 40,  26,  12],
  [  8,  24, 42, 56, 48, 56, 42,  24,   8],
  [ -4,  16, 28, 38, 24, 38, 28,  16,  -4],
  [-18,  -8,  6, 12,  4, 12,  6,  -8, -18],
];

const CANNON_BONUS = [
  [ 4,  6, 10, 14, 18, 14, 10,  6,  4],
  [ 4,  8, 12, 14, 16, 14, 12,  8,  4],
  [ 8, 14, 18, 24, 32, 24, 18, 14,  8],
  [ 6, 10, 14, 20, 26, 20, 14, 10,  6],
  [ 6, 10, 16, 22, 28, 22, 16, 10,  6],
  [ 8, 12, 18, 24, 30, 24, 18, 12,  8],
  [10, 14, 20, 26, 34, 26, 20, 14, 10],
  [12, 18, 22, 28, 36, 28, 22, 18, 12],
  [10, 14, 16, 20, 24, 20, 16, 14, 10],
  [ 8, 12, 14, 18, 22, 18, 14, 12,  8],
];

const ROOK_BONUS = [
  [-6, 12, 10, 18, 16, 18, 10, 12, -6],
  [ 8, 16, 14, 22, 20, 22, 14, 16,  8],
  [ 6, 14, 12, 20, 18, 20, 12, 14,  6],
  [10, 18, 16, 24, 24, 24, 16, 18, 10],
  [14, 22, 20, 28, 28, 28, 20, 22, 14],
  [16, 24, 24, 30, 30, 30, 24, 24, 16],
  [20, 28, 28, 34, 36, 34, 28, 28, 20],
  [22, 30, 30, 38, 40, 38, 30, 30, 22],
  [24, 32, 32, 40, 44, 40, 32, 32, 24],
  [18, 26, 26, 34, 36, 34, 26, 26, 18],
];

function pstBonus(piece) {
  const r = piece.faction === 'red' ? piece.row : (9 - piece.row);
  const c = piece.col;
  if (piece.role === 'soldier') return PAWN_BONUS[r][c];
  if (piece.role === 'cavalry') return KNIGHT_BONUS[r][c];
  if (piece.role === 'cannoneer') return CANNON_BONUS[r][c];
  if (piece.role === 'chariot') return ROOK_BONUS[r][c];
  if (piece.role === 'guard' || piece.role === 'minister') return (r === 2 && c === 4) ? 16 : 4;
  if (piece.role === 'general') return (r === 0 && c === 4) ? 18 : 0;
  return 0;
}

export function evaluateBoard(engine, perspective = 'black', personality = 'tactical') {
  let score = 0;
  const atkBias = personality === 'aggressive' ? 1.25 : 1.0;

  for (const p of engine.pieces.values()) {
    let val = PIECE_VALUE[p.role] + pstBonus(p) * atkBias;
    if (p.faction === perspective) score += val;
    else score -= val;
  }
  return score;
}

function scoreMoveOrder(m) {
  let s = 0;
  if (m.captured) {
    s += 10 * PIECE_VALUE[m.captured.role] - PIECE_VALUE[m.piece.role] * 0.1;
  }
  if (m.piece.role === 'chariot' || m.piece.role === 'cannoneer' || m.piece.role === 'cavalry') s += 15;
  return s;
}

function doSimMove(engine, m) {
  const origTarget = engine.board[m.toRow][m.toCol];
  engine.board[m.fromRow][m.fromCol] = null;
  engine.board[m.toRow][m.toCol] = m.piece;
  m.piece.col = m.toCol;
  m.piece.row = m.toRow;
  if (origTarget) engine.pieces.delete(origTarget.id);
  return origTarget;
}

function undoSimMove(engine, m, origTarget) {
  m.piece.col = m.fromCol;
  m.piece.row = m.fromRow;
  engine.board[m.fromRow][m.fromCol] = m.piece;
  engine.board[m.toRow][m.toCol] = origTarget;
  if (origTarget) engine.pieces.set(origTarget.id, origTarget);
}

function quiescence(engine, alpha, beta, sideToMove, perspective, personality, qDepth = 2) {
  const standPat = evaluateBoard(engine, sideToMove, personality);
  if (qDepth <= 0) return standPat;
  if (standPat >= beta) return beta;
  if (standPat > alpha) alpha = standPat;

  const captures = engine.getAllLegalMoves(sideToMove).filter((m) => m.captured);
  captures.sort((a, b) => scoreMoveOrder(b) - scoreMoveOrder(a));

  const nextSide = sideToMove === 'red' ? 'black' : 'red';
  for (const m of captures) {
    const orig = doSimMove(engine, m);
    const val = -quiescence(engine, -beta, -alpha, nextSide, perspective, personality, qDepth - 1);
    undoSimMove(engine, m, orig);
    if (val >= beta) return beta;
    if (val > alpha) alpha = val;
  }
  return alpha;
}

function negamax(engine, depth, alpha, beta, sideToMove, perspective, personality, deadline) {
  if (Date.now() > deadline) {
    return evaluateBoard(engine, sideToMove, personality);
  }
  const legal = engine.getAllLegalMoves(sideToMove);
  if (legal.length === 0) {
    return -19000 - depth * 100; // checkmated or stalemated loses in Xiangqi!
  }
  if (depth <= 0) {
    return quiescence(engine, alpha, beta, sideToMove, perspective, personality, 2);
  }

  legal.sort((a, b) => scoreMoveOrder(b) - scoreMoveOrder(a));
  const nextSide = sideToMove === 'red' ? 'black' : 'red';
  let best = -Infinity;

  for (const m of legal) {
    const orig = doSimMove(engine, m);
    const val = -negamax(engine, depth - 1, -beta, -alpha, nextSide, perspective, personality, deadline);
    undoSimMove(engine, m, orig);

    if (val > best) best = val;
    if (val > alpha) alpha = val;
    if (alpha >= beta) break;
  }
  return best;
}

export function findBestMove(engine, maxDepth = 3, personality = 'tactical', timeLimitMs = 650) {
  const faction = engine.turn;
  const legal = engine.getAllLegalMoves(faction);
  if (legal.length === 0) return null;
  if (legal.length === 1) return legal[0];

  legal.sort((a, b) => scoreMoveOrder(b) - scoreMoveOrder(a));
  const deadline = Date.now() + timeLimitMs;
  const nextSide = faction === 'red' ? 'black' : 'red';

  let bestMove = legal[0];
  let bestScore = -Infinity;

  // Iterative deepening up to maxDepth
  for (let d = 1; d <= maxDepth; d++) {
    if (Date.now() > deadline && d > 1) break;
    let curBest = legal[0];
    let curBestVal = -Infinity;
    let alpha = -Infinity;
    const beta = Infinity;

    for (const m of legal) {
      const orig = doSimMove(engine, m);
      // Playful novice stage adds slight human jitter at depth 1-2
      const jitter = (personality === 'playful' && d <= 2) ? (Math.random() * 28 - 14) : 0;
      const val = -negamax(engine, d - 1, -beta, -alpha, nextSide, faction, personality, deadline) + jitter;
      undoSimMove(engine, m, orig);

      if (val > curBestVal) {
        curBestVal = val;
        curBest = m;
      }
      if (val > alpha) alpha = val;
    }

    if (Date.now() <= deadline || d === 1) {
      bestMove = curBest;
      bestScore = curBestVal;
      // Put PV move first for next depth!
      const idx = legal.indexOf(bestMove);
      if (idx > 0) {
        legal.splice(idx, 1);
        legal.unshift(bestMove);
      }
    }
  }

  return { move: bestMove, score: Math.round(bestScore) };
}
