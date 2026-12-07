"""DS Gym Instagram feed mock-up: new meme posts plus a profile preview.
Run: python3 make_insta.py  (needs the src photos and fonts in the scratchpad)."""
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter
import os

S = '/tmp/claude-0/s/621660594336/scratchpad'
SRC, F = f'{S}/src', f'{S}/fonts'
HERE = os.path.dirname(os.path.abspath(__file__))
ADS = os.path.join(HERE, '..', 'ads')
OUT = HERE
BLACK, WHITE, PINK = (8, 7, 9), (242, 239, 234), (255, 51, 133)
GREY, BUB = (150, 146, 140), (52, 50, 55)
IN = '/usr/share/fonts/opentype/inter'
W, H = 1080, 1350


def anton(s): return ImageFont.truetype(f'{F}/Anton.ttf', s)
def cinzel(s): return ImageFont.truetype(f'{F}/Cinzel-Bold.ttf', s)
def inter(s, w='Bold'): return ImageFont.truetype(f'{IN}/Inter-{w}.otf', s)


def spaced(d, y, text, font, fill, track, cx=W / 2, x=None):
    ws = [d.textlength(c, font=font) for c in text]
    total = sum(ws) + track * (len(text) - 1)
    x = cx - total / 2 if x is None else x
    for c, w in zip(text, ws):
        d.text((x, y), c, font=font, fill=fill)
        x += w + track
    return total


def center(d, y, text, font, fill, cx=W / 2, **kw):
    d.text((cx - d.textlength(text, font=font) / 2, y), text, font=font, fill=fill, **kw)


def two_tone(d, y, line, font, cx=W / 2, base=WHITE, **kw):
    parts = line.split('~')
    x = cx - d.textlength(''.join(parts), font=font) / 2
    for i, p in enumerate(parts):
        d.text((x, y), p, font=font, fill=PINK if i % 2 else base, **kw)
        x += d.textlength(p, font=font)


def crown_cross(d, cx, y, s, col):
    w = s
    pts = [(cx - w, y + s * .9), (cx - w, y + s * .3), (cx - w * .5, y + s * .6), (cx, y),
           (cx + w * .5, y + s * .6), (cx + w, y + s * .3), (cx + w, y + s * .9)]
    d.polygon(pts, fill=col)
    t = max(2, s // 12)
    d.rectangle((cx - t, y + s * 1.1, cx + t, y + s * 2.4), fill=col)
    d.rectangle((cx - s * .45, y + s * 1.45, cx + s * .45, y + s * 1.45 + t * 2), fill=col)


def cover(im, w, h, fy=0.5):
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - w) // 2, int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def bw(im, c=1.35):
    g = ImageOps.grayscale(im).convert('RGB')
    return ImageEnhance.Contrast(g).enhance(c)


def footer(d, y=1270):
    spaced(d, y, 'DS GYM  ·  EST. 2013  ·  MELBOURNE', cinzel(22), GREY, 7)


def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


# ---------- post types ----------

def text_fight(title, msgs, final, final_sub=None):
    im = Image.new('RGB', (W, H), BLACK)
    d = ImageDraw.Draw(im)
    spaced(d, 70, 'POV', cinzel(26), PINK, 10)
    for i, l in enumerate(title):
        center(d, 112 + i * 66, l, anton(58), WHITE)
    # chat header
    hy = 112 + len(title) * 66 + 30
    d.line((80, hy, W - 80, hy), fill=(40, 38, 42), width=2)
    d.ellipse((90, hy + 22, 150, hy + 82), fill=PINK)
    crown_cross(d, 120, hy + 30, 14, BLACK)
    d.text((166, hy + 24), 'Garage Coach', font=inter(30), fill=WHITE)
    d.text((166, hy + 60), 'online', font=inter(22, 'Regular'), fill=PINK)
    y = hy + 120
    f = inter(46, 'SemiBold')
    for who, text in msgs:
        lines = wrap(d, text, f, 640)
        tw = max(d.textlength(l, font=f) for l in lines)
        bh = 56 * len(lines) + 48
        if who == 'me':
            x1 = W - 90; x0 = x1 - tw - 64
            d.rounded_rectangle((x0, y, x1, y + bh), 30, fill=BUB)
            col = WHITE
        else:
            x0 = 90; x1 = x0 + tw + 64
            d.rounded_rectangle((x0, y, x1, y + bh), 30, fill=PINK)
            col = BLACK
        for i, l in enumerate(lines):
            d.text((x0 + 32, y + 20 + i * 56), l, font=f, fill=col)
        y += bh + 30
    # typing dots then the big final line
    for i in range(3):
        d.ellipse((100 + i * 30, y + 6, 118 + i * 30, y + 24), fill=PINK)
    y += 44
    for l in final:
        fs = 112
        while d.textlength(l.replace('~', ''), font=anton(fs)) > 940:
            fs -= 4
        two_tone(d, y, l, anton(fs))
        y += int(fs * 1.08)
    if final_sub:
        spaced(d, y + 10, final_sub, cinzel(24), GREY, 6)
    footer(d)
    return im


def photo_meme(img, top, bottom, fy=0.4, sub=None, colour=False):
    ph = Image.open(f'{SRC}/{img}').convert('RGB')
    ph = cover(ph, W, H, fy)
    if not colour:
        ph = bw(ph)
    im = ph
    shade = Image.new('RGB', (W, H), BLACK)
    g = Image.new('L', (1, H))
    for i in range(H):
        t = i / H
        a = 210 * max(0, 1 - t / 0.33) + 230 * max(0, (t - 0.62) / 0.38)
        g.putpixel((0, i), int(min(235, a)))
    im.paste(shade, (0, 0), g.resize((W, H)))
    d = ImageDraw.Draw(im)
    y = 70
    for l in top:
        fs = 92
        while d.textlength(l.replace('~', ''), font=anton(fs)) > 960:
            fs -= 4
        two_tone(d, y, l, anton(fs))
        y += int(fs * 1.1)
    y = 1250 - len(bottom) * 112
    if sub:
        spaced(d, y - 50, sub, cinzel(26), PINK, 9)
    for l in bottom:
        fs = 104
        while d.textlength(l.replace('~', ''), font=anton(fs)) > 960:
            fs -= 4
        two_tone(d, y, l, anton(fs))
        y += 112
    footer(d, 1285)
    return im


def quote_card(lines, kicker, pink_bar=True):
    im = Image.new('RGB', (W, H), BLACK)
    d = ImageDraw.Draw(im)
    crown_cross(d, W // 2, 180, 40, PINK)
    spaced(d, 320, kicker, cinzel(28), GREY, 10)
    fs = 190
    while any(d.textlength(l.replace('~', ''), font=anton(fs)) > 950 for l in lines):
        fs -= 6
    lh = int(fs * 1.05)
    y = (H - lh * len(lines)) // 2 + 60
    for l in lines:
        two_tone(d, y, l, anton(fs))
        y += lh
    d.rectangle((490, y + int(fs * 0.25) + 30, 590, y + int(fs * 0.25) + 36), fill=PINK)
    footer(d)
    return im


def alarm():
    ph = bw(cover(Image.open(f'{SRC}/classic_gym.jpg').convert('RGB'), W, H, 0.5), 1.1)
    ph = ph.filter(ImageFilter.GaussianBlur(14))
    ph = ImageEnhance.Brightness(ph).enhance(0.35)
    d = ImageDraw.Draw(ph)
    center(d, 150, 'Monday 7 December', inter(34, 'Medium'), WHITE)
    center(d, 190, '4:59', inter(230, 'SemiBold'), WHITE)
    y = 520
    cards = [('GARAGE COACH', 'now', "Let's f**kn go."),
             ('GARAGE COACH', 'now', 'You want to be f**kn frail?'),
             ('GARAGE COACH', 'now', 'Lift.')]
    for i, (a, t, m) in enumerate(cards):
        x0, x1 = 70, W - 70
        d.rounded_rectangle((x0, y, x1, y + 150), 36, fill=(34, 32, 36))
        d.rounded_rectangle((x0 + 28, y + 30, x0 + 108, y + 110), 20, fill=PINK)
        crown_cross(d, x0 + 68, y + 42, 18, BLACK)
        d.text((x0 + 132, y + 30), a, font=inter(28, 'SemiBold'), fill=WHITE)
        d.text((x1 - 28 - d.textlength(t, font=inter(26, 'Regular')), y + 32), t, font=inter(26, 'Regular'), fill=GREY)
        d.text((x0 + 132, y + 72), m, font=inter(38, 'SemiBold' if i == 2 else 'Regular'),
               fill=PINK if i == 2 else WHITE)
        y += 172
    two_tone(d, y + 70, 'YOUR ~5AM~ ALARM.', anton(120))
    spaced(d, y + 230, 'SNOOZE IS NOT AN OPTION', cinzel(26), GREY, 8)
    return ph


def two_row(rows, title):
    """Two-row 'no / yes' meme in brand colours."""
    im = Image.new('RGB', (W, H), BLACK)
    d = ImageDraw.Draw(im)
    spaced(d, 60, title, cinzel(26), PINK, 9)
    rh = 560
    for i, (img, fy, label, tick) in enumerate(rows):
        y0 = 120 + i * (rh + 20)
        ph = cover(Image.open(f'{SRC}/{img}').convert('RGB'), 520, rh, fy)
        ph = bw(ph) if not tick else ph
        im.paste(ph, (40, y0))
        d.rectangle((580, y0, W - 40, y0 + rh), fill=(20, 19, 22) if not tick else (28, 10, 18))
        d.text((620, y0 + 40), 'NO.' if not tick else 'YES.', font=anton(70), fill=GREY if not tick else PINK)
        f = anton(76)
        lines = wrap(d, label, f, 400)
        for j, l in enumerate(lines):
            d.text((620, y0 + 150 + j * 86), l, font=f, fill=WHITE if tick else (120, 117, 112))
    footer(d)
    return im


def carousel_cover():
    im = Image.new('RGB', (W, H), BLACK)
    ph = bw(cover(Image.open(f'{SRC}/crew.jpg').convert('RGB'), W, 760, 0.35))
    im.paste(ph, (0, 0))
    g = Image.new('L', (1, 300))
    for i in range(300):
        g.putpixel((0, i), int(255 * i / 299))
    im.paste(Image.new('RGB', (W, 300), BLACK), (0, 460), g.resize((W, 300)))
    d = ImageDraw.Draw(im)
    y = 700
    for w, c in (('DISCIPLINE.', WHITE), ('STRENGTH.', WHITE), ('FAITH.', PINK)):
        center(d, y, w, anton(150), c)
        y += 160
    spaced(d, y + 20, 'HARD WORK BUILDS REAL RESULTS', cinzel(26), GREY, 6)
    return im


POSTS = {
    'P01_light_day': lambda: text_fight(
        ['YOU ASK THE GARAGE COACH', 'FOR A LIGHT DAY'],
        [('me', 'Can we go light today?'),
         ('coach', 'Did I say one more?'),
         ('me', "That's literally the first set"),
         ('coach', 'Another rep.')],
        ['DO WHAT I', '~F**KN SAY,~ LAD.']),
    'P02_ego_lift': lambda: text_fight(
        ['YOU LOAD 140KG', 'TO IMPRESS THE GARAGE'],
        [('me', 'Watch this, coach'),
         ('coach', 'You lifting it,'),
         ('coach', 'or is it lifting you?'),
         ('me', '...it might be lifting me')],
        ['DROP THE WEIGHT.', 'LIFT IT ~F**KN PROPERLY.~']),
    'P03_one_more_set': lambda: photo_meme(
        'classic_life2.jpg', ['ME: "LAST SET,', 'THEN HOME."'],
        ['DID I SAY ONE MORE?', '~ANOTHER REP.~'], fy=0.35, sub='THE GARAGE COACH'),
    'P04_frail': lambda: alarm(),
    'P05_suffer': lambda: quote_card(['YOU NEED', 'TO ~SUFFER~', 'TO GROW.'], 'THE GARAGE COACH'),
    'P06_girlfriend': lambda: photo_meme(
        'violet_life.jpg', ['SHE\'S ON SET FIVE.', 'YOU\'RE ON YOUR PHONE.'],
        ['MY GIRLFRIEND', 'LIFTS ~HARDER.~'], fy=0.4, sub='THE GARAGE COACH'),
    'P07_motivation': lambda: two_row(
        [('classic_gym.jpg', 0.5, 'WAITING FOR MOTIVATION', False),
         ('pink_life.jpg', 0.3, 'SLOW IT DOWN. RIP IT.', True)], 'THE DS GYM WAY'),
    'P08_words': lambda: carousel_cover(),
}


def profile(grid):
    """Phone-sized mock-up of the profile page with the grid."""
    PW = 1170
    tile_w = (PW - 4) // 3
    tile_h = int(tile_w * 4 / 3)
    rows = (len(grid) + 2) // 3
    top = 980
    PH = top + rows * (tile_h + 2) + 60
    im = Image.new('RGB', (PW, PH), (0, 0, 0))
    d = ImageDraw.Draw(im)
    # status bar + handle
    d.text((60, 30), '9:41', font=inter(40, 'SemiBold'), fill=WHITE)
    d.text((60, 120), 'dsgym', font=inter(56, 'Bold'), fill=WHITE)
    for k in range(3):
        d.rectangle((PW - 120, 140 + k * 20, PW - 66, 145 + k * 20), fill=WHITE)
    # avatar with pink ring
    cx, cy, r = 160, 330, 110
    d.ellipse((cx - r - 12, cy - r - 12, cx + r + 12, cy + r + 12), outline=PINK, width=8)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BLACK)
    crown_cross(d, cx, cy - 62, 44, PINK)
    # stats
    for i, (n, l) in enumerate((('48', 'posts'), ('2,340', 'followers'), ('180', 'following'))):
        x = 470 + i * 240
        center(d, cy - 60, n, inter(48, 'Bold'), WHITE, cx=x)
        center(d, cy + 4, l, inter(32, 'Regular'), WHITE, cx=x)
    # bio
    by = 480
    d.text((60, by), 'DS GYM  ·  The Garage Coach', font=inter(36, 'Bold'), fill=WHITE)
    bio = ['Garage gym · Melbourne · Est. 2013',
           'Discipline. Strength. Faith.',
           'DM me. Life coaching, gym talk, meal talk.']
    for i, l in enumerate(bio):
        d.text((60, by + 52 + i * 46), l, font=inter(33, 'Regular'), fill=WHITE)
    d.text((60, by + 52 + 3 * 46), 'ds-gym.square.site', font=inter(33, 'SemiBold'), fill=(150, 180, 255))
    # buttons
    bty = by + 270
    for i, t in enumerate(('Follow', 'Message', 'Shop')):
        x0 = 60 + i * 356
        d.rounded_rectangle((x0, bty, x0 + 336, bty + 76), 18, fill=PINK if i == 0 else (38, 36, 40))
        center(d, bty + 18, t, inter(32, 'SemiBold'), BLACK if i == 0 else WHITE, cx=x0 + 168)
    # highlights
    hy = bty + 120
    hl = [('crew.jpg', 'CREW'), ('reaper_life.jpg', 'DROP 01'), ('king_singlet.jpg', 'SINGLETS'),
          ('classic_gym.jpg', 'STAPLES'), ('couple.jpg', 'REVIEWS')]
    for i, (img, lab) in enumerate(hl):
        hx = 130 + i * 228
        ph = cover(Image.open(f'{SRC}/{img}').convert('RGB'), 150, 150, 0.3)
        m = Image.new('L', (150, 150), 0)
        ImageDraw.Draw(m).ellipse((0, 0, 149, 149), fill=255)
        d.ellipse((hx - 85, hy - 5, hx + 85, hy + 165), outline=(70, 68, 72), width=4)
        im.paste(ph, (hx - 75, hy + 5), m)
        center(d, hy + 180, lab, inter(28, 'Medium'), WHITE, cx=hx)
    # tab bar
    ty = hy + 250
    d.line((0, ty + 70, PW, ty + 70), fill=(40, 38, 42), width=2)
    d.rectangle((0, ty + 66, PW // 3, ty + 72), fill=WHITE)
    for i, t in enumerate(('POSTS', 'REELS', 'TAGGED')):
        center(d, ty + 14, t, inter(28, 'SemiBold'), WHITE if i == 0 else GREY, cx=PW // 6 + i * PW // 3)
    top = ty + 74
    # grid
    for i, path in enumerate(grid):
        t = Image.open(path).convert('RGB')
        t = cover(t, tile_w, tile_h, 0.5)
        x = (i % 3) * (tile_w + 2)
        y = top + (i // 3) * (tile_h + 2)
        im.paste(t, (x, y))
    return im.crop((0, 0, PW, top + rows * (tile_h + 2)))


if __name__ == '__main__':
    made = {}
    for k, fn in POSTS.items():
        p = os.path.join(OUT, f'DSGym_{k}.jpg')
        fn().save(p, quality=92)
        made[k] = p
        print(p)
    a = lambda n: os.path.join(ADS, f'DSGym_{n}_feed.jpg')
    grid = [made['P08_words'], a('08_heart'), made['P01_light_day'],
            made['P03_one_more_set'], a('07_singlets'), made['P05_suffer'],
            a('09_thorn'), made['P04_frail'], a('03_spartan'),
            made['P02_ego_lift'], a('01_crew'), made['P06_girlfriend'],
            made['P07_motivation'], a('02_reaper'), a('13_king')]
    p = os.path.join(OUT, 'DSGym_profile_mockup.jpg')
    profile(grid).save(p, quality=90)
    print(p)
