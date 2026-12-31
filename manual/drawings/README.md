# Manual drawings

- `board-top.svg`: the top of the board. Every other drawing starts from this.
- `board-layout.svg`: a copy of the board with bubbles and pointers added by hand.
- `parts/`: one drawing per part.
- `steps.toml`: which parts each step adds, and how it is framed.
- `make_steps.py`: builds the drawings in `steps/` from the files above.

## Making the step drawings

    python make_steps.py --pdf

This also exports the PDFs that the manual uses to `../images/`, including the board
layout. It needs Python 3.11 or newer, and Inkscape for the PDFs. Add a step number
to do only that one, such as `python make_steps.py 05 --pdf`.

Running it again replaces only the layers whose names start with "Auto", which are
locked. Labels, Notes, any layers you add, and the page size are kept. Use
`--fresh 05` to throw away your changes to a step and start again.

## Changing the board

Edit `board-top.svg`. To update `board-layout.svg`, delete its "Board top" layer,
copy that layer from `board-top.svg`, use Edit > Paste > In Place, and move it to
the bottom. Keep the names of the holes, such as `U1-hole-1`, and of the rectangle
called `board`. The script uses them to place the parts.

## Adding a part

Copy the closest drawing in `parts/`, change it, and list it in `steps.toml`. Each
part has two layers:

- **Part**: the artwork. Names starting with "below" are the leads under the board,
  which are hidden once the part is fitted.
- **Markers**: dots that aren't drawn. The red `anchor` sits at the middle of the
  part's holes, level with the board. The blue `label` is where its bubble goes. The
  green `pin-1`, `pin-2`, and so on mark the ends of the leads.
