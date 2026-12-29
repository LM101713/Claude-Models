# Check when you're home

None of these models has been printed. The files were measured and sliced on a computer. This list is what a
computer cannot tell you. Print in this order; each step can save you the next one.

## 0. Printing on an H3C

There is no H3C version of these files: the slicers available when they were made have no H3C profile. Use the `_H2C`
file, but **do not send it as it is**.

1. Open the `_H2C.3mf` in Bambu Studio on your computer, updated to a version that lists the H3C.
2. Change the printer to **H3C, 0.4 mm nozzle**. If asked about changed settings, keep them (transfer).
3. Pick your PLA and the plate that is really on the printer. If a part sits off the plate, use Arrange.
4. Check that these survived the switch, because Studio can reset them:

| | Layer height | Walls | Infill | Brim | Supports |
|---|--:|--:|---|---|---|
| Test plate, ring test, fidgets, Mini | 0.20 mm | 2 | 15 % gyroid | **No-brim** | off |
| Regular | 0.20 mm | 2 | 10 % gyroid | No-brim | off |
| Keychain | 0.24 mm, 8 top layers | 2 | 15 % gyroid | No-brim | off |

**No-brim matters most on the ring test and fidgets:** a brim would glue the rings together.

5. Slice again, look through the preview, then print. The times in this list are for an H2C, so yours will differ.

**Fewer prints:** `spikeroll-family/profiles/Plate_1_Tests_H2C.3mf` holds the test plate and ring gap test together
(56 min on an H2C). `Plate_2_Rollers_H2C.3mf` holds all three rollers (103 min). The settings above are stored per part.

## 1. Test plate (about 40 min, 11.5 g)

`spikeroll-family/profiles/SpikeRoll_Test_Plate_*.3mf`: a slice of each roller plus the real keychain loop.

- [ ] **Tips:** clean, not stringy or blobby. Look hardest at the finest spikes on the Regular piece
- [ ] **Undersides of the big spikes:** smooth, no drooping. This is the steepest overhang on each size
- [ ] **Feel:** can you tell the three textures apart with your eyes closed, on every size?
- [ ] **Sharpness:** squeeze each piece for 30 seconds. Anything that hurts?
- [ ] **Loop hole:** a key ring goes through and turns freely
- [ ] **Loop strength:** pull hard, then bend it sideways. White marks or a crack mean stop

## 2. Ring gap test (about 25 min, 7.5 g)

`polygon-fidgets/profiles/Ring_Gap_Test_*.3mf`: three tiny pentagons with different gaps. Count the dimples on top.

- [ ] **2 dimples (0.45 mm)** is what the fidgets use. Does the middle pop free, slide both ways and stay in?
- [ ] If it is stuck but **3 (0.55 mm)** moves, tell me "use 3"
- [ ] If it is sloppy but **1 (0.35 mm)** moves well, tell me "use 1"

## 3. Triangle and pentagon, without stick first

- [ ] Every ring comes loose without tools
- [ ] All rings pop up **and** down, and hold their shape when you let go
- [ ] No ring falls out when you shake it, press hard, or squeeze two sides. The simulation treats rings as stiff;
      real ones bend. **The triangle's long sides are the most likely to flex**
- [ ] Do they click? Don't write "click" on the page unless they do
- [ ] **With stick:** twirl it, then push the stick sideways. It is the weak point, because its layers run across it

## 4. The three rollers

- [ ] Each stays put on the bed to the last layer with no brim. The Mini and Keychain are the narrowest
- [ ] The Regular and Mini roll smoothly on a table
- [ ] The socket under the Regular and Mini closes to a clean point inside
- [ ] Drop each one from desk height. Any chipped tips?
- [ ] Carry the keychain on your keys for a week. Look at the loop and the tips

## 5. Before you publish

- [ ] Real photos of everything
- [ ] Correct the weights and times on the pages from your own prints
- [ ] Check whether MakerWorld allows different sizes as profiles on one model
- [ ] On an A1, A1 mini or P1S: borrow one or ask a tester. Your own prints only prove your own printer
