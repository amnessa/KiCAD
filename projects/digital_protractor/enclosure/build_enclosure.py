"""Digital protractor box: body + lid for the hand-wired modules.

Run headless (writes FCStd / STL / STEP next to this file):
    freecadcmd build_enclosure.py
or open it in FreeCAD as a macro and execute it.

Change the numbers in PARAMETERS and run again. All sizes are in mm.

Frame used below: you look at the front of the box. x = right, y = up,
d = depth into the box (d=0 is the front face, the print bed).
Everything is mirrored once at the end, which turns that into a real right-handed part.

Reference faces: bottom (y=0) and left side (x=0). Both carry magnets.
"""
import os

import FreeCAD as App
import MeshPart
import Part
from FreeCAD import Vector as V

# ------------------------------------------------------------------ PARAMETERS
# box
W, H, D = 64.0, 48.0, 23.2
WALL_MAG = 5.0          # bottom and left wall (hold the magnets)
WALL = 2.4              # top and right wall
FRONT = 2.0
LID_T = 3.6             # thick enough to sink the M2 screw heads
LID_INSET = 0.3         # lid stays inside the reference faces, so it can never touch the workpiece

# magnets
MAGNET_D, MAGNET_T = 6.0, 3.0
MAGNET_POCKET_D = MAGNET_D + 0.2
MAGNET_POCKET_H = MAGNET_T + 0.2    # magnet ends up 0.2 below the face

# ESP32-C3 OLED board (HW675), USB-C pointing up. 24.8 x 20.45 is from the shop page,
# the rest is measured from photos: CHECK WITH CALIPERS
ESP_W, ESP_L = 20.45, 24.8
OLED_FROM_USB_EDGE = 14.8           # USB-side board edge to the middle of the lit area
WINDOW_W, WINDOW_H = 11.5, 8.0      # lit area is about 9.2 x 5.2

# TP4056 USB-C module. Length measured 2027-01-02, width is the usual size
TP_W, TP_L = 17.5, 26.8
TP_GAP = 0.95                       # lower end. The fit test pocket was drawn 28.45 long and measured 27.7,
                                    # so about 0.4 of play is left in the print. Don't reduce it further blindly

# both boards
FIT = 0.25                          # gap around each board
PCB_T = 1.6
USB_W, USB_H = 9.0, 3.2             # USB-C shell
USB_FIT = 0.3
PCB_D = FRONT + USB_H + 0.2         # depth of the board face that looks at the front wall
USB_POCKET = 1.0                    # boards sit this far inside the top wall

# LSM6DS3 module, 13 x 18, chip side towards the lid, VIN row up, VIN on the left
IMU_L, IMU_W = 18.0, 13.0
IMU_HOLES = ((2.0, 3.8), (16.1, 3.8))   # from the lower left corner. CHECK WITH CALIPERS
IMU_POST_H = 4.0

# 590 mAh LiPo, 5.2 x 30 x 40 (Direnc.net listing). Taped to the lid
BAT_L, BAT_W, BAT_T = 40.0, 30.0, 5.2

# 6x6 tact switch (total height 6 or 7), on the right wall, put in from inside
TACT = 6.0
TACT_BODY = 3.5
TACT_Y = 26.0
STEM_D = 3.5
SWITCH_D = 9.0                      # depth of both switches
SWITCH_RECESS = 1.2

# slide switch with ears, measured 2027-01-02. Pushed in from OUTSIDE, ears glued on the wall
SLIDE_L, SLIDE_W, SLIDE_BODY = 10.66, 5.90, 5.6     # body behind the ears
SLIDE_EARS = 19.7                   # total length over the ears
SLIDE_PINS = 4.5                    # room for the solder lugs, estimate
SLIDE_FIT = 0.2                     # gap per side
SLIDE_Y = 12.5

# screws: M2 socket head (ISO 4762), cutting their own thread in the plastic
LID_SCREW, IMU_SCREW = 8.0, 6.0     # lid also takes 6 to 10 long, IMU 5 or 6
PILOT_D = 1.7
PILOT_DEPTH = 10.0                  # lid holes, from the rim of the body
CLEAR_D = 2.4
HEAD_D, HEAD_H = 3.8, 2.0
SCREW_IN = 3.4                      # screw centre from the outer faces

LABELS = True
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LABEL_H, LABEL_DEPTH = 6.0, 1.0     # real height of the capitals

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()

# -------------------------------------------------------------------- DERIVED
BD = D - LID_T                      # body depth
XR, YT = W - WALL, H - WALL         # inner faces of right and top wall
SCREWS = [(x, y) for x in (SCREW_IN, W - SCREW_IN) for y in (SCREW_IN, H - SCREW_IN)]
PCB_TOP = YT + USB_POCKET - 0.2     # USB-side edge of both boards
RIB = 1.2
FENCE_D = PCB_D + PCB_T + 0.6

ESP_X = 2 * SCREW_IN + 0.3
TP_X = ESP_X + ESP_W + FIT + RIB + FIT
ESP_Y, TP_Y = PCB_TOP - ESP_L, PCB_TOP - TP_L
TP_END = TP_Y - TP_GAP              # inner face of the fence below the TP4056
IMU_X, IMU_Y = ESP_X + 0.1, WALL_MAG + 0.6
BAT_X, BAT_Y = 9.0, (H - BAT_W) / 2 + 1.5
OLED = (ESP_X + ESP_W / 2, PCB_TOP - OLED_FROM_USB_EDGE)
MAG_D = (5.0, BD - 5.0)
MAG_BOTTOM_X = (11.5, W - 11.5)
MAG_SIDE_Y = (11.5, H - 11.5)


# -------------------------------------------------------------------- HELPERS
def box(x0, x1, y0, y1, d0, d1):
    return Part.makeBox(x1 - x0, y1 - y0, d1 - d0, V(x0, y0, d0))


def cyl(r, h, x, y, d, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(x, y, d), axis)


def vertical_edges(s, x, y):
    return [e for e in s.Edges if e.BoundBox.ZLength > 1 and e.BoundBox.XLength < 1e-6 and e.BoundBox.YLength < 1e-6
            and abs(e.BoundBox.XMin - x) < 1e-6 and abs(e.BoundBox.YMin - y) < 1e-6]


def outer_block(x0, x1, y0, y1, d0, d1):
    """Small chamfer where the reference faces meet (clears weld beads and burrs), round elsewhere."""
    s = box(x0, x1, y0, y1, d0, d1)
    s = s.makeChamfer(0.8, vertical_edges(s, x0, y0))
    return s.makeFillet(1.5, sum((vertical_edges(s, *p) for p in ((x1, y0), (x0, y1), (x1, y1))), []))


def usb_hole(xc):
    w, h = USB_W + 2 * USB_FIT, USB_H + 2 * USB_FIT
    dc = PCB_D - USB_H / 2
    s = box(xc - w / 2, xc + w / 2, YT - 0.5, H + 1, dc - h / 2, dc + h / 2)
    return s.makeFillet(1.4, [e for e in s.Edges if e.BoundBox.YLength > 2])


def usb_pocket(x0, x1):
    """Relief in the top wall for the board edge, with a 45 deg roof so it prints clean."""
    y0, y1, top = YT - 0.5, YT + USB_POCKET, 10.0
    p = [V(x0, y0, FRONT), V(x0, y1, FRONT), V(x0, y1, top), V(x0, y0, top + (y1 - y0))]
    return Part.Face(Part.makePolygon(p + [p[0]])).extrude(V(x1 - x0, 0, 0))


def label(text, yc, xc=None, right=None):
    """Engraved text, centred on xc or ending at right."""
    cap = Part.makeCompound(Part.makeWireString("H", FONT, 10.0, 0)[0]).BoundBox.YLength
    wires = [w for ch in Part.makeWireString(text, FONT, LABEL_H * 10.0 / cap, 0) for w in ch]
    f = Part.makeFace(Part.makeCompound(wires), "Part::FaceMakerBullseye")
    b = f.BoundBox
    f.translate(V(right - b.XMax if xc is None else xc - b.Center.x, yc - b.Center.y, -1))
    return f.extrude(V(0, 0, 1 + LABEL_DEPTH))


# ----------------------------------------------------------------------- BODY
def build_body():
    s = outer_block(0, W, 0, H, 0, BD)
    s = s.makeChamfer(0.6, [e for e in s.Edges if e.BoundBox.ZMax < 1e-6])      # no elephant foot on the references
    s = s.cut(box(WALL_MAG, XR, WALL_MAG, YT, FRONT, BD + 1))

    # screw columns: hang in the corners above the boards, on a 45 deg cone
    cols = []
    for x, y in SCREWS:
        r = SCREW_IN
        cols.append(cyl(r, 9.0, x, y, BD - 9.0).fuse(Part.makeCone(0.01, r, r, V(x, y, BD - 9.0 - r))))
    keep = outer_block(0, W, 0, H, 0, BD)
    s = s.fuse([c.common(keep) for c in cols])

    adds = []
    # ESP32 board: fences and four corner ledges that stay clear of pads and buttons
    ex0, ex1 = ESP_X - FIT, ESP_X + ESP_W + FIT
    adds.append(box(WALL_MAG - 0.3, ex0, ESP_Y - FIT - RIB, YT + 0.3, FRONT - 0.3, FENCE_D))
    adds.append(box(ex1, ex1 + RIB, TP_END - RIB, YT + 0.3, FRONT - 0.3, FENCE_D))     # shared with the TP4056
    adds.append(box(ex0 - 0.3, ex1 + 0.3, ESP_Y - FIT - RIB, ESP_Y - FIT, FRONT - 0.3, FENCE_D))
    for a, b in ((ex0 - 0.3, ex0 + 4.75), (ex1 - 4.75, ex1 + 0.3)):
        adds.append(box(a, b, PCB_TOP - 1.3, YT + USB_POCKET + 0.2, FRONT - 0.3, PCB_D))
    for a, b in ((ex0 - 0.3, ex0 + FIT + 0.8), (ex1 - FIT - 0.8, ex1 + 0.3)):
        adds.append(box(a, b, ESP_Y - FIT - 0.3, ESP_Y + 3.0, FRONT - 0.3, PCB_D))
    # TP4056: fences and two side ledges, kept clear of the LEDs and the corner pads
    tx0, tx1 = TP_X - FIT, TP_X + TP_W + FIT
    adds.append(box(tx1, tx1 + RIB, TP_END - RIB, YT + 0.3, FRONT - 0.3, FENCE_D))
    adds.append(box(tx0 - 0.3, tx1 + 0.3, TP_END - RIB, TP_END, FRONT - 0.3, FENCE_D))
    ledge_y = (PCB_TOP - 23.0, PCB_TOP - 16.0)      # proven by the fit test
    for a, b in ((tx0 - 0.3, tx0 + FIT + 0.9), (tx1 - FIT - 0.9, tx1 + 0.3)):
        adds.append(box(a, b, ledge_y[0], ledge_y[1], 0.6, PCB_D))
    # IMU posts
    for hx, hy in IMU_HOLES:
        adds.append(cyl(2.5, IMU_POST_H + 0.3, IMU_X + hx, IMU_Y + hy, FRONT - 0.3))

    cuts = [usb_pocket(ex0, ex1), usb_pocket(tx0, tx1)]
    # thin skin in front of the two charger LEDs, between the CHARGE and ZERO labels
    glow = box(tx1 - 5.5, tx1 - 0.5, PCB_TOP - 16.4, PCB_TOP - 8.0, 0.8, FRONT + 0.01)
    s = s.cut(cuts + [glow]).multiFuse(adds)

    late = [usb_hole(ESP_X + ESP_W / 2), usb_hole(TP_X + TP_W / 2)]
    # display window, 45 deg bevel
    def rect(w, h, d):
        p = [V(OLED[0] + i * w / 2, OLED[1] + j * h / 2, d) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return Part.makePolygon(p + [p[0]])
    late.append(Part.makeLoft([rect(WINDOW_W + 2 * FRONT + 0.2, WINDOW_H + 2 * FRONT + 0.2, -0.1),
                               rect(WINDOW_W - 0.2, WINDOW_H - 0.2, FRONT + 0.1)], True))
    # magnets
    for d in MAG_D:
        for x in MAG_BOTTOM_X:
            late.append(cyl(MAGNET_POCKET_D / 2, MAGNET_POCKET_H + 1, x, -1, d, V(0, 1, 0)))
        for y in MAG_SIDE_Y:
            late.append(cyl(MAGNET_POCKET_D / 2, MAGNET_POCKET_H + 1, -1, y, d, V(1, 0, 0)))
    # switches
    t, xin = TACT / 2 + 0.15, XR + SWITCH_RECESS
    late.append(box(XR - 0.1, xin, TACT_Y - t, TACT_Y + t, SWITCH_D - t, SWITCH_D + t))
    late.append(cyl(STEM_D / 2 + 0.25, 5, xin - 0.1, TACT_Y, SWITCH_D, V(1, 0, 0)))
    a, b = SLIDE_L / 2 + SLIDE_FIT, SLIDE_W / 2 + SLIDE_FIT
    late.append(box(W - 8.5, W + 1, SLIDE_Y - a, SLIDE_Y + a, SWITCH_D - b, SWITCH_D + b))
    # screw holes
    for x, y in SCREWS:
        late.append(cyl(PILOT_D / 2, PILOT_DEPTH + 1, x, y, BD - PILOT_DEPTH))
    for hx, hy in IMU_HOLES:
        late.append(cyl(PILOT_D / 2, 6.0, IMU_X + hx, IMU_Y + hy, 1.0))
    if LABELS and os.path.exists(FONT):
        late += [label("ZERO", TACT_Y, right=W - 2.5), label("POWER", SLIDE_Y, right=W - 2.5),
                 label("CHARGE", 42.3, xc=TP_X + TP_W / 2)]
    return single(s.cut(late), "body")


# ------------------------------------------------------------------------ LID
def build_lid():
    i = LID_INSET
    s = outer_block(i, W - i, i, H - i, BD, D)
    s = s.makeChamfer(0.5, [e for e in s.Edges if e.BoundBox.ZMin > D - 1e-6])
    top = BD + 0.3
    adds = []
    # battery frame, open at two corners for the wires
    bx0, bx1, by0, by1 = BAT_X - 0.4, BAT_X + BAT_L + 0.4, BAT_Y - 0.4, BAT_Y + BAT_W + 0.4
    f0 = BD - 2.0
    adds += [box(bx0 - RIB, bx0, by0, by1, f0, top), box(bx1, bx1 + RIB, by0 + 6, by1 - 6, f0, top),
             box(bx0 - RIB, bx1 - 4, by0 - RIB, by0, f0, top), box(bx0 - RIB, bx1 - 4, by1, by1 + RIB, f0, top)]
    # rib that takes the push force of the button; its legs pass beside it
    x_back = XR + SWITCH_RECESS - 0.2
    rib_d = SWITCH_D - 2.5
    adds.append(box(x_back - TACT_BODY - 7, x_back - TACT_BODY, TACT_Y - 1.4, TACT_Y + 1.4, rib_d, top))
    s = s.multiFuse(adds)
    cuts = []
    for x, y in SCREWS:
        cuts.append(cyl(CLEAR_D / 2, LID_T + 2, x, y, BD - 1))
        cuts.append(cyl(HEAD_D / 2 + 0.25, HEAD_H + 1.2, x, y, D - HEAD_H - 0.2))
    return single(s.cut(cuts), "lid")


def single(s, name):
    s = s.removeSplitter()
    if len(s.Solids) != 1 or not s.isValid():
        raise RuntimeError("%s: expected one valid solid, got %d" % (name, len(s.Solids)))
    return s.Solids[0]


# ---------------------------------------------------------------- REFERENCES
def references():
    """Simple stand-ins for the bought parts, only for looking and for the collision check."""
    r = {}
    def board(x, y, w, l, back):
        xc = x + w / 2
        usb = box(xc - USB_W / 2, xc + USB_W / 2, y + l - 6.0, y + l + 1.4, PCB_D - USB_H, PCB_D)
        usb = usb.makeFillet(1.2, [e for e in usb.Edges if e.BoundBox.YLength > 2])
        return box(x, x + w, y, y + l, PCB_D, PCB_D + PCB_T).multiFuse([
            usb,
            box(x + 3, x + w - 3, y + 3, y + l - 5, PCB_D + PCB_T, PCB_D + PCB_T + back)])
    esp = board(ESP_X, ESP_Y, ESP_W, ESP_L, 2.2)
    r["esp32_oled"] = esp.fuse(box(OLED[0] - 6, OLED[0] + 6, OLED[1] - 5.5, OLED[1] + 4.5, PCB_D - 1.6, PCB_D))
    r["tp4056"] = board(TP_X, TP_Y, TP_W, TP_L, 0.5)
    d0 = FRONT + IMU_POST_H
    imu = box(IMU_X, IMU_X + IMU_L, IMU_Y, IMU_Y + IMU_W, d0, d0 + PCB_T)
    imu = imu.fuse(box(IMU_X + 4, IMU_X + 14, IMU_Y + 2.5, IMU_Y + 10, d0 + PCB_T, d0 + PCB_T + 1.2))
    r["lsm6ds3"] = imu.cut([cyl(1.55, 9, IMU_X + a, IMU_Y + b, d0 - 1) for a, b in IMU_HOLES])
    r["battery"] = box(BAT_X, BAT_X + BAT_L, BAT_Y, BAT_Y + BAT_W, BD - BAT_T - 0.3, BD - 0.3)
    x1 = XR + SWITCH_RECESS
    r["zero_button"] = box(x1 - TACT_BODY, x1, TACT_Y - 3, TACT_Y + 3, SWITCH_D - 3, SWITCH_D + 3).fuse(
        cyl(STEM_D / 2, 3.0, x1, TACT_Y, SWITCH_D, V(1, 0, 0)))
    sw = box(W - SLIDE_BODY, W, SLIDE_Y - SLIDE_L / 2, SLIDE_Y + SLIDE_L / 2,
             SWITCH_D - SLIDE_W / 2, SWITCH_D + SLIDE_W / 2)
    r["power_switch"] = sw.multiFuse([
        box(W, W + 0.5, SLIDE_Y - SLIDE_EARS / 2, SLIDE_Y + SLIDE_EARS / 2, SWITCH_D - SLIDE_W / 2, SWITCH_D + SLIDE_W / 2),
        box(W - SLIDE_BODY - SLIDE_PINS, W - SLIDE_BODY, SLIDE_Y - 4, SLIDE_Y + 4, SWITCH_D - 0.5, SWITCH_D + 0.5),
        box(W + 0.5, W + 5.5, SLIDE_Y - 4, SLIDE_Y, SWITCH_D - 1.5, SWITCH_D + 1.5)])
    mags = []
    for d in MAG_D:
        mags += [cyl(MAGNET_D / 2, MAGNET_T, x, 0.2, d, V(0, 1, 0)) for x in MAG_BOTTOM_X]
        mags += [cyl(MAGNET_D / 2, MAGNET_T, 0.2, y, d, V(1, 0, 0)) for y in MAG_SIDE_Y]
    r["magnets"] = Part.makeCompound(mags)
    # screws, shank drawn at the thread core so it doesn't count as a collision
    scr = []
    for x, y in SCREWS:
        z = D - HEAD_H - 0.2
        scr.append(cyl(HEAD_D / 2, HEAD_H, x, y, z).fuse(cyl(0.75, LID_SCREW, x, y, z - LID_SCREW)))
    for hx, hy in IMU_HOLES:
        x, y, z = IMU_X + hx, IMU_Y + hy, d0 + PCB_T
        scr.append(cyl(HEAD_D / 2, HEAD_H, x, y, z).fuse(cyl(0.75, IMU_SCREW, x, y, z - IMU_SCREW)))
    r["screws"] = Part.makeCompound(scr)
    return r


def check(body, lid, refs):
    parts = dict(refs, body=body, lid=lid)
    names, bad = sorted(parts), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = parts[a].common(parts[b]).Volume
            if v > 0.01:
                bad.append("%s / %s overlap %.2f mm3" % (a, b, v))
    return bad


# --------------------------------------------------------------------- BUILD
def real(s):
    """Front-view frame -> real part (see the note at the top)."""
    return s.mirror(V(W / 2, 0, 0), V(1, 0, 0))


def flat_lid(lid):
    """Lid turned over for printing, outside down."""
    s = lid.copy()
    s.rotate(V(W / 2, H / 2, 0), V(0, 1, 0), 180)
    s.translate(V(0, 0, -s.BoundBox.ZMin))
    return s


def export(shape, stem):
    MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.35).write(
        os.path.join(HERE, stem + ".stl"))
    shape.exportStep(os.path.join(HERE, stem + ".step"))


def main():
    body, lid, refs = build_body(), build_lid(), references()
    problems = check(body, lid, refs)
    for p in problems:
        print("COLLISION:", p)
    print("collision check:", "FAILED" if problems else "ok")

    body, lid = real(body), real(lid)
    refs = {k: real(v) for k, v in refs.items()}
    export(body, "protractor_body")
    export(flat_lid(lid), "protractor_lid")
    # front 8 mm only: quick print to try the boards, USB plugs, window and magnets
    export(body.common(Part.makeBox(W + 2, H + 2, 8.0, V(-1, -1, 0))), "fit_test")

    doc = App.newDocument("protractor_enclosure")
    for name, shape, color in ([("Body", body, (0.25, 0.45, 0.70)), ("Lid", lid, (0.80, 0.80, 0.82))] +
                               [(k, v, (0.85, 0.55, 0.20)) for k, v in sorted(refs.items())]):
        o = doc.addObject("Part::Feature", name)
        o.Shape = shape
        if o.ViewObject:
            o.ViewObject.ShapeColor = color
    doc.recompute()
    doc.saveAs(os.path.join(HERE, "protractor_enclosure.FCStd"))
    print("body %.1f x %.1f x %.1f mm, %.1f cm3 + lid %.1f cm3" % (
        W, H, D, body.Volume / 1000, lid.Volume / 1000))


main()
