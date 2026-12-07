from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, sys

S = '/tmp/claude-0/s/621660594336/scratchpad'
SRC, OUT, F = f'{S}/src', '/home/user/dsbrand2013/ads', f'{S}/fonts'
os.makedirs(OUT, exist_ok=True)
BLACK, WHITE, PINK = (8, 7, 9), (242, 239, 234), (255, 51, 133)
GREY = (150, 146, 140)

def anton(sz): return ImageFont.truetype(f'{F}/Anton.ttf', sz)
def cinzel(sz): return ImageFont.truetype(f'{F}/Cinzel-Bold.ttf', sz)
def inter(sz): return ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', sz)

def cover(im, w, h, fy=0.5):
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))

def spaced(d, xy, text, font, fill, track, anchor_center=True, W=1080):
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + track * (len(text) - 1)
    x = (W - total) / 2 if anchor_center else xy[0]
    for c, w in zip(text, widths):
        d.text((x, xy[1]), c, font=font, fill=fill)
        x += w + track

def fit_lines(d, lines, maxw, start):
    sz = start
    while sz > 40:
        f = anton(sz)
        if all(d.textlength(l.replace('*', ''), font=f) <= maxw for l in lines):
            return f, sz
        sz -= 4
    return anton(40), 40

def draw_line(d, y, line, font, W=1080):
    # words wrapped in ~ ~ are pink
    parts = line.split('~')
    plain = ''.join(parts)
    x = (W - d.textlength(plain, font=font)) / 2
    for i, p in enumerate(parts):
        d.text((x, y), p, font=font, fill=PINK if i % 2 else WHITE)
        x += d.textlength(p, font=font)

def crown_cross(d, cx, y, s, col):
    # small crown over a cross: the DS Gym mark, simplified
    w = s
    pts = [(cx - w, y + s * .9), (cx - w, y + s * .3), (cx - w * .5, y + s * .6), (cx, y),
           (cx + w * .5, y + s * .6), (cx + w, y + s * .3), (cx + w, y + s * .9)]
    d.polygon(pts, fill=col)
    d.rectangle((cx - 2, y + s * 1.1, cx + 2, y + s * 2.4), fill=col)
    d.rectangle((cx - s * .45, y + s * 1.45, cx + s * .45, y + s * 1.45 + 4), fill=col)

def gradient(h, top_alpha, bottom_alpha, W=1080):
    g = Image.new('L', (1, h))
    for i in range(h):
        g.putpixel((0, i), int(top_alpha + (bottom_alpha - top_alpha) * i / max(1, h - 1)))
    return g.resize((W, h))

def photo_for(ad, w, h):
    if ad.get('grid'):
        n = len(ad['grid'])
        cw = w // n
        canvas = Image.new('RGB', (w, h), BLACK)
        side = min(int(cw * 1.75), h)
        for i, f in enumerate(ad['grid']):
            sq = Image.open(f'{SRC}/{f}').convert('RGB').resize((side, side), Image.LANCZOS)
            tw = cw - (6 if i < n - 1 else 0)
            x0 = (side - tw) // 2
            canvas.paste(sq.crop((x0, 0, x0 + tw, side)), (i * cw, (h - side) // 2))
        return canvas
    return cover(Image.open(f'{SRC}/{ad["img"]}').convert('RGB'), w, h, ad.get('fy', 0.5))

def build(ad, fmt):
    W = 1080
    H = 1350 if fmt == 'feed' else 1920
    im = Image.new('RGB', (W, H), BLACK)
    d = ImageDraw.Draw(im)
    hy = 48 if fmt == 'feed' else 210
    lines = ad['line']
    f, sz = fit_lines(d, lines, 960, 150 if fmt == 'feed' else 170)
    lh = int(sz * 1.08)
    top = hy + 52 + lh * len(lines) + 20
    bottom = 1150 if fmt == 'feed' else 1360
    ph = bottom - top
    im.paste(photo_for(ad, W, ph), (0, top))
    im.paste(Image.new('RGB', (W, 120), BLACK), (0, top), gradient(120, 255, 0))
    im.paste(Image.new('RGB', (W, 160), BLACK), (0, bottom - 160), gradient(160, 0, 255))
    d = ImageDraw.Draw(im)
    spaced(d, (0, hy), ad['kicker'], cinzel(26), PINK, 9)
    y = hy + 52
    for l in lines:
        draw_line(d, y, l, f)
        y += lh
    by = bottom + 18
    spaced(d, (0, by), ad['product'], cinzel(30), WHITE, 7)
    spaced(d, (0, by + 52), ad.get('price', 'TEE $50  ·  HEAVY $60  ·  SINGLET $50'), inter(26), WHITE, 2)
    spaced(d, (0, by + 96), 'FREE POSTAGE ON 2 OR MORE  ·  DS-GYM.SQUARE.SITE', inter(22), PINK, 2)
    if fmt == 'story':
        d.rectangle((490, 1556, 590, 1560), fill=PINK)
        spaced(d, (0, 1590), 'DM ME. JOIN THE CREW.', cinzel(28), WHITE, 8)
    return im

ADS = [
    dict(id='01_crew', img='crew.jpg', fy=0.6, kicker='THE DS GYM CREW  ·  DROP 01',
         line=['YOU AGAINST YOU.', 'RIP IT, ~BIG DOG.~'], product='DROP 01 + THE STAPLES'),
    dict(id='02_reaper', img='reaper_life.jpg', fy=0.75, kicker='DS GYM  ·  DROP 01',
         line=['YOU NEED TO', '~SUFFER~ TO GROW.'], product='REAPER TEE  ·  DEATH HAS NO STING'),
    dict(id='03_spartan', img='spartan_life.jpg', fy=0.42, kicker='DS GYM  ·  DROP 01',
         line=['GET IT, ~BIG DOG.~'], product='SPARTAN CROSS TEE  ·  NO MERCY. JUST LIFT.'),
    dict(id='04_couple', img='couple.jpg', fy=0.3, kicker='DS GYM  ·  THE STAPLES',
         line=['MY GIRLFRIEND', 'LIFTS ~HARDER.~'], product='CLASSIC CROWN TEE'),
    dict(id='05_lift_more', img='violet_pair.jpg', fy=0.5, kicker='DS GYM  ·  EST. 2013  ·  MELBOURNE',
         line=['F**KN ~LIFT MORE.~'], product='DROP 01 + THE STAPLES'),
    dict(id='06_slow_it_down', img='pink_life.jpg', fy=0.25, kicker='DS GYM  ·  THE STAPLES',
         line=['SLOW IT DOWN.', '~RIP IT.~'], product='CLASSIC CROWN  ·  PASTEL PINK'),
    dict(id='07_singlets', grid=['king_singlet.jpg', 'reaper_singlet.jpg', 'neon_singlet.jpg'],
         kicker='SINGLETS ARE IN', line=['SQUEEZE. SQUEEZE.', 'F**KN ~HARDER.~'],
         product='KING  ·  REAPER  ·  CLASSIC CROWN NEON', price='SINGLETS $50  ·  EVERY DROP 01 PRINT'),
    dict(id='08_heart', img='heart_tee.jpg', fy=0.5, kicker='DS GYM  ·  DROP 01',
         line=['LOVE THAT ~PAIN,~ LAD.'], product='HEART IN HANDS TEE  ·  LOVE THAT PAIN'),
    dict(id='09_thorn', img='thorn_tee.jpg', fy=0.5, kicker='DS GYM  ·  DROP 01',
         line=['FEEL THE ~PAIN.~'], product='THORN & LILY TEE  ·  PAIN IS THE PRICE'),
    dict(id='10_angels', grid=['fallen_tee.jpg', 'risen_tee.jpg'], kicker='DS GYM  ·  DROP 01',
         line=['AGAIN. AGAIN.', '~AGAIN.~'], product='FALLEN ANGEL  ·  RISEN ANGEL'),
    dict(id='11_new_in', grid=['laurel_tee.jpg', 'silk_tee.jpg', 'veil_tee.jpg'], kicker='NEW IN  ·  DROP 01',
         line=["LET'S F**KN ~GO.~"], product='LAUREL  ·  SILK CROSS  ·  VEIL'),
    dict(id='12_calvary', img='calvary_tee.jpg', fy=0.5, kicker='DS GYM  ·  DROP 01',
         line=['YOU WANT TO BE', 'F**KN FRAIL? ~LIFT.~'], product='CALVARY TEE  ·  GOD CONQUERS FEAR'),
    dict(id='13_king', img='king_tee.jpg', fy=0.5, kicker='DS GYM  ·  DROP 01',
         line=['YOU LIFTING IT, OR IS', '~IT LIFTING YOU?~'], product='KING TEE  ·  RULE YOURSELF FIRST'),
    dict(id='14_wing', img='wing_tee.jpg', fy=0.5, kicker='DS GYM  ·  DROP 01',
         line=['PAY ~ATTENTION.~'], product='WING & SERPENT TEE  ·  LIFT HEAVIER'),
    dict(id='15_divine', img='divine_tee.jpg', fy=0.5, kicker='DS GYM  ·  DROP 01',
         line=['DID I SAY ONE MORE?', '~ANOTHER REP.~'], product='DIVINE STRENGTH TEE  ·  FIND YOURS'),
]

only = sys.argv[1:]
for ad in ADS:
    if only and ad['id'] not in only:
        continue
    for fmt in ('feed', 'story'):
        p = f'{OUT}/DSGym_{ad["id"]}_{fmt}.jpg'
        build(ad, fmt).save(p, quality=92)
        print(p)
