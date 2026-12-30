// Complete Legal Chinese Chess (Xiangqi) Rules Engine, Move Notation, Campaign & Endgame Library
// Board coordinate convention matching our 3D Blender Stage_Diorama:
//   col: 0..8 (West/Left -4.0m to East/Right +4.0m; Red's Nine-File 9..1 from left to right)
//   row: 0..9 (row 0 = Red bottom back rank Y=-4.75; row 4 = Red riverbank; row 5 = Black riverbank; row 9 = Black top back rank Y=+4.75)

export const INITIAL_FEN = 'rnbakabnr/9/1c5c1/p1p1p1p1p/9/9/P1P1P1P1P/1C5C1/9/RNBAKABNR w - - 0 1';

export const CHAR_TO_ROLE = {
  k: 'general', a: 'guard', b: 'minister', r: 'chariot', n: 'cavalry', c: 'cannoneer', p: 'soldier',
  K: 'general', A: 'guard', B: 'minister', R: 'chariot', N: 'cavalry', C: 'cannoneer', P: 'soldier',
};

export const ROLE_TO_FEN = {
  red:   { general: 'K', guard: 'A', minister: 'B', chariot: 'R', cavalry: 'N', cannoneer: 'C', soldier: 'P' },
  black: { general: 'k', guard: 'a', minister: 'b', chariot: 'r', cavalry: 'n', cannoneer: 'c', soldier: 'p' },
};

export const ROLE_CN = {
  red:   { general: '帥', guard: '仕', minister: '相', chariot: '車', cavalry: '馬', cannoneer: '炮', soldier: '兵' },
  black: { general: '將', guard: '士', minister: '象', chariot: '車', cavalry: '馬', cannoneer: '炮', soldier: '卒' },
};

export const PIECE_VALUE = {
  general: 10000,
  chariot: 920,
  cannoneer: 460,
  cavalry: 430,
  minister: 210,
  guard: 210,
  soldier: 120,
};

export const SELECT_VOICE_LINES = {
  general:   ['三军听令，稳守中宫！', '本帅亲自督战！', '旗鼓所向，寸土不让！'],
  guard:     ['双刀在手，贴身护驾！', '九宫禁地，休想踏入半步！'],
  minister:  ['金瓜重锤，护我河山！', '飞象镇中流，稳如泰山！'],
  chariot:   ['双轮破阵，挡我者碎！', '铁甲战车，一往无前！'],
  cavalry:   ['机关战马齿轮已满，跃马扬枪！', '纵横八方，看我踏破敌营！'],
  cannoneer: ['引线已燃——谁来做我的炮架？', '虎蹲重炮就位，隔山打牛！'],
  soldier:   ['过河卒子，绝不回头！', '小卒虽小，亦敢刺大车！'],
};

export const CAMPAIGN_STAGES = [
  {
    id: 'stage_spring',
    title: '第一幕 · 春 · 桃林初试',
    season: 'spring',
    bossName: '桃林醉棋童',
    bossTitle: '梨园春台守关人',
    depth: 2,
    personality: 'playful',
    fen: INITIAL_FEN,
    introLine: '嘻嘻，春风吹得桃花落，客官敢跟小爷比划两招机关木偶棋吗？',
    systemPrompt: '你是中国象棋戏台第一关守关Boss「桃林醉棋童」，性格古灵精怪、活泼顽皮，喜欢用戏曲俏皮话和桃花酒作比喻。每次用1到2句简短生动的中文台词（不超过42字）回应棋局变化。',
  },
  {
    id: 'stage_summer',
    title: '第二幕 · 夏 · 怒涛水寨',
    season: 'summer',
    bossName: '江东周都督',
    bossTitle: '怒涛水师大都督',
    depth: 3,
    personality: 'tactical',
    fen: INITIAL_FEN,
    introLine: '大江怒涛拍岸，惊雷将至！且看阁下如何破我水寨屏风马阵！',
    systemPrompt: '你是中国象棋戏台第二关守关Boss「江东周都督」，儒雅自信、深谙水战兵法与火攻隔山打炮之术。每次用1到2句富有三国名将风范的中文台词（不超过45字）点评或挑衅。',
  },
  {
    id: 'stage_autumn',
    title: '第三幕 · 秋 · 塞外烽烟',
    season: 'autumn',
    bossName: '西楚霸王魂',
    bossTitle: '烽火连营破阵王',
    depth: 3,
    personality: 'aggressive',
    fen: INITIAL_FEN,
    introLine: '秋风卷黄沙，战车踏边关！拿出真本事，莫让本王三合斩落帅旗！',
    systemPrompt: '你是中国象棋戏台第三关守关Boss「西楚霸王魂」，霸气狂傲、崇尚重车跃马正面硬刚。每次用1到2句豪迈霸道的京剧霸王腔调台词（不超过45字）回应玩家。',
  },
  {
    id: 'stage_winter',
    title: '第四幕 · 冬 · 冰封雁门',
    season: 'winter',
    bossName: '镇北老元帅',
    bossTitle: '风雪雁门绝世宗师',
    depth: 4,
    personality: 'master',
    fen: INITIAL_FEN,
    introLine: '楚河冰封三尺，老夫镇守雁门四十载，能在风雪中破我九宫者寥寥无几。',
    systemPrompt: '你是中国象棋终极关Boss「镇北老元帅」，沉稳老辣、威严深不可测的棋道宗师。每次用1到2句苍劲有力、一针见血的宗师中文台词（不超过45字）指点或震慑玩家。',
  },
];

export const ENDGAME_PUZZLES = [
  {
    id: 'eg_1',
    title: '残局一 · 双车错杀',
    difficulty: '★☆☆☆ 入门爽局',
    season: 'spring',
    goalMoves: 3,
    desc: '红方双车已逼近黑方九宫侧翼，利用高低双车交替沉底将军，两步之内摧毁乌木帅旗！',
    fen: '3aka3/1R7/2R6/9/9/9/9/9/9/3K5 w - - 0 1',
  },
  {
    id: 'eg_2',
    title: '残局二 · 中炮铁门栓',
    difficulty: '★★☆☆ 经典杀法',
    season: 'summer',
    goalMoves: 3,
    desc: '红方中炮遥指黑方中士，平兵闪击或重车沉底强破肋道，打出威震梨园的「铁门栓」绝杀！',
    fen: '4ka3/r3a4/9/9/4P4/3R5/9/4C4/9/5K3 w - - 0 1',
  },
  {
    id: 'eg_3',
    title: '残局三 · 马后炮绝响',
    difficulty: '★★☆☆ 连环妙手',
    season: 'autumn',
    goalMoves: 3,
    desc: '跃马踏入挂角禁区锁死黑将退路，再架起虎蹲重炮隔山轰杀！',
    fen: '2baka3/9/9/5N2R/9/9/9/4C4/9/3K5 w - - 0 1',
  },
  {
    id: 'eg_4',
    title: '残局四 · 重炮叠翠',
    difficulty: '★★☆☆ 火器连击',
    season: 'summer',
    goalMoves: 3,
    desc: '平炮架入中路一线发威，双炮叠翠连环轰击，黑方纵有重车亦难救驾！',
    fen: '3aka3/9/r8/4P4/9/2C6/9/9/1C7/3K5 w - - 0 1',
  },
  {
    id: 'eg_5',
    title: '残局五 · 过河三卒破城',
    difficulty: '★★★☆ 以弱胜强',
    season: 'autumn',
    goalMoves: 5,
    desc: '三个戴斗笠的过河红兵闯入九宫腹地，看小卒如何手刃黑将！',
    fen: '4k4/3a1P3/3PP4/9/8r/9/9/9/9/3K5 w - - 0 1',
  },
  {
    id: 'eg_6',
    title: '残局六 · 弃车跃马破冰关',
    difficulty: '★★★★ 宗师冷着',
    season: 'winter',
    goalMoves: 5,
    desc: '黑方士象全守备森严，唯有大刀阔斧弃车破中士、金马挂角方能一剑封喉！',
    fen: '2baka1b1/4a4/6N2/1r2R4/9/9/9/9/4C4/4K4 w - - 0 1',
  },
];

const CN_NUM = ['一', '二', '三', '四', '五', '六', '七', '八', '九'];
const FW_NUM = ['１', '２', '３', '４', '５', '６', '７', '８', '９'];

export class XiangqiEngine {
  constructor(fen = INITIAL_FEN) {
    this.nextId = 1;
    this.loadFEN(fen);
  }

  loadFEN(fen = INITIAL_FEN) {
    this.board = Array.from({ length: 10 }, () => Array(9).fill(null));
    this.pieces = new Map();
    this.history = [];
    this.combo = { red: 0, black: 0 };
    this.initialFen = fen;

    const parts = fen.trim().split(/\s+/);
    const rows = parts[0].split('/');
    this.turn = (parts[1] === 'b') ? 'black' : 'red';

    // FEN starts from rank 9 (Black back rank) down to rank 0 (Red back rank)
    for (let fenIdx = 0; fenIdx < 10; fenIdx++) {
      const row = 9 - fenIdx;
      const line = rows[fenIdx] || '9';
      let col = 0;
      for (const ch of line) {
        if (ch >= '1' && ch <= '9') {
          col += parseInt(ch, 10);
        } else if (CHAR_TO_ROLE[ch]) {
          const faction = (ch === ch.toUpperCase()) ? 'red' : 'black';
          const role = CHAR_TO_ROLE[ch];
          const piece = {
            id: `p_${this.nextId++}`,
            faction,
            role,
            cn: ROLE_CN[faction][role],
            col,
            row,
          };
          this.board[row][col] = piece;
          this.pieces.set(piece.id, piece);
          col++;
        }
      }
    }
  }

  toFEN() {
    const rows = [];
    for (let row = 9; row >= 0; row--) {
      let line = '';
      let empty = 0;
      for (let col = 0; col < 9; col++) {
        const p = this.board[row][col];
        if (!p) {
          empty++;
        } else {
          if (empty > 0) { line += empty; empty = 0; }
          line += ROLE_TO_FEN[p.faction][p.role];
        }
      }
      if (empty > 0) line += empty;
      rows.push(line);
    }
    return `${rows.join('/')} ${this.turn === 'red' ? 'w' : 'b'} - - 0 ${Math.floor(this.history.length / 2) + 1}`;
  }

  inBounds(col, row) {
    return col >= 0 && col < 9 && row >= 0 && row < 10;
  }

  inPalace(faction, col, row) {
    if (col < 3 || col > 5) return false;
    return faction === 'red' ? (row >= 0 && row <= 2) : (row >= 7 && row <= 9);
  }

  findGeneral(faction) {
    for (let r = (faction === 'red' ? 0 : 7); r <= (faction === 'red' ? 2 : 9); r++) {
      for (let c = 3; c <= 5; c++) {
        const p = this.board[r][c];
        if (p && p.faction === faction && p.role === 'general') return p;
      }
    }
    for (const p of this.pieces.values()) {
      if (p.faction === faction && p.role === 'general') return p;
    }
    return null;
  }

  generalsFacingEachOther() {
    const rg = this.findGeneral('red');
    const bg = this.findGeneral('black');
    if (!rg || !bg || rg.col !== bg.col) return false;
    for (let r = rg.row + 1; r < bg.row; r++) {
      if (this.board[r][rg.col]) return false;
    }
    return true;
  }

  getPseudoMovesForPiece(piece) {
    const moves = [];
    const { col, row, faction, role } = piece;

    const tryPush = (tc, tr, extra = null) => {
      if (!this.inBounds(tc, tr)) return;
      const target = this.board[tr][tc];
      if (!target || target.faction !== faction) {
        moves.push({ fromCol: col, fromRow: row, toCol: tc, toRow: tr, piece, captured: target || null, ...extra });
      }
    };

    if (role === 'general') {
      for (const [dc, dr] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) {
        const tc = col + dc, tr = row + dr;
        if (this.inPalace(faction, tc, tr)) tryPush(tc, tr);
      }
      // Flying general direct capture check
      const enemyGen = this.findGeneral(faction === 'red' ? 'black' : 'red');
      if (enemyGen && enemyGen.col === col) {
        let clear = true;
        const r0 = Math.min(row, enemyGen.row), r1 = Math.max(row, enemyGen.row);
        for (let r = r0 + 1; r < r1; r++) {
          if (this.board[r][col]) { clear = false; break; }
        }
        if (clear) tryPush(enemyGen.col, enemyGen.row, { isFlyingGeneral: true });
      }
    } else if (role === 'guard') {
      for (const [dc, dr] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const tc = col + dc, tr = row + dr;
        if (this.inPalace(faction, tc, tr)) tryPush(tc, tr);
      }
    } else if (role === 'minister') {
      for (const [dc, dr] of [[2, 2], [2, -2], [-2, 2], [-2, -2]]) {
        const tc = col + dc, tr = row + dr;
        if (!this.inBounds(tc, tr)) continue;
        // Cannot cross Chu River
        if (faction === 'red' && tr > 4) continue;
        if (faction === 'black' && tr < 5) continue;
        // Blocking elephant eye (塞象眼)
        if (this.board[row + dr / 2][col + dc / 2]) continue;
        tryPush(tc, tr);
      }
    } else if (role === 'cavalry') {
      const steps = [
        [0, 1, -1, 2], [0, 1, 1, 2],
        [0, -1, -1, -2], [0, -1, 1, -2],
        [1, 0, 2, 1], [1, 0, 2, -1],
        [-1, 0, -2, 1], [-1, 0, -2, -1],
      ];
      for (const [lc, lr, dc, dr] of steps) {
        if (!this.inBounds(col + lc, row + lr)) continue;
        // Hobbling horse leg (别马腿)
        if (this.board[row + lr][col + lc]) continue;
        tryPush(col + dc, row + dr);
      }
    } else if (role === 'chariot') {
      for (const [dc, dr] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) {
        let tc = col + dc, tr = row + dr;
        while (this.inBounds(tc, tr)) {
          const t = this.board[tr][tc];
          if (!t) {
            moves.push({ fromCol: col, fromRow: row, toCol: tc, toRow: tr, piece, captured: null });
          } else {
            if (t.faction !== faction) {
              moves.push({ fromCol: col, fromRow: row, toCol: tc, toRow: tr, piece, captured: t });
            }
            break;
          }
          tc += dc; tr += dr;
        }
      }
    } else if (role === 'cannoneer') {
      for (const [dc, dr] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) {
        let tc = col + dc, tr = row + dr;
        let screenPiece = null;
        while (this.inBounds(tc, tr)) {
          const t = this.board[tr][tc];
          if (!screenPiece) {
            if (!t) {
              moves.push({ fromCol: col, fromRow: row, toCol: tc, toRow: tr, piece, captured: null });
            } else {
              screenPiece = t; // Found cannon mount (炮架)!
            }
          } else if (t) {
            if (t.faction !== faction) {
              moves.push({
                fromCol: col, fromRow: row, toCol: tc, toRow: tr,
                piece, captured: t,
                screenPieceId: screenPiece.id,
                screenCol: screenPiece.col,
                screenRow: screenPiece.row,
              });
            }
            break;
          }
          tc += dc; tr += dr;
        }
      }
    } else if (role === 'soldier') {
      const fwd = faction === 'red' ? 1 : -1;
      tryPush(col, row + fwd);
      const crossedRiver = faction === 'red' ? (row >= 5) : (row <= 4);
      if (crossedRiver) {
        tryPush(col - 1, row);
        tryPush(col + 1, row);
      }
    }

    return moves;
  }

  isInCheck(faction) {
    const gen = this.findGeneral(faction);
    if (!gen) return true;
    if (this.generalsFacingEachOther()) return true;
    const enemy = faction === 'red' ? 'black' : 'red';
    for (const p of this.pieces.values()) {
      if (p.faction !== enemy) continue;
      const pmoves = this.getPseudoMovesForPiece(p);
      for (const m of pmoves) {
        if (m.toCol === gen.col && m.toRow === gen.row) return true;
      }
    }
    return false;
  }

  getLegalMovesForPiece(piece) {
    if (!piece) return [];
    const pseudo = this.getPseudoMovesForPiece(piece);
    const legal = [];
    for (const m of pseudo) {
      // Simulate on board cleanly
      const origTarget = this.board[m.toRow][m.toCol];
      this.board[m.fromRow][m.fromCol] = null;
      this.board[m.toRow][m.toCol] = piece;
      piece.col = m.toCol;
      piece.row = m.toRow;
      if (origTarget) this.pieces.delete(origTarget.id);

      const inChk = this.isInCheck(piece.faction);

      // Revert
      piece.col = m.fromCol;
      piece.row = m.fromRow;
      this.board[m.fromRow][m.fromCol] = piece;
      this.board[m.toRow][m.toCol] = origTarget;
      if (origTarget) this.pieces.set(origTarget.id, origTarget);

      if (!inChk) legal.push(m);
    }
    return legal;
  }

  getAllLegalMoves(faction = this.turn) {
    const all = [];
    for (const p of this.pieces.values()) {
      if (p.faction === faction) {
        all.push(...this.getLegalMovesForPiece(p));
      }
    }
    return all;
  }

  formatChineseNotation(move) {
    const p = move.piece;
    const isRed = p.faction === 'red';
    const numArr = isRed ? CN_NUM : FW_NUM;
    const srcFileIdx = isRed ? (8 - move.fromCol) : move.fromCol;
    const dstFileIdx = isRed ? (8 - move.toCol) : move.toCol;
    const dr = isRed ? (move.toRow - move.fromRow) : (move.fromRow - move.toRow);

    let actionWord = '平';
    let targetLabel = numArr[dstFileIdx];
    if (dr !== 0) {
      actionWord = dr > 0 ? '進' : '退';
      if (p.role === 'cavalry' || p.role === 'guard' || p.role === 'minister') {
        targetLabel = numArr[dstFileIdx];
      } else {
        targetLabel = numArr[Math.abs(dr) - 1];
      }
    }
    return `${p.cn}${numArr[srcFileIdx]}${actionWord}${targetLabel}`;
  }

  executeMove(fromCol, fromRow, toCol, toRow) {
    const piece = this.board[fromRow]?.[fromCol];
    if (!piece || piece.faction !== this.turn) return null;
    const legal = this.getLegalMovesForPiece(piece);
    const match = legal.find((m) => m.toCol === toCol && m.toRow === toRow);
    if (!match) return null;

    const notation = this.formatChineseNotation(match);
    const prevCombo = { ...this.combo };
    const captured = match.captured;

    this.board[fromRow][fromCol] = null;
    this.board[toRow][toCol] = piece;
    piece.col = toCol;
    piece.row = toRow;
    if (captured) this.pieces.delete(captured.id);

    const moverFaction = piece.faction;
    const nextFaction = moverFaction === 'red' ? 'black' : 'red';
    this.turn = nextFaction;

    const deliversCheck = this.isInCheck(nextFaction);
    const enemyReplies = this.getAllLegalMoves(nextFaction);
    const isGameOver = enemyReplies.length === 0;
    const isCheckmate = isGameOver && deliversCheck;
    const isStalemate = isGameOver && !deliversCheck;

    // Update Combo counter (consecutive captures or checks by this faction!)
    if (captured || deliversCheck) {
      this.combo[moverFaction] += 1;
    } else {
      this.combo[moverFaction] = 0;
    }

    const isMajorCapture = Boolean(captured && PIECE_VALUE[captured.role] >= 430);
    const isUnderdogKill = Boolean(captured && PIECE_VALUE[piece.role] < PIECE_VALUE[captured.role] - 250);
    const isEpicCutscene = Boolean(
      isCheckmate || isUnderdogKill || isMajorCapture || this.combo[moverFaction] >= 2 || (deliversCheck && captured)
    );

    const record = {
      ...match,
      notation,
      moverFaction,
      deliversCheck,
      isCheckmate,
      isStalemate,
      isGameOver,
      winner: isGameOver ? moverFaction : null,
      comboCount: this.combo[moverFaction],
      prevCombo,
      isMajorCapture,
      isUnderdogKill,
      isEpicCutscene,
    };
    this.history.push(record);
    return record;
  }

  undo() {
    if (this.history.length === 0) return null;
    const last = this.history.pop();
    const { piece, fromCol, fromRow, toCol, toRow, captured, moverFaction, prevCombo } = last;
    this.board[toRow][toCol] = captured || null;
    this.board[fromRow][fromCol] = piece;
    piece.col = fromCol;
    piece.row = fromRow;
    if (captured) {
      captured.col = toCol;
      captured.row = toRow;
      this.pieces.set(captured.id, captured);
    }
    this.turn = moverFaction;
    this.combo = { ...prevCombo };
    return last;
  }
}
