# If D1 is backwards: how to fix it

**You only need this if D1 really is backwards.** Check first. It may be fine.

D1 is the big black diode next to the **12V IN** plug. Backwards, the board just stays off. Nothing burns.

---

## Step 1: is it backwards?

![right or backwards](img/d1fix/01_right_or_backwards.png)

Then the meter, on the **diode** setting. ESP32 and driver out. Nothing plugged in.

![meter test](img/d1fix/02_meter_test.png)

**Send Claude a photo and the number.** Wait for the answer before you cut anything.

## Step 2: ask JLCPCB first

If it's backwards, it's **their** mistake. The board says **K** and **BAND**. Your parents send them the photo
and ask for a new board or the money back. Once you cut D1 off, they may say no.

**Don't want to wait?** Fix one board and keep the other one as proof.

---

## Step 3: swap it (about 15 minutes)

**The trick: you don't clear any holes.** You cut the old diode off and solder the new one onto what's left.

**You need:** a new **1N5822**, flush cutters, small pliers, the iron, solder, the meter, **safety glasses**.
**Outside, in daylight, with an adult near you.** Iron at **725 °F**.

**1. Test the new diode.** Red on the end with **no** stripe, black on the **stripe** end: about **0.2 to 0.4**.
   Swap the probes: **OL**.

**2. Cut the old one off.** Cut both legs right next to its **black body**.

![cut](img/d1fix/03_cut_the_old_one.png)

**3. Bend the two stubs straight up** with the pliers. Leave them in the board.

![stubs](img/d1fix/04_two_stubs.png)

**4. Put solder on each stub first.** Touch it with the iron, count to 3, add a little solder. It should look shiny.

**5. Lay the new diode across the stubs.** The **stripe** goes to the **K** side (the right). Tape it down.

![new one](img/d1fix/05_new_one_on_top.png)

**6. Solder both ends.** The iron touches **both** wires. 3 to 4 seconds, add solder, take the iron away.
   Don't move it until it's hard. Wait 10 seconds before you do the other end.

**7. Cut off the extra leg.**

---

## Step 4: check

1. Pull the diode gently with your fingers. It must not move.
2. No loose wire bits on the board. Shake it over the trash.
3. The meter test from step 1 again: about **0.2 to 0.4**.
4. Send Claude a photo.

✅ Then go back to `docs/BOARD_DAY.md`, step 3.

| Problem | Do this |
|---|---|
| Solder won't stick | The iron isn't touching both wires, or the wire isn't clean. A little flux helps. |
| Still **OL** | The stripe is on the wrong side, or one end isn't joined. Photo to Claude. |
| You burned a wire or a pad came off | Stop. Use the other board. |
