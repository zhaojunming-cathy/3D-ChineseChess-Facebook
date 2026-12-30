// Off-Main-Thread Xiangqi Tactical AI Web Worker — Guarantees 0ms Main Thread Frame Drops!
import { XiangqiEngine } from './xiangqi_engine.js';
import { findBestMove } from './ai_engine.js';

self.onmessage = (e) => {
  const { id, fen, depth = 3, personality = 'tactical', timeLimitMs = 550 } = e.data || {};
  try {
    const eng = new XiangqiEngine(fen);
    const res = findBestMove(eng, depth, personality, timeLimitMs);
    if (res && res.move) {
      const notation = eng.formatChineseNotation(res.move);
      self.postMessage({
        id,
        ok: true,
        score: res.score,
        notation,
        move: {
          fromCol: res.move.fromCol,
          fromRow: res.move.fromRow,
          toCol: res.move.toCol,
          toRow: res.move.toRow,
        },
      });
    } else {
      self.postMessage({ id, ok: true, move: null, score: 0, notation: '' });
    }
  } catch (err) {
    self.postMessage({ id, ok: false, error: String(err?.message || err) });
  }
};
