// Procedural WebAudio Peking Opera Percussion (京剧锣鼓经) & Wooden Marionette Combat Foley Synthesizer
// Zero external audio dependencies — crisp real-time synthesis!

export class OperaAudioEngine {
  constructor() {
    this.ctx = null;
    this.muted = false;
    this.masterGain = null;
  }

  ensureContext() {
    if (this.muted) return null;
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();
      this.masterGain = this.ctx.createGain();
      this.masterGain.gain.value = 0.55;
      this.masterGain.connect(this.ctx.destination);
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  setMuted(m) {
    this.muted = m;
    if (this.masterGain && this.ctx) {
      this.masterGain.gain.setTargetAtTime(m ? 0.0 : 0.55, this.ctx.currentTime, 0.03);
    }
  }

  // Crisp Peking Opera Bangu / Wooden Clapper (板鼓/梆子) on piece select!
  playWoodClapper(pitch = 920) {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(pitch, t);
    osc.frequency.exponentialRampToValueAtTime(pitch * 0.45, t + 0.055);
    gain.gain.setValueAtTime(0.45, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.065);
    osc.connect(gain).connect(this.masterGain);
    osc.start(t);
    osc.stop(t + 0.07);
  }

  // Wooden marionette footstep + brass clockwork gear click during Run_Charge!
  playPuppetStep(stepIdx = 0) {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    const f = stepIdx % 2 === 0 ? 310 : 370;
    osc.frequency.setValueAtTime(f, t);
    osc.frequency.exponentialRampToValueAtTime(110, t + 0.045);
    gain.gain.setValueAtTime(0.22, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.05);
    osc.connect(gain).connect(this.masterGain);
    osc.start(t);
    osc.stop(t + 0.055);
  }

  // Peking Opera Xiaoluo (小锣: upward pitch bend!) or Daluo (大锣: downward resonant crash!)
  playOperaGong(isGrand = true) {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const baseFreq = isGrand ? 178 : 395;
    const targetFreq = isGrand ? 136 : 510;
    const dur = isGrand ? 1.55 : 0.65;

    const partials = [1.0, 1.42, 1.98, 2.57, 3.14];
    partials.forEach((ratio, idx) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = idx % 2 === 0 ? 'sawtooth' : 'triangle';
      osc.frequency.setValueAtTime(baseFreq * ratio, t);
      osc.frequency.exponentialRampToValueAtTime(targetFreq * ratio, t + dur * 0.45);
      const amp = (isGrand ? 0.20 : 0.14) / (idx + 1);
      g.gain.setValueAtTime(amp, t);
      g.gain.exponentialRampToValueAtTime(0.0008, t + dur / (1 + idx * 0.25));
      osc.connect(g).connect(this.masterGain);
      osc.start(t);
      osc.stop(t + dur);
    });
  }

  // Deep Tanggu War Drum (堂鼓重击) for Check alerts, Combos, and Chariot/Mace slams!
  playWarDrum(intensity = 1.0) {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(145, t);
    osc.frequency.exponentialRampToValueAtTime(46, t + 0.28);
    g.gain.setValueAtTime(0.65 * intensity, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.34);
    osc.connect(g).connect(this.masterGain);
    osc.start(t);
    osc.stop(t + 0.36);
  }

  // Tiger Bombard Cannon Blast (轰天炮响 + 呼啸弹道)!
  playCannonBlast() {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const bufSize = ctx.sampleRate * 0.55;
    const buf = ctx.createBuffer(1, bufSize, ctx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < bufSize; i++) {
      data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (ctx.sampleRate * 0.14));
    }
    const noise = ctx.createBufferSource();
    noise.buffer = buf;
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(680, t);
    filter.frequency.exponentialRampToValueAtTime(120, t + 0.5);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.75, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.54);
    noise.connect(filter).connect(g).connect(this.masterGain);
    noise.start(t);
    this.playWarDrum(1.2);
  }

  // Forged Steel Sword / Saber / Spear Ring (刀剑铮鸣)!
  playBladeSlash() {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    [1420, 2180, 3190].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, t);
      osc.frequency.exponentialRampToValueAtTime(freq * 0.88, t + 0.22);
      g.gain.setValueAtTime(0.14 / (i + 1), t);
      g.gain.exponentialRampToValueAtTime(0.0008, t + 0.24);
      osc.connect(g).connect(this.masterGain);
      osc.start(t);
      osc.stop(t + 0.25);
    });
  }

  // Cascading Wooden Marionette Parts Scatter Clatter (木偶被打散架落盘噼啪声)!
  playMarionetteScatter() {
    const ctx = this.ensureContext();
    if (!ctx) return;
    [0, 55, 115, 185, 260, 350].forEach((delayMs, idx) => {
      setTimeout(() => {
        this.playWoodClapper(620 + (idx % 3) * 190 + Math.random() * 120);
      }, delayMs);
    });
  }

  // Dramatic Check / Victory Opera Flourish (急急风锣鼓点)!
  playCheckAlert() {
    this.playWarDrum(1.1);
    setTimeout(() => this.playWoodClapper(1080), 90);
    setTimeout(() => this.playOperaGong(false), 180);
  }

  playVictoryFanfare() {
    this.playOperaGong(true);
    [140, 280, 420].forEach((ms) => setTimeout(() => this.playWarDrum(1.0), ms));
    setTimeout(() => this.playOperaGong(true), 560);
  }
}
