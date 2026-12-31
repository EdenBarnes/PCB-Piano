"""Build the assembly step drawings from the board, the parts and steps.toml.

    python make_steps.py             make or update every drawing
    python make_steps.py 05 10       only the drawings whose names start with 05 or 10
    python make_steps.py --pdf       also export PDFs with Inkscape, the board layout too
    python make_steps.py --fresh 05  throw away manual edits and start again

Running it again replaces only the layers whose names start with "Auto".
The Labels and Notes layers, any layers you add, and the page size are kept.
The manual draws the border around each picture.

Needs Python 3.11 or newer. PDF export needs Inkscape.
"""
import copy, math, re, shutil, subprocess, sys, tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SVG = "http://www.w3.org/2000/svg"
INK = "http://www.inkscape.org/namespaces/inkscape"
SODI = "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
XLINK = "http://www.w3.org/1999/xlink"
for prefix, uri in (("", SVG), ("inkscape", INK), ("sodipodi", SODI), ("xlink", XLINK)):
    ET.register_namespace(prefix, uri)

# The viewing angle. The part drawings are drawn at this angle, so changing it
# means redrawing them.
TURN = math.radians(-20)
TILT = math.radians(52)
COS, SIN = math.cos(TURN), math.sin(TURN)
FLAT, TALL = math.sin(TILT), math.cos(TILT)
THICKNESS = 1.6


# ---- small helpers

def tag(name):
    return f"{{{SVG}}}{name}"

def label_of(e):
    return e.get(f"{{{INK}}}label") or e.get("id") or ""

def num(v):
    return f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) >= 0.0005 else "0"

def make(name, parent=None, label=None, layer=False, locked=False, **attrs):
    e = ET.Element(tag(name)) if parent is None else ET.SubElement(parent, tag(name))
    for k, v in attrs.items():
        e.set(k.replace("_", "-"), v if isinstance(v, str) else num(v))
    if label:
        e.set(f"{{{INK}}}label", label)
    if layer:
        e.set(f"{{{INK}}}groupmode", "layer")
    if locked:
        e.set(f"{{{SODI}}}insensitive", "true")
    return e

def read_style(e):
    return dict(p.split(":", 1) for p in (e.get("style") or "").replace(" ", "").split(";") if ":" in p)

def write_style(e, style):
    e.set("style", ";".join(f"{k}:{v}" for k, v in style.items()))

def times(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n
    return (a*g + c*h, b*g + d*h, a*i + c*j, b*i + d*j, a*k + c*l + e, b*k + d*l + f)

def matrix(text):
    """Read an SVG transform attribute."""
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in re.findall(r"[-+]?[\d.]+(?:e[-+]?\d+)?", args)]
        if name == "matrix":
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            x, y = v[1:3] if len(v) > 2 else (0, 0)
            t = (c, s, -s, c, x - c*x + s*y, y - s*x - c*y)
        else:
            sys.exit(f"Can't read the transform '{name}'.")
        m = times(m, t)
    return m

def circles(root):
    """Centre of every circle, by name, with group transforms applied."""
    found = {}
    def walk(e, m):
        m = times(m, matrix(e.get("transform")))
        if e.tag in (tag("circle"), tag("ellipse")):
            x, y = float(e.get("cx", 0)), float(e.get("cy", 0))
            p = (m[0]*x + m[2]*y + m[4], m[1]*x + m[3]*y + m[5])
            for name in {label_of(e), e.get("id")}:
                if name:
                    found[name] = p
        for child in e:
            walk(child, m)
    for child in root:
        walk(child, (1, 0, 0, 1, 0, 0))
    return found


# ---- the board

class Board:
    def __init__(self, file, style):
        root = ET.parse(file).getroot()
        self.layers = root.find(f"{tag('g')}[@id='board-top']")
        outline = root.find(f".//{tag('rect')}[@id='board']")
        if self.layers is None or outline is None:
            sys.exit(f"{file.name} needs a 'board-top' layer and a 'board' rectangle.")
        self.outline, self.style = outline, style
        x, y, w, h = (float(outline.get(k)) for k in ("x", "y", "width", "height"))
        self.middle = (x + w/2, y + h/2)
        self.holes = {k: v for k, v in circles(root).items() if "-hole-" in k}

    def spot(self, p, height=0):
        """Where a point on the board, raised by height, lands in the drawing."""
        x, y = p[0] - self.middle[0], p[1] - self.middle[1]
        return (x*COS - y*SIN, (x*SIN + y*COS)*FLAT - height*TALL)

    def depth(self, p):
        return (p[0] - self.middle[0])*SIN + (p[1] - self.middle[1])*COS

    def pins(self, ref):
        """The component's holes, without its mounting holes."""
        pins = {k.split("-hole-")[1]: p for k, p in self.holes.items() if k.startswith(ref + "-hole-")}
        solder = {k: p for k, p in pins.items() if not k.startswith("m")}
        if not (solder or pins):
            sys.exit(f"{ref} has no holes in the board drawing.")
        return solder or pins

    def point(self, at):
        """A hole, by name, or any other point given as [right, down] on the board."""
        if isinstance(at, str):
            if at not in self.holes:
                sys.exit(f"The board drawing has no hole called {at}.")
            return self.holes[at]
        x, y = float(self.outline.get("x")), float(self.outline.get("y"))
        return (x + at[0], y + at[1])

    def center(self, ref):
        if ref == "board":
            return self.middle
        pins = self.pins(ref).values()
        return tuple(sum(v)/len(pins) for v in zip(*pins))

    def flat(self, height=0):
        """The transform that tilts flat board artwork."""
        x, y = self.spot((0, 0), height)
        return f"matrix({COS:.6f},{SIN*FLAT:.6f},{-SIN:.6f},{COS*FLAT:.6f},{x:.4f},{y:.4f})"

    def draw(self, parent):
        side = copy.deepcopy(self.outline)
        side.set("id", "board-side")
        side.set(f"{{{INK}}}label", "Board thickness")
        side.set("transform", self.flat(-THICKNESS))
        write_style(side, {"fill": "#bdbdbd", "stroke": "#000000", "stroke-width": "0.3"})
        parent.append(side)
        top = copy.deepcopy(self.layers)
        top.set("transform", self.flat())
        for layer in list(top):
            name = label_of(layer)
            if name in self.style["hide_layers"]:
                top.remove(layer)
                continue
            for e in layer.iter():
                s = read_style(e)
                if e.get("id") == "board":
                    s["fill"] = self.style["board_color"]
                elif name == "Printing":
                    s = {k: self.style["printing_color"] if v == "#000000" else v for k, v in s.items()}
                elif name.startswith("Keys") and s.get("stroke", "none") != "none":
                    s.update({"stroke": self.style["key_line_color"], "stroke-width": "0.2"})
                if s:
                    write_style(e, s)
        parent.append(top)


# ---- the parts

def lighten(color):
    """Fade a gray so that parts already fitted stay in the background."""
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return color
    return "#" + "".join(f"{255 - max(0, round((255 - int(color[i:i+2], 16) - 60)*0.8)):02x}" for i in (1, 3, 5))

class Part:
    def __init__(self, file):
        if not file.exists():
            sys.exit(f"There is no part drawing called {file.name}.")
        self.root = ET.parse(file).getroot()
        self.art = self.root.find(f"{tag('g')}[@id='part']")
        self.marks = circles(self.root)
        if self.art is None or "anchor" not in self.marks:
            sys.exit(f"{file.name} needs a 'part' layer and an 'anchor' marker.")

    def mark(self, name):
        """A marker's position measured from the anchor."""
        a, m = self.marks["anchor"], self.marks.get(name)
        return m and (m[0] - a[0], m[1] - a[1])

    def draw(self, parent, name, at, look="new"):
        a = self.marks["anchor"]
        g = make("g", parent, name, id=name, transform=f"translate({num(at[0]-a[0])},{num(at[1]-a[1])})")
        art = copy.deepcopy(self.art)
        if look != "new":
            for group in list(art.iter()):
                for e in list(group):
                    if label_of(e).startswith("below"):
                        group.remove(e)
        for e in art.iter():
            if e.get("id"):
                e.set("id", f"{name}-{e.get('id')}")
            for key in (f"{{{INK}}}groupmode", f"{{{SODI}}}insensitive"):
                e.attrib.pop(key, None)
            s = read_style(e)
            if s and look not in ("new", "seated"):
                if s.get("stroke", "none") not in ("none", "#ffffff"):
                    s["stroke"] = "#555555" if look == "fitted" else "#777777"
                    if look == "optional":
                        s["stroke-dasharray"] = "0.7,0.6"
                        s["stroke-linecap"] = "butt"
                if "stroke-width" in s and not label_of(e).startswith("lead"):
                    s["stroke-width"] = num(float(s["stroke-width"].replace("px", ""))*0.45)
                if s.get("fill", "none") != "none":
                    s["fill"] = lighten(s["fill"]) if look == "fitted" else "#ffffff"
                write_style(e, s)
        for child in list(art):
            g.append(child)
        if art.get("transform"):
            g.set("transform", g.get("transform") + " " + art.get("transform"))


# ---- one drawing

def draw_label(parent, text, at, size):
    width = max(size*2, len(text)*size*0.66 + size*0.8)
    g = make("g", parent, text, id="label-" + text)
    make("rect", g, id=f"label-{text}-box", x=at[0]-width/2, y=at[1]-size, width=width, height=size*2, rx=size,
         style="fill:#ffffff;stroke:#000000;stroke-width:0.35")
    t = make("text", g, id=f"label-{text}-text", x=at[0], y=at[1]+size*0.36,
             style=f"font-family:Arial, 'Liberation Sans', sans-serif;font-size:{num(size)}px;"
                   "font-weight:bold;text-anchor:middle;fill:#000000;stroke:none")
    t.text = text

def draw_step(step, before, board, part_for, load, out, fresh):
    new, lift = step["new"], step.get("lift", 0)
    finished = step.get("finished", False)
    part_for = part_for | step.get("swap", {})
    layers = {}
    def auto(name, title):
        layers[name] = make("g", label="Auto: " + title, layer=True, locked=True, id="auto-" + name)
        return layers[name]
    under, base = auto("under", "behind the board"), auto("board", "board")
    fitted, guides, added = auto("fitted", "parts already fitted"), auto("guides", "guide lines"), auto("new", "new parts")
    inset = auto("inset", "inset")
    board.draw(base)

    for ref, optional in sorted(before.items(), key=lambda t: board.depth(board.center(t[0]))):
        load(part_for[ref]).draw(fitted, ref, board.spot(board.center(ref)),
                                 "seated" if finished else "optional" if optional else "fitted")

    def guide(name, a, b, layer=guides):
        make("path", layer, name, id=name, d=f"M {num(a[0])},{num(a[1])} L {num(b[0])},{num(b[1])}",
             style="fill:none;stroke:#000000;stroke-width:0.25;stroke-dasharray:0.8,0.7")

    spots = []
    for ref in sorted(new, key=lambda r: board.depth(board.center(r))):
        part, center = load(part_for[ref]), board.center(ref)
        at = board.spot(center, lift)
        part.draw(added, ref, at)
        spots.append((ref, at, part.mark("label") or (0, -8)))
        for pin, hole in board.pins(ref).items():
            tip, flat = part.mark("pin-" + pin), board.spot(hole)
            if tip is None:                # resistors work either way round
                ends = [part.mark("pin-a"), part.mark("pin-b")]
                if None in ends:
                    print(f"  {ref}: the part drawing has no marker for pin {pin}")
                    continue
                tip = min(ends, key=lambda m: abs(at[0] + m[0] - flat[0]))
            guide(f"{ref}-guide-{pin}", (at[0] + tip[0], at[1] + tip[1]), flat)
    # Lines that pass into a part are drawn over it as far as its hole.
    for extra in step.get("extra", []):
        tip = load(extra["part"]).mark("pin-1")
        if tip and "through" in extra:
            for hole in extra["at"]:
                at = board.spot(board.point(hole), extra["lift"])
                guide(f"{extra['part']}-{hole}-guide-top", (at[0] + tip[0], at[1] + tip[1]),
                      board.spot(board.point(hole), extra["through"]), added)
    for extra in step.get("extra", []):
        part = load(extra["part"])
        for hole in sorted(extra["at"], key=lambda h: board.depth(board.point(h))):
            at, name = board.spot(board.point(hole), extra["lift"]), f"{extra['part']}-{hole if isinstance(hole, str) else 'at-' + '-'.join(map(num, hole))}"
            part.draw(under if extra.get("under") else added, name, at, "seated" if finished else "new")
            tip = part.mark("pin-1")
            if tip and not extra.get("under") and not finished:
                start = board.spot(board.point(hole), extra["through"]) if "through" in extra else (at[0] + tip[0], at[1] + tip[1])
                guide(name + "-guide", start, board.spot(board.point(hole)))

    width = step.get("width", 50)
    height = step.get("height", width/1.5)
    if spots:
        middle = [sum(v)/len(spots) for v in zip(*(board.spot(board.center(r), lift/2) for r in new))]
    else:
        middle = board.spot(board.center(step["center"]))
    shift = step.get("shift", [0, 0])
    x, y = middle[0] + shift[0] - width/2, middle[1] + shift[1] - height/2
    if "inset" in step:
        name, (right, down) = step["inset"]["part"], step["inset"]["at"]
        load(name).draw(inset, name, (x + right, y + down))

    for layer in layers.values():
        ET.indent(layer, " ")
    if out.exists() and not fresh:         # keep manual work, replace the Auto layers
        root = ET.parse(out).getroot()
        for name, layer in layers.items():
            old = root.find(f"{tag('g')}[@id='auto-{name}']")
            if old is None:
                print(f"  the {label_of(layer)} layer was removed by hand, so it was left out")
                continue
            for child in list(old):
                old.remove(child)
            old.extend(list(layer))
        labels = root.find(f"{tag('g')}[@id='labels']")
        have = {e.get("id") for e in root.iter()}
        missing = [r for r, *_ in spots if f"label-{r}" not in have]
        gone = [i[6:] for i in have if i and re.fullmatch(r"label-[A-Z]+\d+", i) and i[6:] not in new]
        if missing:
            print("  no label for", ", ".join(missing), "(add it by hand, or use --fresh)")
        if gone:
            print("  label for a part that isn't new in this step:", ", ".join(sorted(gone)))
        verb = "updated"
    else:
        root = make("svg", width=num(width) + "mm", height=num(height) + "mm",
                    viewBox=" ".join(map(num, (x, y, width, height))))
        make("title", root).text = "PCB Piano, step " + step["name"]
        view = ET.SubElement(root, f"{{{SODI}}}namedview", {"id": "view", "pagecolor": "#ffffff", "bordercolor": "#999999"})
        view.set(f"{{{INK}}}document-units", "mm")
        root.extend(layers.values())
        labels = make("g", root, "Labels", layer=True, id="labels")
        moves, size = step.get("labels", {}), step.get("label_size", 2.6)
        for ref, at, mark in spots:
            dx, dy = moves.get(ref, moves.get("all", [0, 0]))
            draw_label(labels, ref, (at[0] + mark[0] + dx, at[1] + mark[1] + dy), size)
        make("g", root, "Notes", layer=True, id="notes")
        ET.indent(root, " ")
        verb = "made"
    ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)
    print(f"{out.name}: {verb}")


# ---- PDF export

def find_inkscape():
    places = [shutil.which("inkscape"), r"C:\Program Files\Inkscape\bin\inkscape.exe",
              "/Applications/Inkscape.app/Contents/MacOS/inkscape"]
    return next((p for p in places if p and Path(p).exists()), None)

def export_pdf(inkscape, source, folder):
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (source.stem + ".pdf")
    subprocess.run([inkscape, str(source), "--export-type=pdf", f"--export-filename={target}"],
                   check=True, capture_output=True)
    print(f"{target.name}: exported")


def main():
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")]
    if flags - {"--pdf", "--fresh"}:
        sys.exit(__doc__)
    config = tomllib.loads((HERE / "steps.toml").read_text(encoding="utf-8"))
    files = config["files"]
    board = Board(HERE / files["board"], config["style"])
    part_for = {ref: part for part, refs in config["components"].items() for ref in refs}
    parts = {}
    def load(name):
        if name not in parts:
            parts[name] = Part(HERE / files["parts"] / (name + ".svg"))
        return parts[name]
    folder = HERE / files["steps"]
    folder.mkdir(exist_ok=True)
    inkscape = find_inkscape() if "--pdf" in flags else None
    if "--pdf" in flags and not inkscape:
        sys.exit("Inkscape wasn't found, so PDFs can't be exported.")
    images = (HERE / files["images"]).resolve()
    if inkscape and not wanted:
        export_pdf(inkscape, HERE / files["layout"], images)
    before = {}
    for step in config["step"]:
        if not wanted or any(step["name"].startswith(w) for w in wanted):
            out = folder / (step["name"] + ".svg")
            draw_step(step, before, board, part_for, load, out, "--fresh" in flags)
            if inkscape:
                export_pdf(inkscape, out, images / "steps")
        before.update({ref: step.get("optional", False) for ref in step["new"]})


if __name__ == "__main__":
    main()
