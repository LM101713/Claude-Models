# Pocket Gridiron

An original 8-bit arcade football game with franchise management. It runs entirely in the browser:
plain HTML, CSS and JavaScript on an HTML5 canvas, with no build step, no server and no
dependencies. Progress is saved to `localStorage`.

The code, pixel art, bitmap font, stadium, scoreboard, team names, sound effects and music
were all made for this project. The art is drawn procedurally, and the audio is synthesized with
WebAudio at runtime.

## Run it

Open `index.html` in a modern browser (Chrome, Edge, Firefox or Safari). It works straight from
the file system. You can also serve the folder with any static server, for example:

```bash
python3 -m http.server 8000
```

Then browse to `http://localhost:8000/`. On a phone, play with the phone turned sideways. If the
browser or app keeps the page upright, the game turns itself sideways to fill the screen, so just
rotate the phone. If the browser blocks storage (some private modes and embedded viewers), the
title screen says so, and progress lasts until the page is closed.

## What's in it

**On the field** (you play offense, as in a classic pocket football game):

- Snap, then tap or click a receiver to throw him a leading pass. To place the ball yourself,
  drag back from the quarterback: a dotted arc previews the throw and a ring shows how accurate
  it will be under pressure. Release to throw. Keys 1-5 hit the labelled receivers.
- Five eligible receivers run real route trees, with 10 pass plays and several run plays.
  Toggle between pass and run, or reroll the play, before the snap.
- Defenders play man, zone and deep coverage. They read the quarterback, break on the ball,
  undercut lazy throws, bat passes at the line, rush the passer, shed blocks and pursue
  with angles.
- After the catch you steer, sprint, juke and dive. Tackles depend on ratings, so broken
  tackles, gang tackles and fumbles all happen.
- The engine handles downs, distance, first downs, the line to gain, sacks, scrambles,
  incompletions, interceptions, pick-sixes, safeties, touchbacks and out of bounds.
- The game clock and a 25-second play clock (delay of game) both run, along with timeouts
  (three per half), quarters, halftime, overtime and the final whistle.
- Kicking covers kickoffs, kick returns (kneel in the end zone for a touchback), punts and
  return yardage. Field goals and extra points use a power/aim kick with wind, and two-point
  tries are available.
- Opponent drives play out as short animated sequences you can fast-forward or skip. They are
  driven by a play-by-play simulator that uses both rosters, the coaching staff, the score and
  the clock.

**Franchise:**

- Create your own team (city, nickname, abbreviation, two colors) or take over one of 32
  fictional clubs in two conferences and eight divisions.
- Players have 10 positions and per-position attributes, plus overall rating, potential, age,
  experience, development, injuries, condition, morale and contracts.
- Depth chart, auto depth, contract extensions and releases (with dead cap). The salary cap is
  $220M, the roster limit is 30-40 players, and you can sign free agents.
- Coaching staff: offensive and defensive coordinators, special teams, trainer and strength
  coach. You hire them within a staff budget, and each one changes on-field results,
  injuries or player development.
- Season: a 17-game schedule, divisional standings, a 14-team playoff bracket and the
  Golden Gridiron championship.
- Stats: box scores, league leaders, your players' stats, team rankings, single-game and season
  records, awards (MVP, offensive and defensive player of the year, rookie of the year) and a
  league history of champions.
- Offseason: a season review (development and retirements), re-signing expiring contracts, a
  three-round draft with scouting ranges, free agency, and then the next season. You can keep
  going for as many seasons as you like.
- Three save slots, autosave after every game and offseason step, plus continue from the
  title screen.
- Settings: difficulty (easy / normal / hard), quarter length (3-6 minutes), aim mode
  (drag-back or point), route display, touch controls, game speed, sound, music and volume.

## Controls

| Action | Mouse / keyboard | Touch |
| --- | --- | --- |
| Snap | Click the field, Space or Enter | Tap the field or SNAP |
| Pass | Click a receiver, drag back and release, or keys 1-5 | Tap a receiver, or drag back and release |
| Move | Arrows / WASD | Joystick |
| Sprint | Shift | SPRINT button |
| Juke | Space / J | JUKE button |
| Dive | F / E / X or right click | DIVE button |
| Pass / run toggle, new play | R, N | Buttons under the field |
| Field goal, punt, timeout | G, U, T | Buttons under the field |
| Kneel on a kick return | K | KNEEL button |
| Pause | Esc / P | II button |

The full list is under **HOW TO PLAY** on the title screen and in the pause menu.

## Code layout

```
index.html          entry point (classic scripts under a global PG namespace, so file:// works)
css/style.css       retro UI theme for the DOM menus
js/core/            bitmap font, utilities, compressed save storage, synthesized audio
js/data/names.js    league, team and name data
js/league/          players, league setup, drive/play simulator, season/playoffs/offseason
js/game/            sprites, perspective field renderer, input, play engine, cinematics, match flow
js/ui/              title, new game, HQ, roster/FA/staff, schedule/standings/stats/history, offseason
js/main.js          app loop (fixed 60 Hz step), routing between menus and matches, saving
tests/              headless league test
tools/build_font.py rebuilds the DOM web font from the bitmap glyph data
```

## Tests

The league test simulates complete seasons (schedule, results, playoffs, offseason, draft,
free agency and save size) and checks the league's invariants:

```bash
node tests/league_test.js 3
```

The number is how many seasons to simulate. The browser game was also played through with
Playwright: a full match, every menu, a whole season, the playoffs, the offseason, the next
season and reloading a save, on desktop and in a phone-sized landscape view with touch input.

## Rebuilding the font

`js/core/fontdata.js` holds the glyphs. After editing them, regenerate the web font used by the
menus (requires `pip install fonttools`):

```bash
python3 tools/build_font.py
```
