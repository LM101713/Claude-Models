# Building 50 engines: who does what

Written 2026-11-28. **A plan, not a promise.** Every hour below is a guess until engine #1 is built
and timed. Nothing in it starts until **the buyer has approved a finished sample engine and paid a
deposit**. Anything to do with hiring, pay, taxes or contracts goes through your parents.

---

## The big picture

| Work | How much for 50 | Who |
|---|---|---|
| Printing | ~4,700 printer-hours (was 6,300, `docs/PRINT_TIME_REVIEW.md`) | our printers (8 total), a helper tends them |
| Controller boards | 50 boards | **sent out**: JLCPCB solders them |
| Metal parts (crankpins, shafts, rails, spacers) | ~1,100 pieces | **sent out**: CNC shop |
| Walnut bases, brass plates, crates | 50 each | your dad's shop |
| Painting / finishing | ~300 to 500 h (guess) | **sent out** to a paint shop, or a helper |
| Parts prep (inserts, bushings, harnesses) | ~150 h | helper |
| Final assembly, timing, testing | ~200 h | **you** |
| Burn-in (48 h each) | runs by itself | you start it and check it |
| Packing, certificate, shipping | ~50 h | you + a parent |

Rough total of hands-on work: **about 700 to 900 hours**, which is too much for one person
alongside school. That's why most of it gets **sent out** or given to **helpers**.

---

## 1. What gets sent out (paid per part, no employees)

| Job | Who | What we send them | Status |
|---|---|---|---|
| Soldered controller boards | JLCPCB (PCB assembly) | rev B board files + parts list | after engine #1 proves rev A |
| Crankpins, shafts, rails, spacers | JLCCNC or a local machine shop | drawings in `drawings/` + STEP files | order **1 set first**, test, then 50 |
| Paint and finish | a local auto-body or model paint shop (get 2 quotes) | 1 painted sample + colour spec | after the buyer picks the look |
| Bought parts (bearings, screws, inserts, motors, electronics) | suppliers in `docs/BOM.md` | the shopping list | after the deposit |

**Why send out first:** you pay per part, the quality is consistent, and nobody has to be hired.

## 2. What a helper could do (paid per job, set up by your parents)

Each job gets a **job sheet**: one page with pictures, the steps, and a check at the end, so a
helper can do it without you standing next to them.

| Job | About per engine | Skill needed |
|---|---|---|
| **Print tending:** start plates, take parts off, sort them into the engine's box | 0.5 h | easy |
| **Parts prep:** heat inserts, glue bushings, ream piston pins | 1.5 to 2 h | medium (after a training engine) |
| **Harnesses:** make the 5 leads with the JST plugs | 1 h | medium (soldering, outside) |
| **Sanding and primer** (if not sent out) | 3 to 5 h | medium, needs a ventilated space |
| **Packing** into the crate | 0.5 h | easy |

Good first helpers: family members, or a trusted older friend. Paying per finished job (for
example per engine's worth of parts prepped) is simpler than paying by the hour. Your parents
decide how this is set up.

## 3. What stays with you

These are the steps where the quality is decided:
- **Crank assembly and timing** (the trickiest part, you know it best).
- **Final assembly**: banks, heads, belt, electronics.
- **First power-up and QC checklist** (`docs/QC_CHECKLIST.md`), then start the **48 h burn-in**.
- **Final look-over**, sign the **certificate**, photo of each engine before it ships.
- **Talking to the buyer** (with a parent).

About **3 to 4 hours per engine**, so 150 to 200 hours total: roughly **4 engines a week** on
weekends and some evenings.

---

## 4. The order things happen

| Phase | What | Done when |
|---|---|---|
| **0. Engine #1** | Build it all the way, run tests T1 to T10, finish it to full quality, **time every step** | It runs, looks finished, burn-in passed |
| **1. The buyer says yes** | Photos + video to the buyer; he approves the look; **deposit paid** | Deposit received |
| **2. Order** | Metal sample set, rev B boards, bought parts for 5 engines; more printers (1 first, test the fits, then the rest); paint quotes | First 5 sets of parts in hand |
| **3. Pilot batch: 5 engines** | Build 5 with the helpers and job sheets; fix whatever was slow or went wrong | 5 engines pass burn-in |
| **4. Main batches** | Order parts for the other 45; build in **batches of 5 to 10** | All 50 pass burn-in |
| **5. Ship** | Batches to the buyer as they're done, if he agreed to that | All delivered |

**The rule:** the next phase only starts when the one before it is done. Most expensive mistakes
come from ordering for 50 before 5 have worked.

## 5. Things to settle with your parents first

- [ ] Who is the seller on paper (a parent or a small family business signs).
- [ ] A written agreement with the buyer: price, deposit, what "finished" means, delivery, warranty.
- [ ] Where the money goes (a separate account) and talking to an accountant about taxes.
- [ ] How helpers get paid, and whether insurance is needed.
- [ ] Where the work happens: printers, paint fumes, and soldering outside.

## 6. What I (Claude) do next

- [x] Job sheets for the helper jobs: `docs/jobs/` (2026-11-28).
- [ ] A finish plan: which parts become metal, the paint steps for each printed part, cost and time.
- [ ] A time log for engine #1, so the guesses above become real numbers.
- [ ] Rev B board files and JLCPCB assembly files, after engine #1 runs.
- [ ] **Over-the-air (OTA) firmware updates** (D108), before the engines ship: a WiFi service mode
      (WiFi off normally), password-protected upload from the laptop, automatic fallback to the
      old firmware if an update fails. USB stays the main way while we build engine #1.
      Ask the buyer: is there WiFi where the engines will sit, and could he share it for an update?
- [ ] Update this plan once the buyer answers his questions.
