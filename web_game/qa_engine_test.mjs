import assert from 'node:assert/strict';
import { XiangqiEngine, INITIAL_FEN, ENDGAME_PUZZLES } from './src/game/xiangqi_engine.js';
import { findBestMove } from './src/game/ai_engine.js';

console.log('=== [QA Suite 1] Xiangqi Rules, Special Mechanics & AI Engine Audit ===');

// 1. Standard 32-piece initial setup & opening move count
const eng = new XiangqiEngine(INITIAL_FEN);
assert.equal(eng.pieces.size, 32, 'Initial board must have 32 pieces');
const redOpeningMoves = eng.getAllLegalMoves('red');
assert.equal(redOpeningMoves.length, 44, `Standard Xiangqi opening must have exactly 44 legal moves, got ${redOpeningMoves.length}`);
console.log('✓ Initial 32-piece setup & exact 44 legal opening moves verified');

// 2. Central Cannon Opening (炮二平五: col 7, row 2 -> col 4, row 2) + Cannon Capture with Screen (炮五进四: col 4, row 2 -> col 4, row 6 over Red Pawn at col 4, row 3!)
const m1 = eng.executeMove(7, 2, 4, 2);
assert.ok(m1, '炮二平五 must be legal');
assert.equal(m1.notation, '炮二平五');

// Black replies 馬8進7 (col 7, row 9 -> col 6, row 7)
const m2 = eng.executeMove(7, 9, 6, 7);
assert.ok(m2, '馬8進7 must be legal');

// Red Cannon captures Black central pawn across Red's own central pawn screen!
const m3 = eng.executeMove(4, 2, 4, 6);
assert.ok(m3 && m3.captured, '炮五进四 screen-jump capture must succeed');
assert.ok(m3.screenPieceId, 'screenPieceId (炮架) must be recorded for 3D cowering animation');
// Empty-head cannon at (4,6) has 0 screens to (4,9), so NOT check yet!
assert.equal(m3.deliversCheck, false, 'Empty-head cannon with 0 screens between (4,6) and (4,9) must not false-check');
assert.equal(m3.comboCount, 1, 'Combo count must increment on capture');
console.log('✓ Cannon screen-jump capture (炮架 ID), Empty-Head Cannon rule, Chinese notation & Combo verified');

// 3. Undo exact restoration check
eng.undo();
eng.undo();
eng.undo();
assert.equal(eng.pieces.size, 32, 'Undo 3 plies must restore all 32 pieces');
assert.equal(eng.turn, 'red');
console.log('✓ Multi-ply Undo state restoration verified');

// 4. Flying General prohibition test
const fgEng = new XiangqiEngine('4k4/9/9/9/9/9/9/9/9/3R1K3 w - - 0 1');
// Red K at (5,0) cannot move to (4,0) because Black k is at (4,9) on open file 4!
const kPiece = fgEng.board[0][5];
const kMoves = fgEng.getLegalMovesForPiece(kPiece);
assert.equal(kMoves.some((m) => m.toCol === 4 && m.toRow === 0), false, 'Flying General illegal move must be filtered out');
console.log('✓ Flying General (飞将) legal move filter verified');

// 5. Audit all 6 Classical Endgame Puzzles & AI Solver
for (const pz of ENDGAME_PUZZLES) {
  const pe = new XiangqiEngine(pz.fen);
  assert.equal(pe.isInCheck('black'), false, `Puzzle ${pz.id} must not start with Black already in check`);
  const moves = pe.getAllLegalMoves('red');
  assert.ok(moves.length > 0, `Puzzle ${pz.id} must have legal Red moves`);
  const t0 = Date.now();
  const best = findBestMove(pe, 4, 'tactical', 500);
  const dt = Date.now() - t0;
  assert.ok(best && best.move, `AI must find best move for ${pz.id}`);
  console.log(`✓ ${pz.title}: ${moves.length} legal moves, AI recommends [${pe.formatChineseNotation(best.move)}] (eval=${best.score}, ${dt}ms)`);
}

console.log('=== ALL ENGINE & ENDGAME QA ASSERTIONS PASSED (100%) ===');
