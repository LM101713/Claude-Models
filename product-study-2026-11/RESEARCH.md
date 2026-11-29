# Odd Layer product study, November 2026: TwistLock and the alternatives

**Status:** research done, waiting for a decision on direction. No CAD has been started.
**Date of research:** 29 Nov 2026.

## 0. Summary

- **Don't build TwistLock as briefed.** Cable management is a strong category, but a
  twist-lock does not make people download a cable holder. The twist-to-lock cable holders
  found have **11–85 labelled downloads**. The category leaders are simple, need no hardware,
  print in one go, and come in several sizes.
- **Recommended: stay in cable management and fix the gap the category leader leaves open.**
  The product is a desk-edge dock for charging cables. Working name: **Odd Layer EdgeLock**.
  - It fits any desk or nightstand top from 12 to 45 mm thick with one print.
  - It goes on and off by hand in seconds, with no screws, tape, bolts or magnets.
  - It holds 4 charging cables so the plug can't slip off the edge and fall behind the
    furniture.
  - It is two flat parts, needs no supports, and has no print-in-place joint.
- **Why this one:**
  - **The demand is shown.** The leading desk-edge model has about 43–64k downloads (card
    snapshots, see §3).
  - **Its weaknesses are documented.** It needs bolts and has fixed hole sizes, and its
    designer warns that over-tightening breaks it. Every other screwless rival fits only one
    desk-thickness band, or needs the Customizer.
  - **The improvement shows in a photo:** the same print on a thin nightstand and a thick
    desk.
  - **It has the fewest failure points** of the options studied.
- **Runners-up:**
  - **An original print-in-place fidget:** the highest ceiling, but crowded, and it takes
    the most iterations to get the feel right.
  - **A two-part cable winder:** shown demand, but the niche is flooded, and what would make
    ours better can't be seen in a thumbnail.

## 1. How the data was gathered, and its limits

- **makerworld.com could not be read directly.** The environment's network now allows the
  site. However, MakerWorld answers automated requests with a Cloudflare bot check (HTTP 403,
  "Just a moment…"), and I did not try to get around it.
- **Figures come from web-search extracts of MakerWorld pages, and from two third-party
  mirrors:**
  - 3dsearch.net, which shows labelled Downloads / Likes / Makes.
  - 3dgo.app, which shows designers and dates.
- **Labels on the figures:**
  - **(L)** means the source labelled the figure (downloads, makes, likes, ratings).
  - **(U)** means the figure was unlabelled. Usually it is the pair of numbers on a
    MakerWorld card. I don't assume which number in a pair is downloads.
  - Mirror and card snapshots are **not dated**, so these are not live counts.
  - "inf." means an era inferred from the model ID. Dated IDs I found: 1,625,833 = 21 Jul
    2025; 1,998,712 = 15 Nov 2025; 2,723,037 = 26 Apr 2026.
- **I have not read the raw pages.** The search tool summarises page text, and some of its
  summaries disagreed with each other. Those cases are noted.
- **No figure here is invented or estimated.** The scores in §5 are my judgement and are
  marked as such.

## 2. How MakerWorld points work (why downloads ≠ points)

MakerWorld no longer publishes a fixed table of points per download. This section is pieced
together from MakerWorld's own posts and from secondary sources that agree with each other.

| Mechanism | What sources say | What it means for us |
|---|---|---|
| Weighted uses | A download counts 1 and a successful print counts 2. Each user counts once per model (forum, calculator sites) | A model that gets printed earns about 3× one that only gets downloaded. Short, reliable prints help |
| Age decay | MakerWorld's post on the 19 Mar 2026 points update says points per download fall as time since publication grows | The first weeks matter most. Launch with a full listing, not a draft |
| Quality floor | "Overall completeness" is now the baseline (same post). Secondary sources say models with only renders, plagiarised models and unprintable models earn nothing | **We need real print photos and a working print profile before publishing** |
| Tiers | June 2025 rework: 9 download/print tiers, each with its own multiplier | Hits are rewarded more than linearly. One forum estimate: one model with 20k downloads earns about as much as nine with 1k |
| Boosts | 12 points per Boost, or 15 for models in the Exclusive programme. Boost tokens go to people who print a lot. MakerWorld says Boosts are meant to reward design effort | A clever, well-documented design attracts Boosts. Exclusive is a licensing decision for you |
| Base rate | Bambu's 2025 figures: about 2.6M original models, of which "nearly 4,000" were downloaded and printed more than 1,000 times (secondary report) | Reaching 1k puts a model in roughly the top 0.15%. Most new uploads in every category get tens to hundreds of downloads (examples in §3–4) |

## 3. TwistLock: 22 competing MakerWorld cable models

(L) = labelled, (U) = unlabelled, nf = not found. Sources are MakerWorld model pages
(makerworld.com/models/ID) unless another source is named.

| ID | Model (designer) | Date | Downloads | Makes / prints | Likes / ratings | Design | Weaknesses seen |
|---|---|---|---|---|---|---|---|
| 13849 | Portable Cable Organizer / Winder (squinn, per 3dsearch) | 2023–24 (inf.) | **99,654 (L)** 3dsearch | 82,741 (label unclear) | 21,907 (label unclear) | Print-in-place reel with a side crank, 3 sizes | A "looser tolerances" remix exists on Printables (1391958), which points to tight joints |
| 878180 | Table side data cable clamp (CatMaster Lab) | late 2024 (inf.) | card pairs (U) 41.3k/14.6k → 64.5k/22.7k; 3dsearch icons ↓43.1k ♥15.2k | nf | see pairs | Desk-edge clamp tightened with bolts; 5 fixed holes (2×5.5, 3×5 mm) | Designer warns that over-tightening can break the body. Needs bolts. Fixed hole sizes |
| 2133463 | Cable Organizer V4 (Singh Design) | 19 Dec 2025 (3dgo) | pair (U) 57.5k/13.6k | nf | 1,064 comments (snippet) | Clip in S/M/L | Users rescale it to fit their cables |
| 1462919 | Ergonomic Cable Winder (designer unconfirmed) | early 2025 (inf.) | pair (U) 57.5k/13k | nf | nf | Winder, 3 sizes, holders added in a 2025 update | nf |
| 435873 | Cable Organizer (MagiikDesign) | mid-2024 (inf.) | pair (U) 44.4k/10.4k | nf | 4.9 (1.9k) (L; may be for one profile) | Clips for 1–6 cables | nf |
| 1114267 | Snap Cable Clip, print-in-place (TuTu) | V2 2 Dec 2025 | pair (U) 36.9k/9.6k | nf | nf | Print-in-place hinged clip, 15/18/30 mm | V2 had to add clearance and a more flexible hinge |
| n/a | Underware, Multiboard version (Hands on Katie) | nf | pairs (U) 34.6k/16k, 35.9k/16.4k | nf | nf | Modular under-desk channels | Needs the Multiboard/openGrid system |
| 1509676 | Easy Cable Winder (KL Worx) | 11 Jun 2025 (3dgo) | pairs (U) ~31.2k/8.1k | nf | **4.8 (~1k) (L)** | 2 parts: twist the top until it snaps, then wind; ~3.8 h | **The only twist-lock cable design with traction.** Needs supports; the lid sometimes locks instead of spinning; has an extra "Better Tolerances" profile |
| 926084 | Under desk cable management (mrGB) | 29 Dec 2024 | 4.3k (L) | 3k (L) | 1.1k likes (L) | Under-desk holder | nf |
| 39845 | Multi-Purpose Cable Management Set (buckler-bronze) | 13 Oct 2023 | 4k (L) | 2.9k (L) | 679 likes (L) | Clip set | Designer recommends TPU |
| 1793249 | Auto-Supported Modular Desk Edge Cable Organizer | 2025 (inf.) | nf | nf | 103–111 comments & ratings (L) | Screwless desk-edge clip | **Separate files for 20–25, 25–30 and 30–40 mm desks** |
| 1972572 | Under Desk Cable Clip – No Screws (Maxitors) | 8 Nov 2025 | nf | nf | nf | Friction clip on the desk edge | **Fits desks ≤ 25 mm only** |
| 3308616 | EDGE desk cable clamp | late 2026 (inf.) | nf | nf | no reviews yet | Printed M16×2 hand screw + loose pad; 15–40 mm; 4 slots | Pad isn't attached and can fall off. Screw clamp takes many turns |
| 3227967 | Cable Catcher | late 2026 (inf.) | nf | nf | 0 reviews (L) | Parametric clip on the desk edge | Desk thickness has to be set in the Customizer |
| 2223846 | CableClamp | 2025 (inf.) | nf | nf | nf | Edge or underside clamp with a threaded screw | Screw |
| 2079227 | Cable winder Pro | late 2025 (inf.) | unlabelled run "30 137 5 0 96 66" | nf | 5.0 (2) (L) | 1.1 h winder, cables ≤ 8 mm, Exclusive licence | nf |
| 2293004 | Cable Hero (DFV Tech) | 24 Jan 2026 | nf | nf | 4.9 (7) (L) | Print-in-place reel, ~6.1 h | Stiff off the bed ("twist firmly to break adhesion") |
| 1729606 | Cable Organizer | mid-2025 (inf.) | 318 (L) | 188 (L) | 167 likes (L) | nf | nf |
| 1625326 | SnailGrip modular cable management | mid-2025 (inf.) | **85 (L)** | 15 (L) | 97 likes (L) | **Twist anticlockwise to lock**; PLA base + TPU top | Advanced print; needs glue, hardware and post-processing |
| 1579601 | Cable Wrapper | mid-2025 (inf.) | **11 (L)** | 3 (L) | 4 likes (L) | **Twist to lock** | One commenter says it breaks |
| 2410311 | Rotating Quick-Access Cable Clip | late 2025 (inf.) | nf | nf | nf | **Rotate the buckle to lock**, 3–7 mm cables | nf |
| 2487115 / 2212978 / 1540915 | Recent winders: "Cable Winder/Roller", "Stackable Cable/Cord Winder", "Cable winder" (VD) | 2025–26 (inf.) | 39 / 13 / 3 (L) | 29 / 5 / 0 (L) | 8 / 2 / 7 likes (L) | Knob reels | Little traction: the long tail |

### What the cable data says

1. **The category is big and repeatable.** At least eight cable models show 31k–100k on
   their cards or mirrors, published from 2023 to late 2025.
2. **What the leaders share:** a single quick plate, no hardware, several sizes in one
   listing, and frequent version updates (TuTu V2, Singh V4).
3. **A twist-lock alone doesn't sell.** Dedicated twist-to-lock cable holders got 11 and 85
   labelled downloads. The only twist design with traction (Easy Cable Winder) uses the
   twist as a simple closure on a familiar job, and its reviews still complain about
   tolerances.
4. **Recurring complaints are fit and breakage:** tolerance tests, "better tolerances"
   profiles, V2s with more clearance, a body that cracks when the bolts are over-tightened,
   a hinge that had to be strengthened.
5. **Documented unmet need 1: a desk-edge mount that fits any desk without hardware.**
   Every screwless rival fits one band of desk thickness (≤ 25 mm; 20–25 / 25–30 / 30–40 mm;
   30 or 50 mm), or needs the Customizer. The rivals that do cover a range use a threaded
   screw (EDGE, CableClamp), and the category leader uses bolts.
6. **Documented unmet need 2: one holder for a range of cable sizes.** Holes are fixed
   (878180: 5 and 5.5 mm), and users rescale clips to fit.
7. **Winders lead the category but are now flooded.** They hold three of the top eight
   spots (99.7k L, 57.5k U, 31k U). Most winders published since mid-2025 show 3–39 labelled
   downloads.

## 4. Other categories

| Category | Strongest evidence | Saturation and recency | Fit with our brief |
|---|---|---|---|
| **Toys & games** | Cascade Connect (737254, 28 Oct 2024): 73.6k downloads / 40.1k makes / 25.5k likes (L). Articulated Crystal Dragon ~231k (U). Flexi Eeyore (Feb 2026): 355 / 130 / 592 (L) | Very crowded: about 18 near-identical flexi dragons in one search. Most leaders were uploaded in 2024 | Strong ceiling, but to stand out it needs a clever, original idea (Cascade) rather than a low-effort one |
| **Mechanical / fidget** | Musical Fidget (762990): 81.3k / 51.5k makes (L). 12-in-1 (856029): 81.1k / 55.6k (L). Toggle switch (467451): ~70k (U), about 20 min and 8 g. 10-star fidget (1755208, 2025): ~165k (U) | **Makes run at 55–68% of downloads**: the best print-through anywhere. About 18 near-identical spiral cones. Fusing of print-in-place parts is the top complaint | Highest upside and highest variance. Getting the feel right takes iterations. Odd Layer already has SlideLock |
| **Printer accessories** | Bambu Scraper Grip (12702): ~290k (U), 4.8 (7.2k) (L). H2D/H2S/H2C poop chute (1265042): 10,792 comments & ratings (L) | **H2C hotend storage already has more than 15 models.** H2C-only items show 29–219 ratings. Filament clips are saturated (new generic ones: 26 and 65 downloads (L)) | Small audience for H2C-only items; the H2 family as a whole is better. No real gap found |
| **Household tools** | BEVARA-style bag clip (1591742, mid-2025): 24.1k/19.7k (U). Toothpaste squeezer (2480576): 3.7k/2.9k (U). Bambu reports household as its fastest-growing category | A plain bag clip from Nov 2025 has 1,199 (L). The hits copy retail products | Large audience, but hard to be original |
| **Desk accessories** | No reliable counts found for phone or headphone stands | Many listings | Not enough evidence |
| **Everyday / keychains** | One-piece print-in-place keychain: 182 / 76 makes (L) | Long tail | Weak evidence |
| **Seasonal (Christmas)** | Mini snowmen (Nov 2025): 17.8k (U, match uncertain). 2026 entries published 8–16 Nov show 1–2 downloads so far | The 2026 wave started in early November, so we're late. Seasonal models lose most of their value after December | Poor timing |

## 5. Comparison of the strongest opportunities

Scores are **my judgement** (1 = poor, 5 = strong), based on the evidence above. The weights
follow the brief: originality, simplicity and audience count double.

| Criterion (weight) | A. TwistLock as briefed | **B. EdgeLock desk-edge dock** | C. Two-part cable winder | D. Original fidget | E. H2-series accessory | F. Household print-in-place gadget | G. Christmas fidget |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Audience size (×2) | 4 | 4 | 4 | 5 | 2 | 5 | 4 |
| Clear reason to download (×1.5) | 2 | **5** | 4 | 3 | 4 | 4 | 3 |
| Cheap and easy to print (×1.5) | 4 | 4 | 4 | 5 | 3 | 4 | 4 |
| Can be original and clearly better (×2) | 2 | **4** | 2 | 2 | 2 | 2 | 2 |
| Simple to develop; low tolerance risk (×2) | 3 | **4** | 3 | 2 | 4 | 3 | 3 |
| Demand shown in the niche (×1.5) | 2 | 4 | 4 | 5 | 2 | 3 | 2 |
| Room left in the specific gap (×1) | 1 | 3 | 2 | 1 | 1 | 1 | 1 |
| Points conversion: prints, Boosts, timing (×1) | 3 | 3 | 4 | 5 | 2 | 3 | 2 |
| **Weighted total (max 62.5)** | 34 | **49.5** | 42 | 43.5 | 32.5 | 40.5 | 34.5 |

Why the leading options scored as they did:

- **A, TwistLock as briefed:** the twist adds no benefit over a snap clip, and the evidence
  for it is 11–85 downloads. The lock fits are also exactly where competitors collect fit
  complaints.
- **B, EdgeLock:** the only option with a gap that is documented, visible in a photo and
  not yet filled. The closest rivals use a screw (EDGE, CableClamp), bolts (878180), or
  separate files per thickness.
- **C, two-part cable winder:** real demand, but more than 15 near-identical reels. Our
  improvements (no supports, no print-in-place, faster print) are real but invisible in a
  thumbnail, and recent entrants show 3–39 downloads.
- **D, original fidget:** the best print-through and Boost potential, but the most crowded,
  and getting the feel right takes repeated test prints. Kept as the runner-up.

## 6. Recommendation: Odd Layer EdgeLock (working name)

### What it is

A small dock that slides onto the edge of a desk, nightstand or shelf. Your charging cables
rest in it with the plug on top, so they can't slide off and fall behind the furniture. One
print fits tops from 12 to 45 mm thick. It goes on and comes off by hand in seconds, and
needs no screws, tape, bolts or magnets.

Listing hook: *"Your charger keeps falling behind the desk. One print fits any desk or
nightstand, no screws, no tape."*

### Why it should do well on MakerWorld

1. **Shown demand.** The leading desk-edge model has about 43–64k on its cards, and other
   desk-edge rivals have 100+ ratings. Nearly everyone with a phone has this problem at a
   desk or bedside.
2. **A clear, visible improvement over each rival:**
   - Over 878180: no bolts, and no cracking from over-tightening.
   - Over the friction clips: one print fits every thickness, with no separate files.
   - Over EDGE and CableClamp: no thread to print, and no 10+ turns to fit it.
   - Over the Customizer models: no setup step. MakerWorld reportedly gives customised
     models only download points.

   The cover photo can show the same part on a thin nightstand and a thick desk.
3. **Copies per user:** desk, nightstand, sofa table, kids' desks. Each print is a separate
   counted print.
4. **Low print and development risk:**
   - Two flat parts.
   - No supports and no print-in-place joint.
   - The only sliding fit doesn't affect whether it clamps.
   - Estimated 15–20 g and under an hour. These are estimates; CAD and slicing will confirm.
5. **It suits Odd Layer.** It is the same "the geometry does the work" approach as HOLDFAST,
   but much simpler, and it adds an everyday utility product to the line-up.

### Design targets (to be validated in CAD before anything is called finished)

| Target | Value |
|---|---|
| Top thickness range | 12–45 mm in one print (the rivals' ranges run from ≤ 25 to 15–40 mm) |
| Cables | 4 seats in two widths, for cables of about 3–6 mm. The plug can't fall through |
| Parts | 2 (body + locking jaw), each printed flat, no supports |
| Material | PLA or PETG, standard 0.4 mm nozzle, 0.2 mm layers |
| Print | ≤ 1 h and ≤ 20 g per dock (estimate) |
| Fits | Only one sliding fit, with ≥ 0.4 mm clearance. Clamping must not depend on that clearance |
| Install | By hand, no tools, < 10 s. Removal is just as quick and leaves no mark |

### Locking mechanism (both options are single solid parts, with no springs or threads)

- **Leading option: a self-locking sliding jaw.** This is the principle behind a bar
  clamp's sliding jaw.
  - The jaw is a collar on the dock's spine. You press it up under the desk, near the
    spine.
  - Any load that tries to lift the dock pushes on the jaw's far end. That tilts the collar
    so it jams on the spine.
  - It jams when the load sits at least h/(2μ) from the spine, where h is the collar length
    and μ is the friction coefficient. With an 8 mm collar and a cautious μ = 0.25 for PLA on
    PLA, that distance is 16 mm. The jaw meets the desk about 25 mm out, about 1.5× margin.
  - This works whatever the clearance, and the adjustment is continuous across the whole
    range.
  - To release it, press the tab that tips the collar back.
  - Main risk: how firmly it grips with only hand preload when a cable is tugged sideways.
    The calculations and a 10-minute printed test coupon will settle it.
- **Fallback: a self-locking wedge** at a 6–7° taper. It multiplies hand force about 8×, so
  it clamps harder, but each wedge covers only about 7 mm of thickness, so the kit would
  need 2–3 wedge sizes.

The twist-lock does not survive. If the final mechanism doesn't twist, the "TwistLock" name
doesn't fit. The search found no MakerWorld model named "EdgeLock" (the nearest is "Desk
Lock", 1353799).

### Risks

1. **Grip against a sideways cable tug** (above). Settled by calculation plus a printed
   coupon test.
2. **Rounded, bevelled or lipped desk edges.** The listing will say "flat edge", as EDGE's
   does. The jaw reach will clear typical undersides.
3. **The demand ceiling.** This niche has one big hit. EDGE (late 2026) is attacking the
   same gap with a screw. Speed matters, because points decay with age.
4. **I can't print here.** I will produce the model, a print profile and the slicing checks.
   The profile can only be called *tested* after a print on your H2C. Physical print photos
   are also required for points.

### After you approve

1. A parametric CAD script, in the same style as the HOLDFAST generator.
2. Mechanical checks: the jam or wedge calculations, interference across the full
   12–45 mm range, printer-error corners, an overhang scan, and re-reading every exported
   file from disk.
3. Print-ready 3MF and STL files, plus a 10-minute fit coupon.
4. A print profile and dimensional drawing, plus a short physical test plan for your H2C.
5. The MakerWorld listing:
   - copy;
   - a cover photo and render shot list;
   - print profiles for the A1, P1/X1, P2S and H2 families.

## 7. Decisions needed from you

1. **Direction:**
   - B, EdgeLock (recommended);
   - D, an original fidget (runner-up);
   - your original TwistLock brief, if you want it anyway.
2. **Licence:** standard, or the MakerWorld Exclusive programme (15 points per Boost
   instead of 12, but the model can't be posted on other sites).
3. **A test print slot on your H2C** before publishing. It turns a CAD-checked design into a
   tested one, and real photos are needed for points.

## Sources (main ones)

- MakerWorld, "Point System Improvement Announcement" (Mar 2026): https://makerworld.com/en/community/post/1676111
- Bambu Lab wiki, MakerWorld FAQ (Boost system): https://wiki.bambulab.com/en/makerworld/faq
- Weighted-use calculator (1× download, 2× print): https://printnexus.io/tools/makerworld-earnings-calculator
- Points overview (decay, quality floor): https://makerstats.io/makerworld-points/
- Forum estimate of hit vs long-tail earnings: https://forum.bambulab.com/t/questions-regarding-makerworld-points/53467
- Bambu 2025 MakerWorld figures: https://3dprintingindustry.com/news/bambu-lab-data-highlights-sustained-3d-printing-activity-and-creator-growth-on-makerworld-249474/ and https://aminsightasia.com/news/bambu-lab-2025-results/
- Mirrors with labelled stats: https://3dsearch.net (e.g. /model/portable-cable-organizer-winder-mw13849, /model/snailgrip-modular-cable-management-mw1625326, /model/cable-wrapper-mw1579601, /model/musical-fidget-mw762990, /model/cascade-connect-a-self-sorting-connect-4-mw737254) and https://3dgo.app/models/makerworld/
- MakerWorld collections with card pairs: https://makerworld.com/en/collections/19228815-cables-organizers, https://makerworld.com/en/collections/2281390-best-cable-management
- Competitor pages: https://makerworld.com/en/models/878180-table-side-data-cable-clamp, https://makerworld.com/en/models/3308616, https://makerworld.com/models/1793249, https://makerworld.com/en/models/1972572, https://makerworld.com/en/models/3227967-cable-catcher, https://makerworld.com/en/models/1509676-easy-cable-winder, https://makerworld.com/en/models/2293004
- Bambu Lab H2C launch details: https://www.tomshardware.com/3d-printing/bambu-lab-h2c-review
