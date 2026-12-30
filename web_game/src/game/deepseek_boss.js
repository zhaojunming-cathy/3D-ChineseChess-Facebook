// DeepSeek Live AI Boss Dialogue & Tactical Coach Client (with Instant Theatrical Fallback)

const FALLBACK_BANTER = {
  playful: {
    check: ['哎哟喂！客官这是要拆了小爷的桃花台呀！', '将军？！莫慌莫慌，小爷还有后招！'],
    capture_major: ['呜哇——我的大将！客官下手太狠啦！', '痛痛痛！木偶零件都给你敲散架咯！'],
    ai_strike: ['嘿嘿，隔山打牛，看小爷这一招！', '吃掉吃掉！桃花林里可不兴走神哟！'],
    normal: ['落花流水皆是棋，客官下一步往哪走？', '咔哒咔哒，齿轮转起来咯！'],
  },
  tactical: {
    check: ['好一记攻心之着，颇有大将之风！', '兵临九宫，且看本督如何谈笑退敌！'],
    capture_major: ['竟能窥破我水寨虚实，阁下好眼力！', '折我一翼，却也诱君深入重围！'],
    ai_strike: ['兵者诡道！这一记奇袭，阁下可曾算到？', '怒涛卷雪，片甲不留！'],
    normal: ['阵势渐紧，江风已起，请落子。', '步步为营，方为水师破敌之道。'],
  },
  aggressive: {
    check: ['痛快！！敢将本王的军，算你条汉子！', '哼，区区小计，岂能动摇霸王帅旗！'],
    capture_major: ['好胆！敢毁本王重甲，定叫你血债血偿！', '哇呀呀！气煞本王也！'],
    ai_strike: ['破阵斩将，如入无人之境！哈哈哈！', '霸王铁骑所至，木偶尽碎！'],
    normal: ['莫要婆婆妈妈，快出招与本王决一死战！', '烽火已燃，今日不死不休！'],
  },
  master: {
    check: ['锋芒毕露！可惜九宫固若金汤。', '好手段，倒让老夫想起昔年雁门恶战。'],
    capture_major: ['弃取之间果决狠辣，后生可畏。', '此子既失，风雪更急了。'],
    ai_strike: ['棋差一着，满盘皆寒。看招！', '老夫这记冷箭，阁下接得住吗？'],
    normal: ['静水流深，落子无悔。', '风雪未歇，真正的杀机尚在后头。'],
  },
};

export function pickInstantBanter(stage, eventType = 'normal') {
  const pool = FALLBACK_BANTER[stage?.personality || 'tactical'] || FALLBACK_BANTER.tactical;
  const list = pool[eventType] || pool.normal;
  return list[Math.floor(Math.random() * list.length)];
}

export async function fetchDeepSeekBossDialogue({
  stage,
  fen,
  lastNotation,
  eventDesc,
  comboCount = 0,
  isCoachMode = false,
  recommendedMoveNotation = '',
}) {
  const fallback = () => ({
    text: isCoachMode
      ? `军师锦囊：眼下宜走「${recommendedMoveNotation || '稳守中宫'}」，抢占要道、攻守兼备！`
      : pickInstantBanter(stage, 'normal'),
    fromDeepSeek: false,
  });
  if (import.meta.env.MODE === 'pages') return fallback();

  const sys = isCoachMode
    ? '你是梨园机关象棋的「随身金牌军师」。请根据当前FEN棋局与引擎推荐妙手，用大白话加一点国风戏曲韵味，在55字以内简明告诉玩家当前局势要点与推荐走法原因。'
    : (stage?.systemPrompt || '你是中国象棋守关Boss，用1-2句生动的京剧武将风格台词（不超过42字）回应当前棋局。');

  const userMsg = isCoachMode
    ? `当前FEN: ${fen}\n刚走招法: ${lastNotation || '开局'}\n算棋引擎推荐红方妙手: ${recommendedMoveNotation}\n请给玩家一句精炼的锦囊指点（55字内，不要输出markdown符号）。`
    : `当前FEN: ${fen}\n场上刚发生: ${eventDesc}（招法：${lastNotation}，当前连击数：${comboCount}）。请以「${stage?.bossName || '守关大将'}」身份说一句贴合局势的对白（38字内，不要带引号和markdown）。`;

  try {
    const resp = await fetch('/api/deepseek/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'deepseek-chat',
        messages: [
          { role: 'system', content: sys },
          { role: 'user', content: userMsg },
        ],
        max_tokens: 110,
        temperature: 0.85,
      }),
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    const txt = data?.choices?.[0]?.message?.content?.trim();
    if (txt) return { text: txt.replace(/^["“「]|["”」]$/g, ''), fromDeepSeek: true };
  } catch (_err) {
    // Graceful fallback if offline or rate-limited
  }
  return fallback();
}
