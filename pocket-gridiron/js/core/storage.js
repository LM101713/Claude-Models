// Save slots in localStorage. League saves are LZW-compressed into 15-bit
// characters (no surrogate halves) so a full league fits comfortably.
(function () {
  const PG = (window.PG = window.PG || {});
  const PREFIX = 'pocketGridiron.';
  const SLOTS = 3;

  function compress(str) {
    const dict = new Map();
    for (let i = 0; i < 256; i++) dict.set(String.fromCharCode(i), i);
    let next = 256, bits = 9, w = '';
    const out = [];
    let buf = 0, nbuf = 0;
    const emit = (code) => {
      buf = (buf << bits) | code; nbuf += bits;
      while (nbuf >= 15) {
        nbuf -= 15;
        out.push(String.fromCharCode(((buf >> nbuf) & 0x7fff) + 32));
      }
      buf &= (1 << nbuf) - 1;
    };
    for (let i = 0; i < str.length; i++) {
      let c = str[i];
      if (c.charCodeAt(0) > 255) c = '?';
      const wc = w + c;
      if (dict.has(wc)) { w = wc; continue; }
      emit(dict.get(w));
      dict.set(wc, next++);
      if (next > (1 << bits) && bits < 24) bits++;
      w = c;
    }
    if (w) emit(dict.get(w));
    if (nbuf > 0) out.push(String.fromCharCode(((buf << (15 - nbuf)) & 0x7fff) + 32));
    return 'Z1' + str.length + ':' + out.join('');
  }

  function decompress(data) {
    if (!data.startsWith('Z1')) return data;
    const colon = data.indexOf(':');
    const total = parseInt(data.slice(2, colon), 10);
    const s = data.slice(colon + 1);
    const dict = [];
    for (let i = 0; i < 256; i++) dict.push(String.fromCharCode(i));
    let bits = 9, pos = 0, buf = 0, nbuf = 0;
    const read = () => {
      while (nbuf < bits) {
        if (pos >= s.length) return -1;
        buf = (buf << 15) | (s.charCodeAt(pos++) - 32); nbuf += 15;
      }
      nbuf -= bits;
      const code = (buf >> nbuf) & ((1 << bits) - 1);
      buf &= (1 << nbuf) - 1;
      return code;
    };
    let len = 0;
    const parts = [];
    let code = read();
    let w = dict[code];
    parts.push(w); len += w.length;
    // The encoder widens after adding entry (1<<bits); the decoder adds one entry later.
    while (len < total) {
      if (dict.length + 1 > (1 << bits) && bits < 24) bits++;
      code = read();
      if (code < 0) break;
      let entry;
      if (code < dict.length) entry = dict[code];
      else entry = w + w[0];
      parts.push(entry); len += entry.length;
      dict.push(w + entry[0]);
      w = entry;
    }
    return parts.join('');
  }

  const defaults = {
    sound: true, music: true, volume: 0.7,
    aimMode: 'pull', // 'pull' (slingshot) or 'point'
    showRoutes: true,
    touch: 'auto', // auto | on | off
    gameSpeed: 1,
  };

  const Store = (PG.Store = {
    SLOTS,
    compress, decompress,
    settings: Object.assign({}, defaults),
    loadSettings() {
      try {
        const s = JSON.parse(localStorage.getItem(PREFIX + 'settings') || '{}');
        Store.settings = Object.assign({}, defaults, s);
      } catch (e) { Store.settings = Object.assign({}, defaults); }
      return Store.settings;
    },
    saveSettings() {
      try { localStorage.setItem(PREFIX + 'settings', JSON.stringify(Store.settings)); } catch (e) { /* ignore */ }
    },
    saveLeague(slot, league) {
      league.savedAt = Date.now();
      const json = JSON.stringify(league);
      const meta = Store.slotMeta();
      try {
        localStorage.setItem(PREFIX + 'slot' + slot, compress(json));
        const t = league.teams[league.userTid];
        meta[slot] = {
          team: t.city + ' ' + t.name, abbr: t.abbr, c1: t.c1, c2: t.c2,
          year: league.year, phase: league.phase, week: league.week,
          rec: t.rec.w + '-' + t.rec.l + (t.rec.t ? '-' + t.rec.t : ''),
          titles: league.userTitles || 0, savedAt: league.savedAt,
        };
        localStorage.setItem(PREFIX + 'meta', JSON.stringify(meta));
        localStorage.setItem(PREFIX + 'lastSlot', String(slot));
        return true;
      } catch (e) {
        console.error('Save failed', e);
        return false;
      }
    },
    loadLeague(slot) {
      const raw = localStorage.getItem(PREFIX + 'slot' + slot);
      if (!raw) return null;
      try { return JSON.parse(decompress(raw)); } catch (e) { console.error('Load failed', e); return null; }
    },
    deleteSlot(slot) {
      localStorage.removeItem(PREFIX + 'slot' + slot);
      const meta = Store.slotMeta();
      delete meta[slot];
      localStorage.setItem(PREFIX + 'meta', JSON.stringify(meta));
    },
    slotMeta() {
      try { return JSON.parse(localStorage.getItem(PREFIX + 'meta') || '{}'); } catch (e) { return {}; }
    },
    lastSlot() {
      const s = parseInt(localStorage.getItem(PREFIX + 'lastSlot') || '0', 10);
      return Store.slotMeta()[s] ? s : null;
    },
  });
})();
