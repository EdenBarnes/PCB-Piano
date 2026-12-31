# PCB Piano

A small DIY electronic instrument built around a 555 timer. Touch the stylus to
a key to play a note, over one octave from C4 to C5.

| Folder | Contents |
|---|---|
| `kicad/` | Schematic and circuit board (KiCad) |
| `bom/` | Parts list, order calculator, and prices |
| `manual/` | Assembly and theory manual (LaTeX) |

To build one, download the manual, BOM, and board manufacturing files from the
[Releases page](https://github.com/EdenBarnes/PCB-Piano/releases). Start with the
manual, then order the parts using the BOM.

## License

Copyright (c) 2026 Eden Barnes

- Hardware design and BOM: CERN-OHL-S-2.0 (see LICENSE)
- Manual: CC BY-SA 4.0 (see manual/LICENSE)
- Symbol and footprint library: CC BY-SA 4.0 (see kicad/libs/LICENSE)
- Parts made by others: see THIRD_PARTY.md
- Logo and artwork: not covered by these licenses, see below

### Hardware notice

This source describes Open Hardware and is licensed under the CERN-OHL-S v2. You
may redistribute and modify it, and make products using it, under the terms of
the CERN-OHL-S v2.

This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF
MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE.
Please see the CERN-OHL-S v2 for applicable conditions.

Source location: https://github.com/EdenBarnes/PCB-Piano

As per CERN-OHL-S v2 section 4, if you make hardware based on this source, you
must keep the Source Location visible on the circuit board.

If you change the design, please mark the board "Modified version".

### Logo and artwork

The Logo and the Artwork are not covered by the licenses above.

#### The Logo

The interlocking triangles mark, copyright (c) 2026 Eden Barnes. It is on the
back of the circuit board and in the manual.

<img src="manual/images/logo.svg" alt="The Logo" width="160">

Files:

- [`manual/images/logo.svg`](manual/images/logo.svg)
- [`manual/images/logo.pdf`](manual/images/logo.pdf)
- [`kicad/art/pcb-piano-art.pretty/Eden_Logo.kicad_mod`](kicad/art/pcb-piano-art.pretty/Eden_Logo.kicad_mod)

#### The Artwork

"Silly Kitty", a set of two drawings, copyright (c) 2026 Jun Barnes, used with
permission. "The Artwork" means both drawings, together or separately.

| Front of the board | Back of the board |
|:---:|:---:|
| <img src="kicad/art/Silly_Kitty_Piano.png" alt="Silly Kitty, front of the board" width="160"> | <img src="kicad/art/Silly_Kitty.png" alt="Silly Kitty, back of the board" width="160"> |
| [`Silly_Kitty_Piano.png`](kicad/art/Silly_Kitty_Piano.png) | [`Silly_Kitty.png`](kicad/art/Silly_Kitty.png) |
| [`Silly_Kitty_Piano.kicad_mod`](kicad/art/pcb-piano-art.pretty/Silly_Kitty_Piano.kicad_mod) | [`Silly_Kitty.kicad_mod`](kicad/art/pcb-piano-art.pretty/Silly_Kitty.kicad_mod) |

#### Terms of use

These terms cover the files listed above and every copy of the Logo and the
Artwork in this project, including those in the circuit board files.

You may reproduce the Logo and the Artwork only as part of exact, unmodified
copies of the circuit board and its manual, and only for non-commercial
use. You may not use either one separately.

If you change the design, or make it for commercial use, remove the Logo, the
Artwork, and the artwork credit first.

"Commercial use" means making or selling boards or kits for profit. Personal
use, teaching, and sharing or selling boards at cost are not commercial use.

Filling in BOM quantities or prices, choosing a board color, and order numbers
added by the board manufacturer do not count as changes.

Everything else printed on the circuit board is covered by CERN-OHL-S v2.
