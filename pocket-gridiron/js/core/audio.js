// Synthesized 8-bit style sound effects and an original menu tune (WebAudio).
(function () {
  const PG = (window.PG = window.PG || {});
  let ctx = null, master = null, sfxGain = null, musicGain = null, noiseBuf = null;
  let musicTimer = null, musicStep = 0, musicNextTime = 0;

  function ensure() {
    if (ctx) return ctx;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    ctx = new AC();
    master = ctx.createGain();
    master.connect(ctx.destination);
    sfxGain = ctx.createGain(); sfxGain.connect(master);
    musicGain = ctx.createGain(); musicGain.gain.value = 0.32; musicGain.connect(master);
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    applyVolume();
    return ctx;
  }

  function applyVolume() {
    if (!master) return;
    const s = PG.Store ? PG.Store.settings : { volume: 0.7, sound: true };
    master.gain.value = s.volume;
    sfxGain.gain.value = s.sound ? 1 : 0;
  }

  function tone(freq, dur, type = 'square', vol = 0.15, when = 0, slideTo = null, dest = null) {
    if (!ctx) return;
    const t = ctx.currentTime + when;
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(dest || sfxGain);
    o.start(t); o.stop(t + dur + 0.02);
  }

  function noise(dur, vol = 0.2, when = 0, filterFreq = 1200, type = 'lowpass', sweepTo = null) {
    if (!ctx) return;
    const t = ctx.currentTime + when;
    const src = ctx.createBufferSource();
    src.buffer = noiseBuf;
    const f = ctx.createBiquadFilter();
    f.type = type; f.frequency.setValueAtTime(filterFreq, t);
    if (sweepTo) f.frequency.exponentialRampToValueAtTime(sweepTo, t + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f); f.connect(g); g.connect(sfxGain);
    src.start(t, Math.random()); src.stop(t + dur + 0.05);
  }

  const N = (n) => 440 * Math.pow(2, (n - 69) / 12); // midi -> Hz

  const SFX = {
    blip: () => tone(880, 0.06, 'square', 0.08),
    select: () => { tone(660, 0.05, 'square', 0.08); tone(990, 0.08, 'square', 0.08, 0.05); },
    back: () => { tone(500, 0.05, 'square', 0.08); tone(330, 0.08, 'square', 0.08, 0.05); },
    error: () => { tone(180, 0.12, 'square', 0.1); tone(140, 0.16, 'square', 0.1, 0.1); },
    whistle: () => {
      tone(2350, 0.35, 'square', 0.05); tone(2490, 0.35, 'square', 0.035);
    },
    hut: () => { tone(220, 0.07, 'square', 0.12); noise(0.05, 0.08, 0, 800); },
    throw: () => noise(0.25, 0.12, 0, 600, 'bandpass', 3000),
    catch: () => { tone(160, 0.08, 'triangle', 0.25); noise(0.06, 0.1, 0, 500); },
    tackle: () => { noise(0.22, 0.3, 0, 900, 'lowpass', 120); tone(90, 0.15, 'triangle', 0.3, 0, 50); },
    juke: () => tone(500, 0.1, 'square', 0.06, 0, 900),
    dive: () => noise(0.25, 0.14, 0, 1500, 'bandpass', 300),
    kick: () => { tone(140, 0.09, 'triangle', 0.35, 0, 60); noise(0.08, 0.2, 0, 1200); },
    incomplete: () => { tone(300, 0.1, 'square', 0.07); tone(220, 0.16, 'square', 0.07, 0.1); },
    firstdown: () => { tone(N(72), 0.08, 'square', 0.08); tone(N(79), 0.14, 'square', 0.08, 0.08); },
    cheer: (big = 1) => {
      noise(1.6 * big, 0.12 * big, 0, 2400, 'bandpass', 1400);
      noise(1.2 * big, 0.08 * big, 0.15, 3200, 'bandpass', 2000);
    },
    groan: () => noise(1.0, 0.1, 0, 700, 'lowpass', 200),
    touchdown: () => {
      const seq = [72, 76, 79, 84, 79, 84];
      seq.forEach((n, i) => tone(N(n), 0.14, 'square', 0.09, i * 0.11));
      tone(N(48), 0.7, 'triangle', 0.2, 0);
      SFX.cheer(1.4);
    },
    good: () => { [67, 72, 76].forEach((n, i) => tone(N(n), 0.12, 'square', 0.08, i * 0.09)); SFX.cheer(1); },
    nogood: () => { [64, 60, 55].forEach((n, i) => tone(N(n), 0.16, 'square', 0.08, i * 0.12)); SFX.groan(); },
    turnover: () => { [60, 59, 58, 57].forEach((n, i) => tone(N(n), 0.12, 'sawtooth', 0.06, i * 0.1)); SFX.groan(); },
    horn: () => { tone(N(50), 0.9, 'sawtooth', 0.07); tone(N(57), 0.9, 'sawtooth', 0.05); },
    sack: () => { SFX.tackle(); tone(110, 0.25, 'sawtooth', 0.08, 0.05, 60); },
    coin: () => { tone(N(84), 0.06, 'square', 0.07); tone(N(91), 0.2, 'square', 0.07, 0.06); },
    champion: () => {
      const seq = [60, 64, 67, 72, 67, 72, 76, 79, 84];
      seq.forEach((n, i) => tone(N(n), 0.18, 'square', 0.09, i * 0.13));
      seq.forEach((n, i) => tone(N(n - 12), 0.18, 'triangle', 0.14, i * 0.13));
      SFX.cheer(1.8);
    },
  };

  // Original 16-step loop: bass + arpeggio + lead (A minor / C major flavour).
  const BASS = [45, 45, 52, 45, 41, 41, 48, 41, 43, 43, 50, 43, 40, 40, 47, 44];
  const LEAD = [69, 0, 72, 74, 76, 0, 74, 72, 71, 0, 67, 69, 72, 71, 69, 68,
                69, 0, 76, 0, 77, 76, 74, 72, 74, 0, 71, 72, 74, 76, 71, 0];
  function scheduleMusic() {
    if (!ctx) return;
    const stepDur = 0.16;
    while (musicNextTime < ctx.currentTime + 0.3) {
      const when = musicNextTime - ctx.currentTime;
      const b = BASS[(musicStep >> 1) % BASS.length];
      if (musicStep % 2 === 0) tone(N(b), stepDur * 1.8, 'triangle', 0.22, Math.max(0, when), null, musicGain);
      const l = LEAD[musicStep % LEAD.length];
      if (l) tone(N(l), stepDur * 0.9, 'square', 0.06, Math.max(0, when), null, musicGain);
      if (musicStep % 4 === 2) {
        const tt = ctx.currentTime + Math.max(0, when);
        const src = ctx.createBufferSource(); src.buffer = noiseBuf;
        const f = ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 6000;
        const g = ctx.createGain(); g.gain.setValueAtTime(0.05, tt); g.gain.exponentialRampToValueAtTime(0.0001, tt + 0.05);
        src.connect(f); f.connect(g); g.connect(musicGain); src.start(tt, Math.random()); src.stop(tt + 0.06);
      }
      musicStep++;
      musicNextTime += stepDur;
    }
  }

  PG.Audio = {
    unlock() {
      ensure();
      if (ctx && ctx.state === 'suspended') ctx.resume();
    },
    play(name, arg) {
      if (!ctx || !PG.Store.settings.sound) return;
      const f = SFX[name];
      if (f) try { f(arg); } catch (e) { /* audio is best-effort */ }
    },
    applyVolume,
    music(on) {
      if (!ensure()) return;
      if (on && PG.Store.settings.music) {
        if (musicTimer) return;
        musicNextTime = ctx.currentTime + 0.05;
        musicTimer = setInterval(scheduleMusic, 100);
      } else if (musicTimer) {
        clearInterval(musicTimer); musicTimer = null;
      }
    },
  };
})();
