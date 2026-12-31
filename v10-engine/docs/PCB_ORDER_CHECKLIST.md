# Ordering a factory-soldered controller board (rev C)

**For a parent. Nothing has been ordered.** Made 2026-12-15 (decision D123).

The factory (JLCPCB, the shop that made the first 5 boards) makes the board **and solders every
part on it**. Nobody at home solders the board.

**Why rev C?** Rev B (2 soldered boards, arrived 2026-12-29) works, but the motor driver's 2 sockets are mirrored: a normal
driver would burn in it. That was a drawing mistake. Rev C is the same board with that fixed, and C1 (one can) moved 8 mm. Same parts list.

**Before paying: the paper test (5 minutes, do not skip it).** Print `pcb/revC/revC_paper_test_1to1.pdf` at **100 %** ("actual size").
Measure the board outline: it must be **90 mm** wide. Lay it on foam or cardboard. Push the real driver's pins through the paper:
**EN on EN, VM on VM, DIR on DIR, all 16 pins on a circle.** Send a photo to Claude.

## The 3 files to upload

All in `pcb/revC/`:

| File | What it is |
|---|---|
| `v8_controller_revC_gerbers_JLCPCB.zip` | the board |
| `order/v8_controller_revC_BOM.csv` | the parts list (18 different parts) |
| `order/v8_controller_revC_CPL.csv` | where each part goes (30 parts, 114 solder joints) |

## Steps

1. Go to the JLCPCB order page. Upload the **gerbers zip**. It must show a board **90 x 70 mm, 2 layers**.
2. Leave the board options as they are. **PCB Qty: 5** (5 is the fewest they make).
3. Turn on **PCB Assembly**. Choose:
   - Assembly side: **Top**
   - **PCBA Qty: 2** (they solder 2, and send 3 bare boards as spares)
   - Confirm parts placement: **Yes**
   - If it asks Economic or Standard: take the one the page allows. These are all through-hole
     (hand-soldered) parts.
4. Upload the **BOM** file and the **CPL** file.
5. **The parts screen. This is the step that matters.** Every row needs a part picked.
   - 6 rows already have the factory's stock number. Check each says **in stock**.
   - 12 rows have no number. Click the row, search the name in the "Comment" column, and pick a
     part that matches the "Description" column **and says through-hole / plugin**.
   - Use the table "Parts: what to check" below.
   - If a part is out of stock and you can't find a match: **stop and ask**. Don't untick it.
6. The placement picture. Check these 6 things:
   - The 2 long black sockets sit on the 2 long rows of holes (ESP32). The 2 short ones on the
     TMC2209 rows.
   - Each white plug sits on its outline, at the **SLOTS** line.
   - **D1, D2, D3:** the stripe on the diode is at the end marked **BAND**.
   - **C1 and C2 (the cans):** the stripe on the can (minus) is on the **white half** of the circle.
   - **U4** (small black block): sits inside its box, in the square marked "Pololu ... OR U4".
   - The 5 holes marked EN VIN GND GND OUT stay **empty**. So do the 4 holes 12V 5V 3V3 GND.
   If a part looks turned or shifted, don't worry: with "Confirm parts placement: Yes" their
   engineer fixes it and shows you a picture to approve before they build.
7. Pick the slowest shipping to save money. The cart shows the real price. Pay only if you are
   happy with it.

## Parts: what to check

| On the board | Pick | Must be |
|---|---|---|
| R1 R7 R9 R10 R11 | 1 k resistor | through-hole, 1/4 W |
| R3 R6 | 10 k resistor | through-hole, 1/4 W |
| R8 | 100 k resistor | through-hole, 1/4 W |
| C3 C5 C6 | 100 nF capacitor | through-hole, legs 5 mm apart, 50 V |
| C4 | 10 nF capacitor | through-hole, legs 5 mm apart, 50 V |
| C1 | 220 uF **50 V** electrolytic | 10 mm wide, legs 5 mm apart |
| C2 | 470 uF **25 V** electrolytic | 8 mm wide, legs 3.5 mm apart |
| D1 | 1N5822 (C2476) | the big diode, DO-201AD |
| D2 | **P6KE18A** | ends in **A**, not CA |
| D3 | 1N5817 | DO-41 |
| Q1 | 2N3904 | TO-92 |
| F1 | RXEF200, or a 2 A resettable fuse | rated **30 V or more**, legs 5.1 mm apart |
| J1 J8 | B2B-XH-A (C158012) | 2 pins |
| J3 J6 | B3B-XH-A (C144394) | 3 pins |
| J2 J7 | B4B-XH-A (C144395) | 4 pins |
| U1 U1B | 1x19 **female** socket (C2897382) | 2.54 mm, straight, 8.5 mm high |
| U3 U3B | 1x8 **female** socket | 2.54 mm, straight, 8.5 mm high |
| U4 | K7805M-1000R3 (C5369649) or K7805-1000R3 | **5 V**, 3 pins in a row. Open its datasheet: pin 1 = Vin, pin 2 = GND, pin 3 = Vout |

The stock numbers come from the factory's own part pages (looked up 2026-12-15). I could not see
whether they are in stock today, and I could not open the U4 datasheet from here. Please check both.

## What it should cost (my estimate, not a quote)

| | Estimate |
|---|---|
| 5 bare boards | $5 to $10 |
| Soldering 2 of them (setup, labour, 228 joints) | $15 to $35 |
| The parts for 2 boards | $10 to $20 |
| Fees for parts they fetch from the warehouse | $0 to $55 |
| Shipping, slowest | $15 to $30 |
| **Total** | **about $60 to $150**, plus any import tax |

Soldering all 5 instead of 2 adds about $25 to $40.

**Ways to pay less**
- Solder 2, not 5 (already in the steps).
- Slowest shipping.
- **A closer factory does not make it cheaper.** US board-assembly shops don't post prices for 2
  boards; they quote by hand and I expect several hundred dollars. Closer only means faster.
- The cheapest board of all is the one already built: board #2 needs only **D1** and a good
  **power jack**. A local phone or TV repair shop could solder those 2 joints in 5 minutes.

## When the boards arrive (before anything is plugged in)

1. Plug **nothing** into the sockets. No ESP32, no motor driver.
2. Plug in the 12 V lead. Adapter into the wall.
3. Meter on **DC volts (20)**. Black tip in the **GND** hole.
4. Red tip in the **12V** hole: it must read **11 to 12.5**.
5. Red tip in the **5V** hole: it must read **4.9 to 5.1**.
6. Both right: unplug, then plug in the ESP32 (USB end at "USB this end") and the motor driver
   (its EN pin in the hole marked EN, on the right).
7. Wrong number: unplug and tell me the 2 numbers. Don't plug the ESP32 in.

## Still needed at home

- **Motor driver (TMC2209):** ours has loose pins (16 joints). Easier: buy one sold as
  "pins soldered" (about $8).
- **3 leads:** knob, START button, hall sensor (`docs/MAKING_LEADS.md`).
- **One thing not proven on any board yet:** the motor driver's data pin (test T6). If the driver
  doesn't answer, the fix is one short wire, not a new board.

## If you want the other regulator instead

The board also takes the Pololu D24V25F5 we already own (5 holes EN VIN GND GND OUT). Then delete
the U4 row from both files and solder the Pololu's 5 pins at home. **Never fit both.**
