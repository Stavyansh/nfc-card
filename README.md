# NFC card

A business card that is also a circuit board. Tap it with a phone and it opens [my portfolio](https://stavyansh.vercel.app), while seven red LEDs run a light pattern on the phone's own power. It has no battery, is the size of a bank card, and has a hole in the corner for a key ring.

**Status: designed and checked, not made yet.** The factory files are ready, but no board has been built or measured, and the light pattern's firmware is still to be written.

![3D view of the front](images/front.png)

![3D view of the back](images/back.png)

The seven LEDs are the seven stars of the Big Dipper, starting at the traveller's lantern. On the back, the key ring hole is Polaris, the star the northern sky turns around, and the lines are the trails of real stars at their true distances from it.

## How it works

```mermaid
flowchart LR
  P[Phone] <-->|13.56 MHz field| A[Antenna<br/>4 turns on the board]
  A <--> N[NT3H2111<br/>NFC chip, stores the link]
  N -->|harvested power| M[STM32L011<br/>runs the pattern]
  M -->|4 pins, 4 resistors| L[7 red LEDs]
```

- **The link comes first.** The microcontroller is meant to keep every LED off for about 300 ms, so the phone can read the link before the LEDs load the field.
- **Only one LED is on at any instant.** Fast switching makes several look lit, and the power needed stays the same however many LEDs there are.
- **Four pins drive seven LEDs** (charlieplexing), with 1 kΩ on each pin.
- **There is a fallback.** If the microcontroller fails, two 0 Ω resistors on the back (`BYPASS`) light the lantern straight from the phone.
- **It can be soldered by hand.** Under each part is a printed guide that the part then hides: one line for a resistor, two for a capacitor, an arrow for an LED and a triangle at pin 1 of a chip.

![Schematic](images/schematic.png)

[Schematic as PDF](images/schematic.pdf)

## Parts

| Part | Value | Size |
|---|---|---|
| U1 | NT3H2111W0FT1X, NFC chip with power output | SO-8 |
| U2 | STM32L011F4P6 microcontroller | TSSOP-20 |
| D1–D7 | red LED, low forward voltage | 0805 |
| R1–R4 | 1 kΩ | 0603 |
| C1, C2, C4 | 100 nF X7R | 0603 |
| C3, R5, R6 | left empty: antenna trimming and the bypass | 0603 |

## Checks

| Check | Result |
|---|---|
| KiCad design rules, unrouted connections, match with the schematic | 0 problems |
| KiCad electrical rules | 0 errors, 1 harmless warning ¹ |
| Every net compared with the intended circuit ([check_nets.py](hardware/check_nets.py)) | pass: 15 nets, 55 pins |
| Closed copper loops and vias in pads ([audit.py](hardware/board/audit.py)) | none |
| Factory files read back with a separate program (gerbonara) | nothing broken or shorted |

¹ The BOOT0 pin is tied to ground on purpose.

**Circuit simulation (ngspice).** All 18 normal cases and all 12 bypass cases pass ([results](sim/results.txt)):

| Phone field | Supply up in | Lowest supply | Power to spare, worst case |
|---|---|---|---|
| 1.2 A/m, weaker than the standard allows | 0.93 ms | 2.75 V | 20 % |
| 1.5 A/m, the weakest the standard allows | 0.77 ms | 2.75 V | 44 % |
| 5 A/m | 0.37 ms | 2.75 V | 87 % |

The power available from the field comes from NXP's own measurements ([AN11578](https://www.nxp.com/docs/en/application-note/AN11578.pdf), table 1), taken with a smaller antenna. The 1.5 A/m minimum is from ISO/IEC 14443-2.

## What is not proven

- **How much power a real phone delivers,** and how bright the LEDs look.
- **The antenna tuning.** It is calculated, not measured: about 2.7 µH, which with the chip's 50 pF resonates near 13.7 MHz.
- **Reading the link on every phone** while the LEDs run.

## Making one

Send [fab/zbotic-gerbers.zip](fab/zbotic-gerbers.zip) to the board maker. It holds the Gerber and drill files, named the way KiCad names them.

| Setting | Value |
|---|---|
| Layers, size | 2, 85.6 × 54 mm |
| Colour | blue with white print |
| Finish | HASL |
| Copper | 35 µm (1 oz) |
| Thickness | 0.8 mm, or 1.6 mm if that is cheaper |
| Smallest track and gap | 0.2 mm |
| Holes | 25 plated (0.3, 0.4 and 0.5 mm), 1 unplated 4 mm |

The name, links and QR code on the board are mine, so change them before making your own.

**Order of work:** solder everything except the NFC chip, program the microcontroller through the four pads on the back (3.3 V, never 5 V), and solder the NFC chip last.

## Repeat it

Open `hardware/nfc-card.kicad_pro` in KiCad 10, or run:

```sh
python3 sim/nfc_card.py                                        # circuit simulation
python3 hardware/check_nets.py                                 # nets against the intended circuit
python3 hardware/board/audit.py hardware/nfc-card.kicad_pcb    # copper loops, vias in pads
hardware/board/make_fab.sh                                     # factory files
hardware/board/render.sh                                       # the 3D pictures above
```

Needs KiCad 10, ngspice and Python with numpy.

## Credits

- [KiCad](https://www.kicad.org) and its symbol, footprint and 3D model libraries (CC-BY-SA 4.0 with the KiCad library exception).
- Lettering: [Share Tech Mono](https://fonts.google.com/specimen/Share+Tech+Mono) by Carrois Type Design, SIL Open Font License 1.1.
- Star positions: Yale Bright Star Catalogue, 5th edition (Hoffleit and Warren, 1991).
- The line on the back is Richard Feynman's.
- Earlier cards that showed what works: [WiHarper/nfc_card](https://github.com/WiHarper/nfc_card) (the 300 ms wait), [XuanyouLiu/pcb-business-card](https://github.com/XuanyouLiu/pcb-business-card) (the same NFC chip) and [Raziz1/PCB_Business_Card](https://github.com/Raziz1/PCB_Business_Card) (what happens when an LED draws too much). No files were copied from them.

The files made for this project are under the [MIT licence](LICENSE).
