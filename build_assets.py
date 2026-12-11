"""Prepare the wedding-invite assets from ~/Desktop/Asset into invite/assets.

Run with the project venv:  .venv/bin/python invite/build_assets.py
"""
import json, os
from collections import Counter
from PIL import Image, ImageDraw, ImageSequence

SRC = '/Users/macbookairm2/Desktop/Asset/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
os.makedirs(OUT, exist_ok=True)
report = {}


def save(im, name):
    im.save(os.path.join(OUT, name), optimize=True)


def flood_clear(im, match):
    """Make background pixels connected to the border transparent."""
    im = im.convert('RGBA')
    w, h = im.size
    px = im.load()
    seen = set()
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        seen.add((x, y))
        if not match(px[x, y]):
            continue
        px[x, y] = (0, 0, 0, 0)
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return im


# ---- straight copies (converted to RGBA PNG) ----
copies = {
    'Scene 2/House.png': 'house.png',
    'Scene 2/Fence.png': 'fence.png',
    'Scene 2/Tree 1.png': 'tree1.png',
    'Scene 2/Tree 2.png': 'tree2.png',
    'Scene 2/Palm tree.png': 'palm.png',
    'Scene 2/Well.png': 'well.png',
    'Scene 2/Beehive.png': 'beehive.png',
    'Scene 2/BUsh 1.png': 'bush1.png',
    'Scene 2/Bush2.png': 'bush2.png',
    'Scene 2/Bush 3.png': 'bush3.png',
    'Scene 2/Bush 4.png': 'bush4.png',
    'Scene 2/Large_Stump.png': 'stump.png',
    'Scene 2/Mayonnaise.png': 'mayo.png',
    'Scene 2/Chicken.png': 'chicken.png',
    'Scene 2/Sunflower.png': 'sunflower.png',
    'Scene 2/Tulip.png': 'tulip.png',
    'Scene 2/Blue_Jazz.png': 'bluejazz.png',
    'Scene 2/Poppy.png': 'poppy.png',
    'Scene 2/Fairy_Rose.png': 'fairyrose.png',
    'Scene 2/Cat.png': 'cat.png',
    'Scene 3/Heart.png': 'heart.png',
    'Scene 4/Wedding Arch.png': 'arch.png',
}
for src, dst in copies.items():
    save(Image.open(SRC + src).convert('RGBA'), dst)

# ---- grass: drop the dark/transparent border, then blend edges so it tiles seamlessly ----
def seamless(im, band):
    w, h = im.size
    out = im.crop((0, 0, w - band, h))
    for i in range(band):  # left edge fades in from what follows the right edge
        t = i / band
        for y in range(h):
            a, b = im.getpixel((w - band + i, y)), im.getpixel((i, y))
            out.putpixel((i, y), tuple(round(a[c] * (1 - t) + b[c] * t) for c in range(4)))
    return out
grass = Image.open(SRC + 'Scene 2/Grass.png').convert('RGBA').crop((2, 0, 446, 417))
grass = seamless(grass, 24)
grass = seamless(grass.transpose(Image.Transpose.TRANSPOSE), 24).transpose(Image.Transpose.TRANSPOSE)
grass = Image.alpha_composite(Image.new('RGBA', grass.size, (70, 150, 32, 255)), grass)
save(grass, 'grass.png')
report['grass_tile'] = grass.size

# ---- title: new high-res art on white -> cut out the white (also inside letter holes) ----
t = Image.open(SRC + 'Scene 1/Wedding Invite.png').convert('RGBA')
w, h = t.size
tp = t.load()
already_cut = t.getchannel('A').getextrema()[0] == 0
if already_cut:  # transparent art: just drop near-invisible specks
    for x in range(w):
        for y in range(h):
            if tp[x, y][3] < 12:
                tp[x, y] = (0, 0, 0, 0)
white = lambda p: min(p[:3]) >= 232 and max(p[:3]) - min(p[:3]) < 24
seen = [[False] * h for _ in range(w)]
for sx in range(w if not already_cut else 0):
    for sy in range(h):
        if seen[sx][sy] or not white(tp[sx, sy]):
            continue
        comp, stack = [], [(sx, sy)]
        seen[sx][sy] = True
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and not seen[nx][ny] and white(tp[nx, ny]):
                    seen[nx][ny] = True
                    stack.append((nx, ny))
        if len(comp) > 40 or any(x in (0, w - 1) or y in (0, h - 1) for x, y in comp):
            for x, y in comp:
                tp[x, y] = (0, 0, 0, 0)
# soften the fringe: un-mix white from pixels next to the cut-out
cleared = [[tp[x, y][3] == 0 for y in range(h)] for x in range(w)]
for x in range(w if not already_cut else 0):
    for y in range(h):
        if cleared[x][y]:
            continue
        near = any(cleared[nx][ny] for nx in range(max(0, x - 2), min(w, x + 3)) for ny in range(max(0, y - 2), min(h, y + 3)))
        if not near:
            continue
        r, g, b, _ = tp[x, y]
        a = min(1.0, (255 - min(r, g, b)) / 215)
        if a < 0.06:
            tp[x, y] = (0, 0, 0, 0)
        elif a < 1:
            tp[x, y] = tuple(max(0, min(255, round((c - 255 * (1 - a)) / a))) for c in (r, g, b)) + (round(a * 255),)
t = t.crop(t.getchannel('A').getbbox())
save(t, 'title.png')
report['title'] = t.size

# ---- quest banner: new high-res art, trimmed to what is visible ----
q = Image.open(SRC + 'Scene 5/QUest.png').convert('RGBA')
q = q.crop(q.getchannel('A').getbbox())
save(q, 'quest.png')
report['quest'] = q.size

# ---- clouds: split cloud.png into separate clouds so each can drift without overlapping ----
c = Image.open(SRC + 'Scene 1/Cloud.png').convert('RGBA')
cw, ch = c.size
ca = c.getchannel('A').load()
lab = {}
clouds = []
for sx in range(cw):
    for sy in range(ch):
        if ca[sx, sy] == 0 or (sx, sy) in lab:
            continue
        stack, pts = [(sx, sy)], []
        lab[(sx, sy)] = len(clouds)
        while stack:
            x, y = stack.pop()
            pts.append((x, y))
            for nx in range(x - 2, x + 3):
                for ny in range(y - 2, y + 3):
                    if 0 <= nx < cw and 0 <= ny < ch and ca[nx, ny] and (nx, ny) not in lab:
                        lab[(nx, ny)] = len(clouds)
                        stack.append((nx, ny))
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        clouds.append((min(xs), min(ys), max(xs) + 1, max(ys) + 1, pts))
meta = []
for i, (x0, y0, x1, y1, pts) in enumerate(c for c in clouds if len(c[4]) > 60):
    piece = Image.new('RGBA', (x1 - x0, y1 - y0))
    for x, y in pts:
        piece.putpixel((x - x0, y - y0), c.getpixel((x, y)))
    save(piece, f'cloud{i}.png')
    meta.append([x0, y0, x1 - x0, y1 - y0])
with open(os.path.join(OUT, 'clouds.json'), 'w') as f:
    json.dump(meta, f)
report['clouds'] = meta

# ---- music ----
import shutil
shutil.copy(SRC + 'Music/Stardew Valley OST Wedding Celebration.mp3', os.path.join(OUT, 'music.mp3'))

bg = Image.open(SRC + 'Scene 1/Background.jpg').convert('RGB')
bg.save(os.path.join(OUT, 'bg.jpg'), quality=90, optimize=True)

# ---- loading-bar hearts: 10 hearts, 21px wide, 3px gaps ----
bar = Image.open(SRC + 'Scene 1/Heart Bar Loading.png').convert('RGBA')
save(bar.crop((0, 0, 21, 18)), 'heart_full.png')
save(bar.crop((216, 0, 237, 18)), 'heart_empty.png')

# ---- couple: drop the white box behind them ----
for n in ('Fardin', 'Naseeha'):
    im = flood_clear(Image.open(SRC + f'Scene 2/{n}.png'), lambda p: p[0] > 245 and p[1] > 245 and p[2] > 245)
    report[n] = im.getbbox()
    save(im, n.lower() + '.png')

# ---- butterfly: 7-frame GIF -> horizontal sprite sheet ----
bf = Image.open(SRC + 'Scene 2/Butterfly.png')
frames = [f.convert('RGBA') for f in ImageSequence.Iterator(bf)]
sheet = Image.new('RGBA', (bf.width * len(frames), bf.height))
for i, f in enumerate(frames):
    sheet.alpha_composite(f, (i * bf.width, 0))
save(sheet, 'butterfly_sheet.png')
report['butterfly_frames'] = len(frames)

# ---- cat: 38-frame GIF with white bg -> transparent sheet, grey shadow -> soft shadow ----
cg = Image.open(SRC + 'Scene 2/Cat.gif')
cframes = [f.convert('RGBA') for f in ImageSequence.Iterator(cg)]
greys = Counter()
for f in cframes:
    for p in f.getdata():
        if p[0] == p[1] == p[2] and 100 < p[0] < 245:
            greys[p[:3]] += 1
report['cat_greys'] = greys.most_common(4)
shadow_cols = {c for c, _ in greys.most_common(2)}
cat_png = Image.open(SRC + 'Scene 2/Cat.png').convert('RGBA')
semi = [p for p in cat_png.getdata() if 0 < p[3] < 255]
shadow_rgba = Counter(semi).most_common(1)[0][0] if semi else (60, 20, 80, 90)
report['cat_png_shadow'] = shadow_rgba
csheet = Image.new('RGBA', (cg.width * len(cframes), cg.height))
for i, f in enumerate(cframes):
    f = flood_clear(f, lambda p: p[:3] == (255, 255, 255))
    px = f.load()
    for y in range(f.height):
        for x in range(f.width):
            if px[x, y][:3] in shadow_cols and px[x, y][3]:
                px[x, y] = shadow_rgba
    csheet.alpha_composite(f, (i * cg.width, 0))
save(csheet, 'cat_sheet.png')
solid0 = csheet.crop((0, 0, cg.width, cg.height))
report['cat_gif_frame0_solid_bbox'] = Image.eval(solid0.getchannel('A'), lambda a: 255 if a == 255 else 0).getbbox()
report['cat_png_solid_bbox'] = Image.eval(cat_png.getchannel('A'), lambda a: 255 if a == 255 else 0).getbbox()
report['cat_frames'] = len(cframes)
report['cat_durations'] = sorted(set(f.info.get('duration') for f in ImageSequence.Iterator(cg)))

# ---- date panel ('Date:clock.png' is a 16x upscale of 71x56; the ring icon has half pixels) ----
# date_blank.png is drawn at 8x (568x448) so the ring keeps its detail; text and the clock hand
# are cleared from it and drawn live in the page (rolling reels, turning hand)
big = Image.open(SRC + 'Scene 3/Date:clock.png').convert('RGBA')
date = big.resize((71, 56), Image.NEAREST)
R = 8
blank = big.resize((71 * R, 56 * R), Image.NEAREST)
bd = ImageDraw.Draw(blank)
def setpx(x, y, c):
    bd.rectangle([x * R, y * R, x * R + R - 1, y * R + R - 1], fill=c)
INK, SH = (34, 17, 34), (221, 148, 84)
px = date.load()
for (y0, y1, x0, x1) in [(5, 13, 22, 67), (28, 35, 22, 67), (46, 51, 21, 68)]:
    for y in range(y0, y1 + 1):
        row = Counter(px[x, y] for x in range(x0, x1) if px[x, y][:3] not in (INK, SH))
        fill = row.most_common(1)[0][0]
        for x in range(x0, x1):
            if px[x, y][:3] in (INK, SH):
                setpx(x, y, fill)
# clock hand: the arrow pixels (rows 14-19), cut out into hand.png
HAND = {(34, 17, 34)}
hand_cols = {(0xf2, 0xaf, 0x01), (0xb1, 0x4e, 0x05), (0xfd, 0xe7, 0x56), (0xf7, 0xba, 0x00), (0x5b, 0x2b, 0x2a), (0xff, 0xfe, 0x80), (0xdd, 0xa2, 0x07)}
hand = Image.new('RGBA', (71, 56), (0, 0, 0, 0))
for y in range(14, 20):
    for x in range(5, 19):
        if px[x, y][:3] in hand_cols:
            hand.putpixel((x, y), px[x, y])
hb = hand.getbbox()
save(hand.crop(hb), 'hand.png')
report['hand_bbox'] = hb
# sky behind the hand, continued from the rows around it (the moon's bottom edge mirrors its top)
B, P, O, C = (0x84, 0xc1, 0xff), (0x9b, 0xb6, 0xef), (0xb1, 0xaf, 0xa9), (0x96, 0xd5, 0xff)
under = {14: [B] * 4 + [P] * 2 + [O] * 2,          # x5..12
         15: [B] * 8,                               # x5..12
         16: [B] * 8 + [P],                         # x7..15
         17: [B] * 9 + [P],                         # x8..17
         18: [B] * 9 + [P],                         # x9..18
         19: [C] * 8 + [B]}                         # x10..18
starts = {14: 5, 15: 5, 16: 7, 17: 8, 18: 9, 19: 10}
for y, cols in under.items():
    for i, c in enumerate(cols):
        x = starts[y] + i
        if hand.getpixel((x, y))[3]:
            setpx(x, y, c + (255,))
leftover = [(x, y) for (x, y) in [(x, y) for y in range(14, 20) for x in range(5, 19)] if hand.getpixel((x, y))[3] and blank.getpixel((x * R + 1, y * R + 1))[:3] in hand_cols]
assert not leftover, leftover
save(blank, 'date_blank.png')
# hub the hand turns around (drawn over the hand) and the dial window (the hand is clipped to it)
save(date.crop((19, 18, 23, 22)), 'hub.png')
win = Image.new('L', (71, 56), 0)
frame_cols = {(0x5b, 0x2b, 0x2a), (0xb1, 0x4e, 0x05), (0xdc, 0x7b, 0x05)}
stack, seen = [(10, 25)], set()
while stack:
    x, y = stack.pop()
    if (x, y) in seen or not (0 <= x < 23 and 0 <= y < 56):
        continue
    seen.add((x, y))
    c = date.getpixel((x, y))[:3]
    if c in frame_cols and hand.getpixel((x, y))[3] == 0:
        continue
    win.putpixel((x, y), 255)
    stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
win_rgba = Image.new('RGBA', (71, 56), (255, 255, 255, 0)); win_rgba.putalpha(win)
save(win_rgba, 'dial_mask.png')
report['dial_window_px'] = len(seen)
sun = [(x, y) for y in range(22, 36) for x in range(3, 20) if date.getpixel((x, y))[:3] in {(0xff, 0xfe, 0x80), (0xf7, 0xd5, 0x8a), (0xfa, 0xe5, 0x8c)}]
report['sun_px'] = len(sun)


def glyph(x0, x1, top, h):
    return [''.join('#' if date.getpixel((x, y))[:3] == INK else '.' for x in range(x0, x1 + 1)) for y in range(top, top + h)]


g7 = {  # 7-row style (+1 descender row), cell top = text top row
    'J': glyph(34, 37, 5, 8), 'a': glyph(39, 42, 5, 8), 'n': glyph(44, 47, 5, 8), '.': glyph(49, 49, 5, 8),
    '2': glyph(54, 57, 5, 8), '6': glyph(32, 35, 28, 8), ':': glyph(37, 37, 28, 8), '0': glyph(39, 42, 28, 8),
    'p': glyph(52, 55, 28, 8), 'm': glyph(57, 61, 28, 8),
}
# digits that are not on the card, drawn in the same 4x7 style
extra = {
    '1': ['.#..', '##..', '.#..', '.#..', '.#..', '.#..', '###.'],
    '3': ['.##.', '#..#', '...#', '..#.', '...#', '#..#', '.##.'],
    '4': ['..#.', '.##.', '#.#.', '#.#.', '####', '..#.', '..#.'],
    '5': ['####', '#...', '###.', '...#', '...#', '#..#', '.##.'],
    '7': ['####', '...#', '...#', '..#.', '.#..', '.#..', '.#..'],
    '8': ['.##.', '#..#', '#..#', '.##.', '#..#', '#..#', '.##.'],
    '9': ['.##.', '#..#', '#..#', '.###', '...#', '...#', '.##.'],
}
for k, v in extra.items():
    g7[k] = v + ['....']
g5 = {
    'B': glyph(23, 25, 46, 5), 'A': glyph(27, 29, 46, 5), 'N': glyph(31, 34, 46, 5), 'I': glyph(45, 45, 46, 5),
    'D': glyph(49, 51, 46, 5), 'O': glyph(53, 55, 46, 5), 'H': glyph(57, 59, 46, 5), 'S': glyph(61, 63, 46, 5),
}
# text layout on the native grid: (char, x, glyph-set)
layout = {
    'date': {'top': 5, 'clip': [27, 5, 66, 14], 'lh': 10, 'chars': [['J', 34], ['a', 39], ['n', 44], ['.', 49], ['2', 54]]},
    'time': {'top': 28, 'clip': [27, 28, 66, 36], 'lh': 10, 'chars': [['6', 32], [':', 37], ['0', 39], ['0', 44], ['p', 52], ['m', 57]]},
    'loc': {'top': 46, 'clip': [22, 46, 67, 52], 'lh': 7, 'chars': [['B', 23], ['A', 27], ['N', 31], ['A', 36], ['N', 40], ['I', 45], ['D', 49], ['O', 53], ['H', 57], ['S', 61]]},
}
with open(os.path.join(OUT, 'glyphs.json'), 'w') as f:
    json.dump({'g7': g7, 'g5': g5, 'layout': layout, 'ink': '#221122', 'shadow': '#dd9454'}, f)

for k, v in g7.items():
    print(k, v)
print(json.dumps(report, indent=1, default=str))
