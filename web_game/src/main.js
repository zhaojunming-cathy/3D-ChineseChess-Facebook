import * as THREE from 'three';
import {
  XiangqiEngine,
  INITIAL_FEN,
  CAMPAIGN_STAGES,
  ENDGAME_PUZZLES,
  SELECT_VOICE_LINES,
} from './game/xiangqi_engine.js';
import { computeBestMoveAsync } from './game/ai_client.js';
import { pickInstantBanter, fetchDeepSeekBossDialogue } from './game/deepseek_boss.js';
import { OperaAudioEngine } from './audio/opera_audio.js';
import { StageDirector } from './scene/stage_director.js';

const CODEX_LORE = {
  general: {
    titleRed: '九五帥印 · 提線主帥',
    titleBlack: '鎮北玄甲 · 烏木元帥',
    desc: '京剧俊扮老生/花脸金纹脸谱，头戴紫金帅盔与双翎雉尾，背插四面帅字护背靠旗，39根骨骼驱动活嘴下颌与独立双目。',
  },
  guard: {
    titleRed: '九宮雙刃 · 朱漆貼身仕',
    titleBlack: '玄鐵護衛 · 烏木九宮士',
    desc: '刀马旦/武生束冠造型，双手执梨园双短刃护卫九宫中枢，转身劈砍灵动迅捷。',
  },
  minister: {
    titleRed: '鎮河金瓜 · 描金宰相',
    titleBlack: '玄武重錘 · 鎮江太師象',
    desc: '净角重臣花脸，手持双柄金瓜重锤坐镇楚河岸线，飞象落阵如泰山压顶。',
  },
  chariot: {
    titleRed: '烈焰雙輪 · 破陣重車將',
    titleBlack: '黑風鐵輪 · 陷陣戰車尉',
    desc: '烈火红净脸谱，双臂装配可旋转机关战车铁轮与撞角，长驱直入势不可挡。',
  },
  cavalry: {
    titleRed: '赤兔齒輪 · 躍馬武生騎',
    titleBlack: '烏騅發條 · 踏營鐵騎將',
    desc: '48根骨骼复合骑乘结构，跨下发条机关木马四蹄联动腾跃，越子踏阵长枪挑敌。',
  },
  cannoneer: {
    titleRed: '轟天虎蹲 · 火器神炮手',
    titleBlack: '玄雷銅炮 · 隔山重炮兵',
    desc: '武丑灵动造型，肩扛黄铜虎蹲火炮，借炮架凌空轰出火球炸散敌阵木偶。',
  },
  soldier: {
    titleRed: '過河無悔 · 竹笠紅營兵',
    titleBlack: '鐵甲前鋒 · 寒江烏木卒',
    desc: '头戴编织竹斗笠的梨园武丑小卒，过河之后横戈跃进，亦敢以弱胜强刺杀重车！',
  },
};

const SEASON_LABELS = {
  spring: '🌸 春 · 桃源晴昼',
  summer: '🌿 夏 · 烟雨荷风',
  autumn: '🍁 秋 · 金风晚照',
  winter: '❄️ 冬 · 瑞雪霁晴',
};

const audio = new OperaAudioEngine();
const engine = new XiangqiEngine(INITIAL_FEN);

let activeScreen = 'lobby'; // 'lobby' | 'battle' | 'museum'
let currentMode = 'campaign'; // 'campaign' | 'endgame' | 'pvp'
let stageIdx = 0;
let puzzleIdx = 0;
let selectedPiece = null;
let legalMovesForSelected = [];
let pendingCoachMove = null;
let activeBubble = null;
let matchGeneration = 0; // Cancels stale async Worker replies on restart/mode switch

let museumRole = 'general';
let museumFaction = 'red';
let museumFocusFace = false;

const canvasEl = document.getElementById('stage-canvas');
const bubbleEl = document.getElementById('unit-bubble');
const cutBannerEl = document.getElementById('cutscene-banner');

const director = new StageDirector(canvasEl, audio, {
  onPieceClicked: handlePieceClicked,
  onSquareClicked: handleSquareClicked,
  onUnitSpeechBubble: showUnitBubble,
});

// --- UI Screen & Modal Navigation ---

function switchScreen(screenName) {
  activeScreen = screenName;
  document.getElementById('lobby-screen').classList.toggle('hidden', screenName !== 'lobby');
  document.getElementById('battle-hud').classList.toggle('hidden', screenName !== 'battle');
  document.getElementById('codex-hud').classList.toggle('hidden', screenName !== 'museum');
  document.getElementById('btn-cam-reset').classList.toggle('hidden', screenName === 'lobby');

  if (screenName === 'lobby') {
    matchGeneration++;
    director.setMuseumMode(false);
    engine.loadFEN(INITIAL_FEN);
    director.syncBoardPieces(engine);
    director.setLobbyOrbitMode(true);
  } else if (screenName === 'museum') {
    matchGeneration++;
    director.setLobbyOrbitMode(false);
    director.setMuseumMode(true, museumRole, museumFaction);
    updateCodexLorePlaque();
  } else {
    director.setMuseumMode(false);
    director.setLobbyOrbitMode(false);
  }
}

function openModal(id) {
  audio.playWoodClapper(820);
  document.getElementById(id).classList.remove('hidden');
}

function closeModal(id) {
  document.getElementById(id).classList.add('hidden');
}

function buildCampaignAndEndgameCards() {
  const campGrid = document.getElementById('campaign-cards-grid');
  campGrid.innerHTML = '';
  CAMPAIGN_STAGES.forEach((st, idx) => {
    const stars = '★'.repeat(idx + 1) + '☆'.repeat(4 - (idx + 1));
    const card = document.createElement('button');
    card.className = 'stage-scroll-card';
    card.dataset.season = st.season;
    card.innerHTML = `
      <div>
        <div class="stage-card-top">
          <span class="stage-season-tag">${SEASON_LABELS[st.season]}</span>
          <span class="stage-stars">${stars}</span>
        </div>
        <div class="stage-boss-title">${st.bossName}</div>
        <div class="stage-chapter-sub">${st.title} · ${st.bossTitle}</div>
        <p class="stage-quote">“${st.introLine}”</p>
      </div>
      <div class="stage-enter-btn">登台迎戰 ▸</div>
    `;
    card.addEventListener('click', () => {
      stageIdx = idx;
      currentMode = 'campaign';
      closeModal('campaign-modal');
      audio.playOperaGong(false);
      switchScreen('battle');
      startCurrentMatch();
    });
    campGrid.appendChild(card);
  });

  const egGrid = document.getElementById('endgame-cards-grid');
  egGrid.innerHTML = '';
  const numerals = ['卷一', '卷二', '卷三', '卷四', '卷五', '卷六'];
  ENDGAME_PUZZLES.forEach((pz, idx) => {
    const card = document.createElement('button');
    card.className = 'puzzle-tome-card';
    card.innerHTML = `
      <div>
        <div class="stage-card-top">
          <span class="cinnabar-seal">${numerals[idx] || `卷${idx + 1}`}</span>
          <span class="stage-stars">${pz.difficulty}</span>
        </div>
        <div class="puzzle-name">${pz.title.split('·')[1]?.trim() || pz.title}</div>
        <p class="puzzle-desc">${pz.desc}</p>
      </div>
      <div class="stage-enter-btn">紅先破陣（${pz.goalMoves}合）▸</div>
    `;
    card.addEventListener('click', () => {
      puzzleIdx = idx;
      currentMode = 'endgame';
      closeModal('endgame-modal');
      audio.playOperaGong(false);
      switchScreen('battle');
      startCurrentMatch();
    });
    egGrid.appendChild(card);
  });
}

// --- HUD & Theatrical Feedback ---

function showUnitBubble(pieceId, text, durationMs = 2200) {
  activeBubble = { pieceId, text, expireAt: performance.now() + durationMs };
  bubbleEl.textContent = text;
  bubbleEl.classList.remove('hidden');
}

function showCutsceneBanner(title, subtitle, durationMs = 1750) {
  document.getElementById('cut-title').textContent = title;
  document.getElementById('cut-sub').textContent = subtitle;
  cutBannerEl.classList.remove('hidden');
  clearTimeout(showCutsceneBanner._t);
  showCutsceneBanner._t = setTimeout(() => cutBannerEl.classList.add('hidden'), durationMs);
}

function getActiveStageConfig() {
  if (currentMode === 'campaign') return CAMPAIGN_STAGES[stageIdx];
  if (currentMode === 'endgame') {
    const pz = ENDGAME_PUZZLES[puzzleIdx];
    return {
      bossName: '梨园残局谱师',
      bossTitle: pz.difficulty,
      personality: 'master',
      depth: 3,
      season: pz.season,
      systemPrompt: '你是梨园古谱残局护法宗师，用1-2句精炼的京剧武师口吻（38字以内）点评玩家的残局破阵招法。',
    };
  }
  return null;
}

function syncSeasonButtons(seasonKey) {
  document.querySelectorAll('.season-gem').forEach((b) => {
    b.classList.toggle('active', b.dataset.season === seasonKey);
  });
}

function setBossDialogue(text, isLiveDeepSeek = false) {
  const strip = document.getElementById('boss-speech-strip');
  if (currentMode === 'pvp') {
    strip.classList.add('hidden');
    return;
  }
  strip.classList.remove('hidden');
  document.getElementById('boss-dialogue').textContent = `“${text}”`;
  const tag = document.getElementById('ai-source-tag');
  tag.textContent = isLiveDeepSeek ? '靈思AI' : '戲詞';
  tag.classList.toggle('live-ai', isLiveDeepSeek);
  director.triggerBossSpeechJaw('black', 2.2);
}

function updateBattleHeaderInfo() {
  const chapterLabel = document.getElementById('hud-chapter-label');
  const bossNameEl = document.getElementById('boss-name');
  const bossRoleEl = document.getElementById('boss-role');
  const speechStrip = document.getElementById('boss-speech-strip');

  if (currentMode === 'campaign') {
    const st = CAMPAIGN_STAGES[stageIdx];
    chapterLabel.textContent = st.title;
    bossNameEl.textContent = st.bossName;
    bossRoleEl.textContent = st.bossTitle;
    setBossDialogue(st.introLine, false);
  } else if (currentMode === 'endgame') {
    const pz = ENDGAME_PUZZLES[puzzleIdx];
    chapterLabel.textContent = pz.title;
    bossNameEl.textContent = '梨园残局谱师';
    bossRoleEl.textContent = `建议 ${pz.goalMoves} 回合破阵`;
    setBossDialogue(`此卷「${pz.title.split('·')[1]?.trim() || pz.title}」，请亮出破阵绝招！`, false);
  } else {
    chapterLabel.textContent = '楚汉同台 · 双人对弈';
    bossNameEl.textContent = '黑方主將';
    bossRoleEl.textContent = '乌木玄甲营';
    speechStrip.classList.add('hidden');
  }
}

function updateBattleHUD() {
  const isRed = engine.turn === 'red';
  document.getElementById('fighter-red').classList.toggle('active', isRed);
  document.getElementById('fighter-black').classList.toggle('active', !isRed);

  if (currentMode === 'pvp') {
    document.getElementById('turn-text').textContent = isRed ? '红方请出招' : '黑方请出招';
  } else {
    document.getElementById('turn-text').textContent = isRed ? '红方出战' : '守关推演中...';
  }

  const inCheck = engine.isInCheck('red') || engine.isInCheck('black');
  document.getElementById('check-alert').classList.toggle('hidden', !inCheck);

  const maxCombo = Math.max(engine.combo.red, engine.combo.black);
  const comboBox = document.getElementById('combo-box');
  if (maxCombo >= 2) {
    comboBox.classList.remove('hidden');
    document.getElementById('combo-num').textContent = `×${maxCombo}`;
  } else {
    comboBox.classList.add('hidden');
  }

  document.getElementById('move-count-badge').textContent = String(engine.history.length);

  const listEl = document.getElementById('move-list');
  listEl.innerHTML = '';
  for (let i = 0; i < engine.history.length; i += 2) {
    const rMove = engine.history[i];
    const bMove = engine.history[i + 1];
    const row = document.createElement('div');
    row.className = 'move-item';
    row.innerHTML = `<span class="idx">${Math.floor(i / 2) + 1}.</span>`
      + `<span class="red-m">${rMove ? rMove.notation : ''}</span>`
      + `<span class="blk-m">${bMove ? bMove.notation : ''}</span>`;
    listEl.appendChild(row);
  }
  listEl.scrollTop = listEl.scrollHeight;
}

function startCurrentMatch() {
  matchGeneration++;
  closeModal('gameover-modal');
  document.getElementById('btn-exec-hint').classList.add('hidden');
  selectedPiece = null;
  legalMovesForSelected = [];
  pendingCoachMove = null;

  let fen = INITIAL_FEN;
  let season = 'spring';
  if (currentMode === 'campaign') {
    fen = CAMPAIGN_STAGES[stageIdx].fen;
    season = CAMPAIGN_STAGES[stageIdx].season;
  } else if (currentMode === 'endgame') {
    fen = ENDGAME_PUZZLES[puzzleIdx].fen;
    season = ENDGAME_PUZZLES[puzzleIdx].season;
  }

  engine.loadFEN(fen);
  director.setSeason(season);
  syncSeasonButtons(season);
  director.syncBoardPieces(engine);
  updateBattleHeaderInfo();
  updateBattleHUD();
}

// --- Core 3D Board Gameplay & Non-Blocking Web Worker AI ---

function handlePieceClicked(pieceId) {
  if (director.isBusy || activeScreen !== 'battle') return;
  const piece = engine.pieces.get(pieceId);
  if (!piece) return;

  if (selectedPiece && piece.faction !== selectedPiece.faction) {
    const capMove = legalMovesForSelected.find((m) => m.toCol === piece.col && m.toRow === piece.row);
    if (capMove) {
      performMoveAndFollowUp(selectedPiece.col, selectedPiece.row, piece.col, piece.row);
      return;
    }
  }

  if ((currentMode === 'campaign' || currentMode === 'endgame') && piece.faction !== 'red') {
    showUnitBubble(piece.id, '休得乱碰本将帅旗！', 1400);
    return;
  }
  if (piece.faction !== engine.turn) return;

  selectedPiece = piece;
  legalMovesForSelected = engine.getLegalMovesForPiece(piece);
  director.selectPieceAndShowMoves(piece, legalMovesForSelected);

  const lines = SELECT_VOICE_LINES[piece.role] || ['听候调遣！'];
  showUnitBubble(piece.id, lines[Math.floor(Math.random() * lines.length)], 1900);
}

function handleSquareClicked(toCol, toRow) {
  if (!selectedPiece || director.isBusy || activeScreen !== 'battle') return;
  performMoveAndFollowUp(selectedPiece.col, selectedPiece.row, toCol, toRow);
}

async function performMoveAndFollowUp(fromCol, fromRow, toCol, toRow) {
  const myGen = matchGeneration;
  const rec = engine.executeMove(fromCol, fromRow, toCol, toRow);
  if (!rec) return;

  document.getElementById('btn-exec-hint').classList.add('hidden');
  pendingCoachMove = null;
  selectedPiece = null;
  legalMovesForSelected = [];
  updateBattleHUD();

  await director.playMoveAndCombatSequence(rec, engine, showCutsceneBanner);
  if (myGen !== matchGeneration) return;
  updateBattleHUD();

  if (currentMode !== 'pvp' && rec.moverFaction === 'red') {
    const st = getActiveStageConfig();
    if (rec.deliversCheck) {
      setBossDialogue(pickInstantBanter(st, 'check'), false);
    } else if (rec.isMajorCapture) {
      setBossDialogue(pickInstantBanter(st, 'capture_major'), false);
    }

    if (rec.captured || rec.deliversCheck || engine.history.length % 4 === 1) {
      const evDesc = rec.isCheckmate
        ? '红方绝杀了黑方'
        : rec.deliversCheck
          ? `红方走${rec.notation}将军`
          : rec.captured
            ? `红方走${rec.notation}吃掉了黑方【${rec.captured.cn}】`
            : `红方走${rec.notation}`;
      fetchDeepSeekBossDialogue({
        stage: st,
        fen: engine.toFEN(),
        lastNotation: rec.notation,
        eventDesc: evDesc,
        comboCount: rec.comboCount,
      }).then((res) => {
        if (myGen === matchGeneration && res.fromDeepSeek) {
          setBossDialogue(res.text, true);
        }
      });
    }
  }

  if (rec.isGameOver) {
    presentGameOverModal(rec);
    return;
  }

  // Non-blocking Web Worker AI Search (0ms main-thread freeze!)
  if ((currentMode === 'campaign' || currentMode === 'endgame') && engine.turn === 'black') {
    director.isBusy = true;
    const st = getActiveStageConfig();
    const [aiRes] = await Promise.all([
      computeBestMoveAsync(engine.toFEN(), st?.depth || 3, st?.personality || 'tactical', 520),
      new Promise((r) => setTimeout(r, 220)),
    ]);
    if (myGen !== matchGeneration) {
      director.isBusy = false;
      return;
    }
    director.isBusy = false;

    if (aiRes && aiRes.move) {
      const aiRec = engine.executeMove(aiRes.move.fromCol, aiRes.move.fromRow, aiRes.move.toCol, aiRes.move.toRow);
      if (aiRec) {
        updateBattleHUD();
        if (aiRec.captured || aiRec.deliversCheck) {
          setBossDialogue(pickInstantBanter(st, 'ai_strike'), false);
        }
        await director.playMoveAndCombatSequence(aiRec, engine, showCutsceneBanner);
        if (myGen !== matchGeneration) return;
        updateBattleHUD();
        if (aiRec.isGameOver) {
          presentGameOverModal(aiRec);
        }
      }
    }
  }
}

function presentGameOverModal(rec) {
  const redWon = rec.winner === 'red';
  document.getElementById('modal-seal').textContent = redWon ? '勝' : '敗';
  document.getElementById('modal-title').textContent = redWon
    ? '紅方絕殺 · 帥旗高揚！'
    : '黑方破城 · 敗走麥城！';
  document.getElementById('modal-desc').textContent = redWon
    ? `凭借一记「${rec.notation}」，敌方守关木偶已被彻底击溃散架！`
    : `守关大将以「${rec.notation}」锁定胜局，不妨悔棋复盘或重整旗鼓再战！`;
  document.getElementById('btn-modal-next').classList.toggle('hidden', currentMode === 'pvp');
  openModal('gameover-modal');
}

function updateCodexLorePlaque() {
  const info = CODEX_LORE[museumRole] || CODEX_LORE.general;
  document.getElementById('codex-faction-tag').textContent = museumFaction === 'red' ? '紅方朱漆描金' : '黑方烏木玄甲';
  document.getElementById('codex-unit-title').textContent = museumFaction === 'red' ? info.titleRed : info.titleBlack;
  document.getElementById('codex-unit-desc').textContent = info.desc;
}

// --- Event Listeners Wiring ---

buildCampaignAndEndgameCards();

// Lobby Portal Cards
document.querySelectorAll('.game-mode-card').forEach((card) => {
  card.addEventListener('click', () => {
    const entry = card.dataset.entry;
    if (entry === 'campaign') {
      openModal('campaign-modal');
    } else if (entry === 'endgame') {
      openModal('endgame-modal');
    } else if (entry === 'pvp') {
      currentMode = 'pvp';
      audio.playOperaGong(false);
      switchScreen('battle');
      startCurrentMatch();
    } else if (entry === 'museum') {
      audio.playWoodClapper(880);
      switchScreen('museum');
    }
  });
});

// Modal Close Buttons & Backdrop Click
document.querySelectorAll('.modal-close-btn').forEach((btn) => {
  btn.addEventListener('click', () => closeModal(btn.dataset.close));
});
document.querySelectorAll('.game-modal-backdrop').forEach((bd) => {
  bd.addEventListener('click', (e) => {
    if (e.target === bd && bd.id !== 'gameover-modal') closeModal(bd.id);
  });
});

// Return to Lobby Buttons
document.getElementById('btn-back-lobby').addEventListener('click', () => {
  audio.playWoodClapper(760);
  switchScreen('lobby');
});
document.getElementById('btn-codex-back').addEventListener('click', () => {
  audio.playWoodClapper(760);
  switchScreen('lobby');
});
document.getElementById('btn-modal-lobby').addEventListener('click', () => {
  closeModal('gameover-modal');
  switchScreen('lobby');
});

// Stage Chapter Pill opens Stage/Puzzle Scroll Modal anytime
document.getElementById('btn-stage-picker').addEventListener('click', () => {
  if (currentMode === 'campaign') openModal('campaign-modal');
  else if (currentMode === 'endgame') openModal('endgame-modal');
  else openModal('campaign-modal');
});

// 4-Season Gems (when compact single-pill mode is active on mobile portrait/landscape, tapping cycles through all 4 seasons!)
const SEASON_ORDER = ['spring', 'summer', 'autumn', 'winter'];
function isSingleSeasonPillMode() {
  const inactiveBtn = document.querySelector('.season-gem:not(.active)');
  return !inactiveBtn || window.getComputedStyle(inactiveBtn).display === 'none';
}
document.getElementById('season-pills').addEventListener('click', (e) => {
  const btn = e.target.closest('.season-gem');
  let sk = btn ? btn.dataset.season : director.currentSeason;
  if (isSingleSeasonPillMode() || (btn && btn.classList.contains('active'))) {
    const curIdx = SEASON_ORDER.indexOf(director.currentSeason);
    if (isSingleSeasonPillMode()) {
      sk = SEASON_ORDER[(curIdx + 1) % SEASON_ORDER.length];
    }
  }
  syncSeasonButtons(sk);
  director.setSeason(sk);
  audio.playWoodClapper(860);
});

// Camera, Quality & Audio Global Tools
document.getElementById('btn-cam-reset').addEventListener('click', () => {
  if (activeScreen === 'museum') {
    director.inspectMuseumUnit(museumRole, museumFaction, museumFocusFace);
  } else {
    director.resetCameraOverview();
  }
});

document.getElementById('btn-quality').addEventListener('click', (e) => {
  const nextHigh = !director.highQuality;
  director.setQualityMode(nextHigh);
  e.currentTarget.classList.toggle('active', nextHigh);
  audio.playWoodClapper(780);
});

document.getElementById('btn-audio').addEventListener('click', (e) => {
  const nextMuted = !audio.muted;
  audio.setMuted(nextMuted);
  e.currentTarget.classList.toggle('active', !nextMuted);
  e.currentTarget.textContent = nextMuted ? '🔇' : '🔊';
});

// Boss Speech Dismiss & Log Drawer Toggle
document.getElementById('btn-hide-speech').addEventListener('click', () => {
  document.getElementById('boss-speech-strip').classList.add('hidden');
});

document.getElementById('btn-toggle-log').addEventListener('click', () => {
  audio.playWoodClapper(800);
  document.getElementById('log-drawer').classList.toggle('hidden');
});
document.getElementById('btn-close-log').addEventListener('click', () => {
  document.getElementById('log-drawer').classList.add('hidden');
});

// Tactical Dock: Coach (Non-blocking Worker + DeepSeek), Execute Tally, Undo, Restart
document.getElementById('btn-coach').addEventListener('click', async () => {
  if (director.isBusy || engine.turn !== 'red' || activeScreen !== 'battle') return;
  const labelEl = document.getElementById('coach-btn-label');
  labelEl.textContent = '推演..';
  audio.playWoodClapper(900);

  const myGen = matchGeneration;
  const best = await computeBestMoveAsync(engine.toFEN(), 4, 'tactical', 480);
  if (myGen !== matchGeneration) {
    labelEl.textContent = '錦囊';
    return;
  }

  let recNotation = '';
  if (best && best.move) {
    const livePiece = engine.board[best.move.fromRow]?.[best.move.fromCol];
    if (livePiece) {
      const fullMove = {
        ...best.move,
        piece: livePiece,
        captured: engine.board[best.move.toRow]?.[best.move.toCol] || null,
      };
      recNotation = best.notation || engine.formatChineseNotation(fullMove);
      pendingCoachMove = fullMove;
      selectedPiece = livePiece;
      legalMovesForSelected = [fullMove];
      director.selectPieceAndShowMoves(livePiece, [fullMove]);
      showUnitBubble(livePiece.id, `军师荐招：${recNotation}`, 3600);

      const execBtn = document.getElementById('btn-exec-hint');
      execBtn.textContent = `⚡ 施展妙手：${recNotation}`;
      execBtn.classList.remove('hidden');
    }
  }

  const lastM = engine.history[engine.history.length - 1]?.notation || '';
  const advice = await fetchDeepSeekBossDialogue({
    stage: getActiveStageConfig(),
    fen: engine.toFEN(),
    lastNotation: lastM,
    eventDesc: '玩家请求军师锦囊指点',
    isCoachMode: true,
    recommendedMoveNotation: recNotation,
  });
  if (myGen === matchGeneration) {
    setBossDialogue(advice.text, advice.fromDeepSeek);
  }
  labelEl.textContent = '錦囊';
});

document.getElementById('btn-exec-hint').addEventListener('click', () => {
  if (director.isBusy || !pendingCoachMove) return;
  const m = pendingCoachMove;
  performMoveAndFollowUp(m.fromCol, m.fromRow, m.toCol, m.toRow);
});

document.getElementById('btn-undo').addEventListener('click', () => {
  if (director.isBusy || engine.history.length === 0) return;
  engine.undo();
  if ((currentMode === 'campaign' || currentMode === 'endgame') && engine.turn === 'black' && engine.history.length > 0) {
    engine.undo();
  }
  document.getElementById('btn-exec-hint').classList.add('hidden');
  pendingCoachMove = null;
  audio.playWoodClapper(680);
  director.syncBoardPieces(engine);
  updateBattleHUD();
});

document.getElementById('btn-restart').addEventListener('click', () => {
  if (director.isBusy) return;
  audio.playOperaGong(false);
  startCurrentMatch();
});

document.getElementById('btn-modal-replay').addEventListener('click', () => startCurrentMatch());
document.getElementById('btn-modal-next').addEventListener('click', () => {
  if (currentMode === 'campaign') {
    stageIdx = (stageIdx + 1) % CAMPAIGN_STAGES.length;
  } else if (currentMode === 'endgame') {
    puzzleIdx = (puzzleIdx + 1) % ENDGAME_PUZZLES.length;
  }
  startCurrentMatch();
});

// 3D Codex Controls
document.querySelectorAll('.m-role-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.m-role-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    museumRole = btn.dataset.role;
    updateCodexLorePlaque();
    director.inspectMuseumUnit(museumRole, museumFaction, museumFocusFace);
  });
});

document.getElementById('m-fac-red').addEventListener('click', (e) => {
  museumFaction = 'red';
  e.currentTarget.classList.add('active');
  document.getElementById('m-fac-black').classList.remove('active');
  updateCodexLorePlaque();
  director.inspectMuseumUnit(museumRole, museumFaction, museumFocusFace);
});

document.getElementById('m-fac-black').addEventListener('click', (e) => {
  museumFaction = 'black';
  e.currentTarget.classList.add('active');
  document.getElementById('m-fac-red').classList.remove('active');
  updateCodexLorePlaque();
  director.inspectMuseumUnit(museumRole, museumFaction, museumFocusFace);
});

document.getElementById('m-focus-face').addEventListener('click', (e) => {
  museumFocusFace = !museumFocusFace;
  e.currentTarget.classList.toggle('active', museumFocusFace);
  director.inspectMuseumUnit(museumRole, museumFaction, museumFocusFace);
});

document.querySelectorAll('.m-anim-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.m-anim-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    director.playMuseumClip(btn.dataset.clip);
  });
});

// Expose telemetry & QA hooks
const perfStats = { fps: 60, drawCalls: 0, triangles: 0 };
window.__XIANGQI_PERF__ = perfStats;
window.__XIANGQI_GAME__ = {
  engine,
  director,
  performMoveAndFollowUp,
  startCurrentMatch,
  switchScreen,
};

// Boot & Preload Optimized V4 Single-Mesh GLBs
(async function boot() {
  const bar = document.getElementById('loading-bar');
  const txt = document.getElementById('loading-text');
  const perfEl = document.getElementById('perf-badge');

  try {
    await director.preloadCoreAssets((done, total) => {
      const pct = Math.round((done / total) * 100);
      bar.style.width = `${pct}%`;
      txt.textContent = `正在开启四季山水戏台与精雕木偶 (${done}/${total})...`;
    });

    engine.loadFEN(INITIAL_FEN);
    director.setSeason('spring');
    syncSeasonButtons('spring');
    director.syncBoardPieces(engine);
    switchScreen('lobby');

    const curtain = document.getElementById('loading-curtain');
    curtain.style.opacity = '0';
    setTimeout(() => curtain.classList.add('hidden'), 500);
  } catch (err) {
    txt.textContent = `资源加载异常: ${err.message || err}`;
    console.error(err);
  }

  const clock = new THREE.Clock();
  let fpsFrames = 0;
  let fpsAccum = 0;

  function loop() {
    requestAnimationFrame(loop);
    const rawDt = clock.getDelta();
    const dt = Math.min(0.05, rawDt);
    const elapsed = clock.getElapsedTime();
    director.update(dt, elapsed);

    fpsFrames++;
    fpsAccum += rawDt;
    if (fpsAccum >= 1.0) {
      perfStats.fps = Math.round(fpsFrames / fpsAccum);
      perfStats.drawCalls = director.renderer.info.render.calls;
      perfStats.triangles = director.renderer.info.render.triangles;
      if (perfEl) {
        perfEl.textContent = `${perfStats.fps} FPS · ${perfStats.drawCalls} DC · ${director.highQuality ? '高清戏台' : '流畅省电'}`;
      }
      fpsFrames = 0;
      fpsAccum = 0;
    }

    if (activeBubble) {
      if (performance.now() > activeBubble.expireAt || director.museumMode || activeScreen !== 'battle') {
        bubbleEl.classList.add('hidden');
        activeBubble = null;
      } else {
        const sp = director.getActorHeadScreenPos(activeBubble.pieceId);
        if (sp) {
          bubbleEl.style.left = `${sp.x}px`;
          bubbleEl.style.top = `${sp.y - 12}px`;
        }
      }
    }
  }
  loop();
})();
