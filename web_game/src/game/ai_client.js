// Non-blocking Promise wrapper around ai.worker.js (with inline fallback for Node unit tests)
import { XiangqiEngine } from './xiangqi_engine.js';
import { findBestMove } from './ai_engine.js';

let workerInstance = null;
let reqSeq = 1;
const pending = new Map();

function getWorker() {
  if (typeof Worker === 'undefined') return null;
  if (!workerInstance) {
    workerInstance = new Worker(new URL('./ai.worker.js', import.meta.url), { type: 'module' });
    workerInstance.onmessage = (e) => {
      const { id, ...payload } = e.data || {};
      const resolver = pending.get(id);
      if (resolver) {
        pending.delete(id);
        resolver(payload);
      }
    };
  }
  return workerInstance;
}

export async function computeBestMoveAsync(fen, depth = 3, personality = 'tactical', timeLimitMs = 550) {
  const w = getWorker();
  if (!w) {
    const eng = new XiangqiEngine(fen);
    const res = findBestMove(eng, depth, personality, timeLimitMs);
    return res?.move
      ? {
          ok: true,
          score: res.score,
          notation: eng.formatChineseNotation(res.move),
          move: {
            fromCol: res.move.fromCol,
            fromRow: res.move.fromRow,
            toCol: res.move.toCol,
            toRow: res.move.toRow,
          },
        }
      : { ok: true, move: null };
  }
  const id = reqSeq++;
  return new Promise((resolve) => {
    pending.set(id, resolve);
    w.postMessage({ id, fen, depth, personality, timeLimitMs });
  });
}
