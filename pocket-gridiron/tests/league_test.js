// Headless league test: runs several complete seasons (regular season,
// playoffs, offseason with re-signing, draft and free agency) and checks
// invariants. Run: node tests/league_test.js [seasons]
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.join(__dirname, '..');
const ctx = { console, Math, JSON, Date, Map, Set, Object, Array, String, Number, parseInt, parseFloat, isNaN };
ctx.window = ctx;
vm.createContext(ctx);
for (const f of ['js/core/util.js', 'js/core/storage.js', 'js/data/names.js', 'js/league/players.js',
  'js/league/league.js', 'js/league/sim.js', 'js/league/season.js']) {
  vm.runInContext(fs.readFileSync(path.join(root, f), 'utf8'), ctx, { filename: f });
}
const PG = ctx.PG;
const assert = (c, msg) => { if (!c) { throw new Error('ASSERT: ' + msg); } };

const seasons = parseInt(process.argv[2] || '3', 10);
const league = PG.League.create({ userTid: 5, difficulty: 'normal', qLen: 300, coach: 'Tester' });
let totalPts = 0, games = 0, ties = 0, ots = 0, maxPts = 0, shutouts = 0;

function checkLeague(tag) {
  const seen = new Set();
  for (const t of league.teams) {
    for (const id of t.roster) {
      const p = league.players[id];
      assert(p, tag + ': roster id without player ' + id);
      assert(p.tid === t.id, tag + ': player tid mismatch ' + p.id + ' ' + p.tid + ' vs ' + t.id);
      assert(!seen.has(id), tag + ': player on two rosters ' + id);
      seen.add(id);
    }
    assert(t.roster.length >= 30 && t.roster.length <= 48, tag + ': roster size ' + t.abbr + ' ' + t.roster.length);
    const lu = PG.League.lineup(league, t);
    for (const pos in PG.Players.STARTERS) assert(lu[pos].length === PG.Players.STARTERS[pos], tag + ': lineup ' + pos);
  }
  for (const id of league.fa) { const p = league.players[id]; assert(p && p.tid === -1, tag + ': bad FA ' + id); }
}

for (let s = 0; s < seasons; s++) {
  checkLeague('season start ' + league.year);
  // Schedule check: every team plays 17 games, at most one per week.
  const cnt = {};
  league.schedule.forEach((wk) => {
    const inWeek = new Set();
    wk.forEach((g) => {
      assert(!inWeek.has(g.h) && !inWeek.has(g.a) && g.h !== g.a, 'double-booked week');
      inWeek.add(g.h); inWeek.add(g.a);
      cnt[g.h] = (cnt[g.h] || 0) + 1; cnt[g.a] = (cnt[g.a] || 0) + 1;
    });
  });
  assert(league.schedule.length === 17, 'weeks');
  Object.values(cnt).forEach((c) => assert(c === 17, 'games per team ' + c));

  let guard = 0;
  while (league.phase !== 'offseason' && guard++ < 40) {
    const ug = PG.League.userGame(league);
    if (ug) PG.Season.simGameAndApply(league, ug);
    const wk = league.phase === 'regular' ? league.schedule[league.week] : null;
    PG.Season.finishWeek(league);
    if (wk) wk.forEach((g) => {
      totalPts += g.hs + g.as; games++;
      if (g.hs === g.as) ties++; if (g.ot) ots++;
      maxPts = Math.max(maxPts, g.hs, g.as);
      if (!g.hs || !g.as) shutouts++;
    });
  }
  assert(league.phase === 'offseason', 'reached offseason');
  const h = league.history[0];
  console.log(`${h.year}: champion ${h.champName}, runner-up ${h.ruName}; user ${h.userRec} ${h.userResult}; MVP ${h.mvp && h.mvp.name} (${h.mvp && h.mvp.pos})`);
  const qbs = Object.values(league.players).filter((p) => p.tid >= 0 && p.pos === 'QB' && p.st.pa).sort((a, b) => b.st.py - a.st.py);
  console.log('   top QB:', PG.Players.name(qbs[0]), qbs[0].st.py, 'yds', qbs[0].st.ptd, 'td', qbs[0].st.pint, 'int, comp%', Math.round(qbs[0].st.pc / qbs[0].st.pa * 100));
  const rbs = Object.values(league.players).filter((p) => p.tid >= 0 && p.st.ra).sort((a, b) => b.st.ry - a.st.ry);
  console.log('   top rusher:', PG.Players.name(rbs[0]), rbs[0].st.ry, 'yds', rbs[0].st.rtd, 'td');
  const injured = Object.values(league.players).filter((p) => p.tid >= 0 && p.inj > 0).length;
  console.log('   injured at season end:', injured);

  // Offseason: walk through every step like the UI does.
  league.offStep === 'summary' && PG.Season.nextOffStep(league);
  assert(league.offStep === 'resign', 'resign step');
  const exp = PG.Season.expiring(league, PG.League.user(league));
  exp.slice(0, 3).forEach((p) => PG.Season.resign(league, p, 3));
  PG.Season.nextOffStep(league);
  assert(league.offStep === 'draft', 'draft step');
  PG.Season.simDraftToUser(league);
  const onClock = PG.Season.draftOnClock(league);
  if (onClock === league.userTid) {
    const p = PG.Season.bestForUser(league);
    PG.Season.draftPlayer(league, league.userTid, p);
  }
  PG.Season.nextOffStep(league);
  assert(league.offStep === 'fa', 'fa step');
  // User trims to 40 if needed.
  const ut = PG.League.user(league);
  while (ut.roster.length > 40) {
    const ros = PG.League.roster(league, ut).sort((a, b) => a.ovr - b.ovr);
    const cut = ros.find((p) => !PG.Season.canRelease(league, ut, p));
    PG.Season.release(league, ut, cut);
  }
  PG.Season.startNewSeason(league);
}
checkLeague('final');

// Save round-trip through the compressor.
const json = JSON.stringify(league);
const comp = PG.Store.compress(json);
const back = PG.Store.decompress(comp);
assert(back === json, 'compression round trip');
console.log(`save: ${json.length} chars -> ${comp.length} compressed (${(comp.length / json.length * 100).toFixed(1)}%)`);
console.log(`games ${games}, avg pts/team ${(totalPts / games / 2).toFixed(1)}, max ${maxPts}, ties ${ties}, OT ${ots}, shutout games ${shutouts}`);
console.log('players in DB', Object.keys(league.players).length, 'FA', league.fa.length);
console.log('ALL LEAGUE TESTS PASSED');
