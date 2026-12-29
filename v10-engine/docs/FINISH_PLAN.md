# Finish plan: making it look like a $12,500 engine

Written 2026-11-28. Based on the CAD renders in `renders/` (from 2026-11-15) and the parts list in
`docs/PRODUCTION_PARTS_PLAN.md`. **Nothing here is proven yet:** a finish only counts once it has
been tried on a real printed part and looked at in daylight. Every cost is a guess until we have
quotes.

**The goal:** nobody should be able to tell it was 3D printed from a normal viewing distance (about
1 m, slightly above, 3/4 view), and the parts you touch should feel solid.

---

## 1. What looks cheap right now (worst first)

From the renders. These are design problems, so they're fixed in CAD before the finish even starts.

| # | Problem | Why it looks cheap | Fix |
|---|---|---|---|
| 1 | **Valve covers are plain flat boxes** (**redesigned 2026-11-28**, D104: fins + nameplate, test print `PRINT_THIS_FIRST/NEXT_F2t_valve_cover_test_LAYER_0.20mm.3mf`) | They're the biggest, most-looked-at parts, and there's no detail on them | Make them **machined aluminium** with fins or ribs and engraved lettering (section 2). The biggest single upgrade. |
| 2 | **No spark plug wires** | Every real V8 has 8 wires running to the plugs; without them it looks unfinished | 8 real silicone wires (7 or 8 mm look, coloured), routed in printed looms. Cheap, big effect. |
| 3 | **Intake looks lumpy** (blobby runners, chunky lid) | Soft, undefined shapes read as "toy" | Redesign with crisper edges and clear runner shapes; turned-aluminium lid. |
| 4 | **Headers look faceted** (flat facets on the collectors) | Real pipes are perfectly smooth | Smoother CAD export (more facets), print the pipes so the layer lines run along them, sand, metallic paint. |
| 5 | **Large flat sides on the block and pan** | Big flat plastic areas show every layer line and dent | Add casting-style detail: ribs, bosses, bolt heads, a raised part number. Breaks up the surface and hides imperfections. |
| 6 | **Front accessories are black blobs** | Pulleys without grooves or spokes look fake | **Turned aluminium pulleys and damper** with real grooves (section 2). |
| 7 | **Black brackets and stand look like workshop parts** | Utility parts in the main view | Hide them under the walnut base, or make them a deliberate finished part (satin black, chamfered edges). |
| 8 | **Brass plate sits off to the side** | Looks added on afterwards | Centre it on the front edge of the walnut base, flush-mounted. |

The renders are CAD previews, not photos. Some of this may look better or worse once a real one is
painted, so we judge again on engine #1.

---

## 2. Which parts become metal

Only the parts people **look at most** or **touch**. Everything else stays printed and painted.

| Part | Now | Becomes | Finish | Rough cost per engine (guess, needs quotes) |
|---|---|---|---|---|
| **31 valve covers (2)** | printed | CNC aluminium | brushed with polished fin tops, or black anodized with the fin tops machined bright; engraved name | $50 to $120 for the pair |
| **44 damper** | printed | turned aluminium | machined grooves + a painted timing mark | $8 to $20 |
| **Front pulleys** (crank, alternator, idlers) | printed | turned aluminium | grooves, brushed | $10 to $25 |
| **36 intake lid / air cleaner** | printed | turned aluminium | polished or brushed | $15 to $35 |
| **31B oil caps (2)** | printed | turned aluminium | knurled edge, polished | $4 to $10 |
| **36C throttle body** | printed | turned aluminium | brushed | $8 to $20 |
| **Total** | | | | **about $95 to $230 per engine** |

**Design change this causes:** aluminium isn't magnetic. The covers are held on with magnets now,
so the metal covers need **magnets glued into pockets on the cover too** (magnet to magnet). I'll
change the CAD when we get there.

**Plan:** order **one set** for engine #1 first. Look at it next to the painted parts. Only then
order 50.

---

## 3. Paint and finish for the printed parts

All production parts are **ASA**. It sands well and takes automotive primer and paint. Every step
gets tested on a **test piece** first.

### The basic process (every visible printed part)
1. **Sand** the visible faces: 220 grit, then 400. Wet-sand where you can.
2. **Filler primer** (automotive, spray), 2 to 3 light coats.
3. **Sand** again with 400 when dry. Fill any pits with spot putty, then prime again.
4. **Colour** coat, 2 to 3 light coats.
5. **Clear coat**, satin or gloss as below.

### By part

| Parts | Finish | Notes |
|---|---|---|
| Crankcase, cylinder banks, oil pan, front cover, bellhousing | **Satin black** (or the buyer's colour) | Casting-style detail added in CAD first (problem 5) |
| Cylinder heads | **Cast-aluminium silver** (metallic, satin clear) | Looks like real aluminium heads |
| Headers and collectors | **Stainless / ceramic-coat look** (metallic) | Smooth CAD export first (problem 4) |
| Intake base, runners | Metallic silver or body colour | Lid becomes metal |
| Plug boots | Translucent PETG, **unpainted** | Already designed that way |
| Brackets, stand plate | Satin black | Or hidden under the base |
| Moving parts (crank, rods, pistons) | **No paint** | Paint would wear off and change the fits. Only seen through the windows. |

**Never paint:** bearing seats, insert holes, rail holes, mating faces. Mask them with tape or
plugs. Paint is thick enough to ruin a fit.

### Where to print the best surface
- Print each visible part with its **show face up or on the side**, never on supports.
- Put the **seams** at the back or along an edge.
- Join lines between parts go along natural panel lines (where a real engine has a gasket).

---

## 4. Time and money per engine (guesses)

| Step | Time per engine | Notes |
|---|---|---|
| Sanding | 2 to 3 h | Faster in batches of 5 to 10 |
| Primer + sand + colour + clear | 1.5 to 2 h of hands-on work | Spread over 2 to 3 days of drying |
| Masking | 0.5 h | Reusable printed masking plugs help |
| Plug wires + looms | 0.5 h | |
| **Total finishing** | **about 4.5 to 6 h** | Or send it out: get 2 quotes from paint shops |

| Extra cost | Per engine |
|---|---|
| Machined aluminium parts | $95 to $230 (needs quotes) |
| Primer, paint, clear, sandpaper | about $15 to $25 |
| Plug wires + looms | about $5 |
| **Total extra** | **about $115 to $260** |

The parts list is about $261 per engine now, so this roughly doubles the parts cost. On a
$12,500 engine that's still a small share, and it's the part buyers actually see.

---

## 5. Feel

- **Weight:** a light engine feels cheap. The **2-inch walnut base** does most of this. The metal
  covers add more. If it still feels light, add a steel plate inside the base.
- **Movement:** smooth and quiet, no clicks or wobble. That's what tests T1 to T10 are for.
- **Screws:** all stainless, all the same type, slots and hex lined up the same way. Hide them
  where possible.
- **Gaps:** even gaps between covers and parts. Check with a feeler card.
- **Unboxing:** crate with fitted foam, owner's card, certificate of authenticity, cotton gloves.

---

## 6. Tests on engine #1 (before anything is ordered for 50)

- [ ] Paint test piece: one ASA panel through the whole process. Look for layer lines in daylight.
- [ ] Mask test: does a painted insert hole still take its insert? Does a painted cover still fit?
- [ ] One set of aluminium parts (covers, damper, pulleys) from a CNC quote.
- [ ] Engine #1 fully finished, photographed at the buyer's angle, next to the CAD.
- [ ] Ask: "Could you tell it was printed?" Show it to someone who doesn't know.
- [ ] Time every step, then update section 4.

## 7. Decisions for you (and the buyer)

1. **Colours:** satin black block with silver heads (classic), or the buyer's colours?
2. **Valve covers:** brushed aluminium, or black with bright fins?
3. **Name on the covers:** a brand, the buyer's company, or plain?
4. **Painting:** you and helpers, or send it to a paint shop?
