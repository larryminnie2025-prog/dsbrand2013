"""DS Gym Reels: 5AM alarm and light-day text fight. Silent, 1080x1920, 30 fps.
Run: python3 make_reels.py [alarm|fight] [--stills]"""
import os, sys, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from make_insta import (anton, cinzel, inter, spaced, center, two_tone, crown_cross,
                        cover, bw, wrap, SRC, BLACK, WHITE, PINK, GREY, BUB)

W, H, FPS = 1080, 1920, 30


def garage_bg(name, blur=7, bright=0.33):
    im = bw(cover(Image.open(f'{SRC}/{name}.jpg').convert('RGB'), W, H, 0.5), 1.15)
    return ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(blur))).enhance(bright).convert('RGBA')
OUT = os.path.dirname(os.path.abspath(__file__))


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def pop(base, layer, xy, f, start, frames=5, slide=0):
    """Paste RGBA layer; from `start` it scales 1.18 -> 1.0 (or slides up by `slide`)."""
    if f < start:
        return
    t = ease((f - start) / frames)
    x, y = xy
    if slide:
        base.alpha_composite(layer, (int(x), int(y + slide * (1 - t))))
        return
    s = 1.18 - 0.18 * t
    lw, lh = int(layer.width * s), int(layer.height * s)
    L = layer.resize((lw, lh), Image.LANCZOS)
    base.alpha_composite(L, (int(x - (lw - layer.width) / 2), int(y - (lh - layer.height) / 2)))


def text_layer(lines, fs_max, maxw=800, gap=1.08, cx=470):
    # kept clear of the like/comment/share buttons on the right
    tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    fs = fs_max
    while any(tmp.textlength(l.replace('~', ''), font=anton(fs)) > maxw for l in lines):
        fs -= 4
    lh = int(fs * gap)
    im = Image.new('RGBA', (W, lh * len(lines) + int(fs * 0.3)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        two_tone(d, i * lh, l, anton(fs), cx=cx)
    return im


def signoff():
    im = Image.new('RGBA', (W, H), BLACK + (255,))
    d = ImageDraw.Draw(im)
    crown_cross(d, W // 2, 470, 70, PINK)
    center(d, 720, 'GARAGE COACH', anton(150), WHITE)
    center(d, 900, 'DM ME', anton(210), PINK)
    spaced(d, 1200, 'LIFE COACHING  ·  GYM TALK  ·  MEAL TALK', cinzel(30), WHITE, 6)
    spaced(d, 1270, 'JOIN THE CREW.', cinzel(40), WHITE, 10)
    d.rectangle((490, 1360, 590, 1366), fill=PINK)
    spaced(d, 1400, 'DS-GYM.SQUARE.SITE', inter(28, 'SemiBold'), GREY, 4)
    return im


def tee_signoff(img, kicker, fy=0.5, zoom=0.86):
    """End card that sells the tee: matching tee photo, a one-line wink, the shop, DM ME underneath."""
    base = Image.new('RGBA', (W, H), BLACK + (255,))
    d = ImageDraw.Draw(base)
    crown_cross(d, W // 2, 150, 34, PINK)
    d2 = ImageDraw.Draw(base)
    center(d2, 1105, 'DS GYM TEES', anton(104), WHITE)
    link = 'DS-GYM.SQUARE.SITE'
    f = inter(46, 'Bold')
    tw = d2.textlength(link, font=f)
    d2.text(((W - tw) / 2, 1250), link, font=f, fill=WHITE)
    d2.rectangle(((W - tw) / 2, 1314, (W + tw) / 2, 1319), fill=PINK)
    spaced(d2, 1360, 'FROM $50  ·  EST. 2013  ·  MELBOURNE', cinzel(26), GREY, 6)
    spaced(d2, 1420, 'DM ME  ·  JOIN THE CREW.', cinzel(30), WHITE, 8)
    ph = Image.open(f'{SRC}/{img}').convert('RGB')
    side = int(min(ph.size) * zoom)
    x0 = (ph.width - side) // 2
    y0 = int((ph.height - side) * fy)
    ph = ph.crop((x0, y0, x0 + side, y0 + side)).resize((640, 640), Image.LANCZOS)
    m = Image.new('L', (640, 640), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 639, 639), 36, fill=255)
    photo = Image.new('RGBA', (652, 652), (0, 0, 0, 0))
    ImageDraw.Draw(photo).rounded_rectangle((0, 0, 651, 651), 40, fill=PINK + (255,))
    photo.paste(ph, (6, 6), m)
    return dict(base=base, photo=photo, kick=text_layer([kicker], 92, maxw=900, cx=540))


def sign_frame(S, t):
    im = S['base'].copy()
    pop(im, S['kick'], (0, 255), t, 0, frames=5)
    pop(im, S['photo'], ((W - 652) // 2, 410), t, 3, frames=6, slide=90)
    return im


# ---------------- 5AM alarm ----------------

def alarm_assets():
    bg = garage_bg('garage_night', blur=9, bright=0.36)

    def clock(t):
        L = Image.new('RGBA', (W, 380), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        center(d, 0, 'Thursday 10 December', inter(40, 'Medium'), WHITE)
        center(d, 40, t, inter(260, 'SemiBold'), WHITE)
        return L

    def note(msg, hot):
        L = Image.new('RGBA', (940, 170), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rounded_rectangle((0, 0, 939, 169), 40, fill=(34, 32, 36, 245))
        d.rounded_rectangle((30, 35, 130, 135), 24, fill=PINK)
        crown_cross(d, 80, 50, 22, BLACK)
        d.text((156, 34), 'GARAGE COACH', font=inter(32, 'SemiBold'), fill=WHITE)
        d.text((870 - d.textlength('now', font=inter(28, 'Regular')), 36), 'now', font=inter(28, 'Regular'), fill=GREY)
        d.text((156, 82), msg, font=inter(44, 'SemiBold' if hot else 'Regular'), fill=PINK if hot else WHITE)
        return L

    def snooze():
        L = Image.new('RGBA', (520, 130), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rounded_rectangle((0, 0, 519, 129), 65, fill=(60, 58, 62, 255))
        center(d, 34, 'SNOOZE', inter(50, 'SemiBold'), WHITE, cx=260)
        return L

    return dict(bg=bg, c459=clock('4:59'), c500=clock('5:00'),
                n=[note("Let's f**kn go.", False), note('You want to be f**kn frail?', False), note('Lift.', True)],
                snooze=snooze(), no=text_layer(['~NO.~'], 240),
                cap=text_layer(['YOUR ~5AM~ ALARM.'], 130),
                sign=tee_signoff('heart_tee.jpg', 'FOR THE ~5AM~ CREW.'))


def alarm_frame(A, f):
    END = 270
    if f >= END:
        return sign_frame(A['sign'], f - END)
    im = A['bg'].copy()
    im.alpha_composite(A['c459'] if f < 120 else A['c500'], (0, 230))
    for i, st in enumerate((30, 60, 90)):
        pop(im, A['n'][i], (70, 660 + i * 195), f, st, frames=6, slide=60)
    if f >= 135:
        if f < 180:
            pop(im, A['snooze'], (280, 1320), f, 135)
        else:  # NO. stamps, snooze falls off the screen
            fall = ease((f - 180) / 30) * 900
            S = A['snooze'].rotate(-min(25, (f - 180) * 1.5), expand=True, resample=Image.BICUBIC)
            im.alpha_composite(S, (280, int(1320 + fall)))
    if f < 225:
        pop(im, A['no'], (0, 1180), f, 180, frames=4)
    if f >= 225:
        pop(im, A['cap'], (0, 1260), f, 225, frames=4)
    return im


# ---------------- text fight ----------------

def fight_assets():
    msgs = [('me', 'Can we go light today?', 30),
            ('coach', 'Did I say one more?', 75),
            ('me', "That's literally the first set", 105),
            ('coach', 'Another rep.', 150)]
    f = inter(50, 'SemiBold')
    tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    bubbles, y = [], 560
    for who, text, st in msgs:
        tw = tmp.textlength(text, font=f)
        bw_, bh = int(tw + 72), 104
        L = Image.new('RGBA', (bw_, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rounded_rectangle((0, 0, bw_ - 1, bh - 1), 36, fill=(BUB if who == 'me' else PINK) + (255,))
        d.text((36, 22), text, font=f, fill=WHITE if who == 'me' else BLACK)
        x = W - 80 - bw_ if who == 'me' else 80
        bubbles.append((L, x, y, st, who))
        y += bh + 34
    head = Image.new('RGBA', (W, 460), (0, 0, 0, 0))
    d = ImageDraw.Draw(head)
    spaced(d, 210, 'POV', cinzel(34), PINK, 12)
    center(d, 262, 'YOU ASK THE GARAGE COACH', anton(70), WHITE)
    center(d, 342, 'FOR A LIGHT DAY', anton(70), WHITE)
    chat = Image.new('RGBA', (W, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(chat)
    d.line((80, 0, W - 80, 0), fill=(40, 38, 42), width=2)
    d.ellipse((90, 24, 160, 94), fill=PINK)
    crown_cross(d, 125, 33, 16, BLACK)
    d.text((180, 26), 'Garage Coach', font=inter(36, 'Bold'), fill=WHITE)
    d.text((180, 68), 'online', font=inter(26, 'Regular'), fill=PINK)
    return dict(bg=garage_bg('garage_door', bright=0.24), head=head, chat=chat, bubbles=bubbles, y_end=y,
                l1=text_layer(['DO WHAT I'], 150), l2=text_layer(['~F**KN SAY,~ LAD.'], 150),
                sign=tee_signoff('silk_tee.jpg', 'NO ~LIGHT~ DAYS.'))


def dots(im, x, y, f):
    d = ImageDraw.Draw(im)
    for i in range(3):
        on = (f // 5) % 3 == i
        d.ellipse((x + i * 36, y, x + 22 + i * 36, y + 22), fill=PINK if on else (110, 40, 70))


def fight_frame(A, f):
    END = 285
    if f >= END:
        return sign_frame(A['sign'], f - END)
    im = A['bg'].copy()
    im.alpha_composite(A['head'], (0, 0))
    im.alpha_composite(A['chat'], (0, 430))
    for L, x, y, st, who in A['bubbles']:
        if who == 'coach' and st - 30 <= f < st:
            dots(im, 100, y + 40, f)
        pop(im, L, (x, y), f, st, frames=5, slide=40)
    if 180 <= f < 210:
        dots(im, 100, A['y_end'] + 20, f)
    pop(im, A['l1'], (0, A['y_end'] + 50), f, 210, frames=4)
    pop(im, A['l2'], (0, A['y_end'] + 210), f, 225, frames=4)
    return im



# ---------------- the boys group chat ----------------

BOYS = [  # (sender, text, start frame, replaces previous item)
    ('Bricky', "Can't train tonight boys, missus wants me home", 15),
    ('Tank', "Same. Leg's still sore from Sunday", 45),
    ('Gazza', 'Reckon I\'ve got a cold coming', 75),
    ('Shorty', "it's raining tho", 105),
    ('DOTS', '', 120),
    ('COACH', 'No one likes you.', 150),
    ('COACH', 'No one cares.', 180),
    ('COACH', 'Rip it up.', 210),
    ('Bricky', 'in.', 240), ('Tank', 'in.', 255), ('Gazza', 'in.', 270), ('Shorty', 'in.', 285),
]
CHAT_TOP, CHAT_BOT = 500, 1470


def boys_assets():
    tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    items = []
    for who, text, st in BOYS:
        if who == 'DOTS':
            L = Image.new('RGBA', (W, 90), (0, 0, 0, 0))
            d = ImageDraw.Draw(L)
            d.rounded_rectangle((W - 80 - 170, 0, W - 80, 86), 40, fill=(70, 20, 40, 255))
            items.append(dict(L=L, st=st, end=150, dots=True, push=True))
            continue
        coach = who == 'COACH'
        f = inter(62 if coach else 46, 'Bold' if coach else 'SemiBold')
        lines = wrap(tmp, text, f, 700)
        lh = 76 if coach else 58
        tw = max(tmp.textlength(l, font=f) for l in lines)
        bw_, bh = int(tw + 76), lh * len(lines) + 44
        name_h = 0 if coach else 40
        L = Image.new('RGBA', (W, bh + name_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        x0 = W - 80 - bw_ if coach else 80
        if not coach:
            d.text((x0 + 20, 0), who, font=inter(28, 'SemiBold'), fill=GREY)
        d.rounded_rectangle((x0, name_h, x0 + bw_, name_h + bh), 38,
                            fill=PINK + (255,) if coach else BUB + (255,))
        for i, l in enumerate(lines):
            d.text((x0 + 38, name_h + 20 + i * lh), l, font=f, fill=BLACK if coach else WHITE)
        items.append(dict(L=L, st=st, end=None, dots=False, push=(st != 150)))
    head = Image.new('RGBA', (W, CHAT_TOP), (0, 0, 0, 0))
    d = ImageDraw.Draw(head)
    spaced(d, 190, 'POV', cinzel(34), PINK, 12)
    center(d, 240, 'THE GROUP CHAT AN HOUR', anton(68), WHITE)
    center(d, 318, 'BEFORE SESSION', anton(68), WHITE)
    d.line((80, 420, W - 80, 420), fill=(40, 38, 42), width=2)
    d.text((80, 440), 'THE BOYS', font=inter(34, 'Bold'), fill=WHITE)
    d.text((80 + d.textlength('THE BOYS', font=inter(34, 'Bold')) + 20, 446), '5 members',
           font=inter(26, 'Regular'), fill=GREY)
    fade = Image.new('RGBA', (W, 60), (0, 0, 0, 0))
    for i in range(60):
        ImageDraw.Draw(fade).line((0, i, W, i), fill=BLACK + (int(255 * (1 - i / 59)),))
    return dict(bg=garage_bg('garage_cables'), items=items, head=head, fade=fade,
                sign=tee_signoff('crew.jpg', 'THE BOYS ARE ~IN.~', fy=0.55, zoom=1.0))


def boys_frame(A, f):
    END = 330
    if f >= END:
        return sign_frame(A['sign'], f - END)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vis = [it for it in A['items'] if it['st'] <= f and (it['end'] is None or f < it['end'])]
    gap = 26
    newest = vis[-1] if vis else None
    push = 0
    if newest and newest['push']:
        push = (1 - ease((f - newest['st']) / 5)) * (newest['L'].height + gap)
    y = CHAT_BOT + push
    for it in reversed(vis):
        y -= it['L'].height
        if y + it['L'].height < CHAT_TOP - 100:
            break
        if it is newest and f - it['st'] < 5:
            pop(im, it['L'], (0, y), f, it['st'], frames=5)
        else:
            im.alpha_composite(it['L'], (0, int(y)))
        if it['dots']:
            d = ImageDraw.Draw(im)
            for i in range(3):
                on = (f // 5) % 3 == i
                d.ellipse((W - 80 - 140 + i * 40, y + 32, W - 80 - 116 + i * 40, y + 56),
                          fill=PINK if on else (130, 40, 80))
        y -= gap
    # clip the chat under the header with a soft fade
    mask = Image.new('L', (W, H), 255)
    md = ImageDraw.Draw(mask)
    md.rectangle((0, 0, W, CHAT_TOP), fill=0)
    for i in range(60):
        md.line((0, CHAT_TOP + i, W, CHAT_TOP + i), fill=int(255 * i / 59))
    chat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    chat.paste(im, (0, 0), mask)
    out = A['bg'].copy()
    out.alpha_composite(chat)
    out.alpha_composite(A['head'], (0, 0))
    return out


# ---------------- barbell: how much should I lift? ----------------

BB_Y, BB_CX = 900, 470               # bar centre line; kept left of the app's buttons
COL_L, COL_R, END_L, END_R = 250, 690, 80, 860
PAIRS = [(20, 30), (20, 90), (25, 150), (25, 210)]   # (plate kg, slam frame) - lands on the beat
FLY = {3: 232, 2: 237, 1: 242}                        # outer plates leave first
BB_LINES = [  # coach lines, his own words; each replaces the last
    (45, ['~F**KN~ LIFT MORE.'], 120),
    (105, ['MY GIRLFRIEND', 'LIFTS ~HARDER.~'], 120),
    (165, ['YOU WANT TO BE', 'F**KN FRAIL? ~LIFT.~'], 120),
    (225, ['~DROP THE WEIGHT.~'], 150),
    (270, ['LIFT IT', '~F**KN PROPERLY.~'], 150),
]


def plate_img(kg):
    w, h = (36, 330) if kg == 20 else (42, 360)
    L = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 8, fill=(WHITE if kg == 20 else PINK) + (255,))
    d.rectangle((3, h // 2 - 40, w - 4, h // 2 + 40), fill=(60, 58, 62, 255))
    T = Image.new('RGBA', (90, 40), (0, 0, 0, 0))
    center(ImageDraw.Draw(T), 0, str(kg), anton(32), BLACK, cx=45)
    T = T.rotate(90, expand=True)
    L.alpha_composite(T, ((w - T.width) // 2, 40))
    L.alpha_composite(T, ((w - T.width) // 2, h - 40 - T.height))
    return L


def barbell_assets():
    head = Image.new('RGBA', (W, 460), (0, 0, 0, 0))
    d = ImageDraw.Draw(head)
    spaced(d, 190, 'POV', cinzel(34), PINK, 12)
    center(d, 240, 'YOU ASK THE GARAGE COACH', anton(68), WHITE)
    center(d, 318, 'HOW MUCH TO LIFT', anton(68), WHITE)
    kgs = {k: text_layer([(f'~{k} KG~' if k == 200 else f'{k} ~KG~')], 190) for k in (20, 60, 100, 150, 200)}
    return dict(bg=garage_bg('garage_door', bright=0.26), head=head, kgs=kgs,
                plates={20: plate_img(20), 25: plate_img(25)},
                lines=[(st, text_layer(ls, fs)) for st, ls, fs in BB_LINES],
                sign=tee_signoff('spartan_life.jpg', 'LIFT IT ~PROPERLY.~', fy=0.32, zoom=0.98))


def barbell_frame(A, f):
    END = 330
    if f >= END:
        return sign_frame(A['sign'], f - END)
    im = A['bg'].copy()
    im.alpha_composite(A['head'], (0, 0))

    # screen shake on every slam
    hits = [st for _, st in PAIRS] + [225]
    last = max([h for h in hits if h <= f], default=-99)
    k = max(0, 1 - (f - last) / 8)
    sx, sy = int(14 * k * (1 if f % 2 else -1)), int(10 * k * (1 if f % 3 else -1))

    # bar bends under 200 KG, straightens as the plates come off
    bend = 0.0
    if 210 <= f < 232:
        bend = ease((f - 210) / 6) * 46 + 4 * (f % 2)
    elif 232 <= f < 250:
        bend = 46 * (1 - ease((f - 232) / 14))
    yb = lambda x: BB_Y + sy + bend * ((x - BB_CX) / (BB_CX - END_L)) ** 2

    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = lambda a, b: [(x + sx, yb(x)) for x in range(a, b + 1, 10)]
    d.line(pts(COL_L, COL_R), fill=(176, 172, 176), width=16, joint='curve')
    d.line(pts(END_L, COL_L), fill=(214, 210, 212), width=28, joint='curve')
    d.line(pts(COL_R, END_R), fill=(214, 210, 212), width=28, joint='curve')
    for cxl in (COL_L, COL_R):
        d.rectangle((cxl - 9 + sx, yb(cxl) - 34, cxl + 9 + sx, yb(cxl) + 34), fill=(90, 88, 92))

    # plates: slide in over 6 frames, landing on the beat; outer ones fly off on DROP THE WEIGHT
    off_l, off_r = COL_L - 12, COL_R + 12
    for i, (kg, st) in enumerate(PAIRS):
        P = A['plates'][kg]
        if f < st - 6:
            break
        t = ease((f - (st - 6)) / 6)
        xl = off_l - P.width - 4
        xr = off_r + 4
        slide = (1 - t) * 560
        fx = fy = rot = 0
        if i in FLY and f >= FLY[i]:
            u = f - FLY[i]
            fx, fy, rot = 46 * u, 3.2 * u * u - 18 * u, 4 * u
        for side, x0 in ((-1, xl - slide), (1, xr + slide)):
            x = x0 + side * fx + sx
            y = yb(x + P.width / 2) - P.height / 2 + fy
            Q = P.rotate(side * -rot, expand=True, resample=Image.BICUBIC) if rot else P
            if -Q.width < x < W and y < H:
                layer.alpha_composite(Q, (int(x - (Q.width - P.width) / 2), int(y - (Q.height - P.height) / 2)))
        off_l -= P.width + 4
        off_r += P.width + 4

    # weight counter
    kg = 20
    for i, (pk, st) in enumerate(PAIRS):
        if f >= st:
            kg += 2 * pk
    for i, fs in FLY.items():
        if f >= fs:
            kg -= 2 * PAIRS[i][0]
    kst = max([st for _, st in PAIRS if st <= f] + [s for s in FLY.values() if s <= f], default=0)
    pop(layer, A['kgs'][kg], (sx, 480 + sy), f, kst, frames=4)
    im.alpha_composite(layer)

    # coach line
    cur = [(st, L) for st, L in A['lines'] if st <= f]
    if cur:
        st, L = cur[-1]
        pop(im, L, (0, 1190), f, st, frames=4)
    return im


# ---------------- system screen: motivation fails, discipline installs ----------------

WX0, WX1, WY0, WY1 = 80, 860, 500, 1170       # window, clear of the app's buttons
SYS_ERR, SYS_INST, SYS_DONE = 90, 120, 165
SYS_TICKS = [('DISCIPLINE', 165), ('STRENGTH', 180), ('FAITH', 195)]


def check(d, x, y, s, col, w=9):
    d.line((x, y + s * .5, x + s * .38, y + s * .88, x + s, y + s * .1), fill=col, width=w, joint='curve')


def system_assets():
    head = Image.new('RGBA', (W, 460), (0, 0, 0, 0))
    d = ImageDraw.Draw(head)
    spaced(d, 190, 'POV', cinzel(34), PINK, 12)
    center(d, 240, 'YOUR BRAIN', anton(68), WHITE)
    center(d, 318, 'AT 5AM', anton(68), WHITE)
    err = Image.new('RGBA', (WX1 - WX0 - 80, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(err)
    d.rounded_rectangle((0, 0, err.width - 1, 299), 26, fill=(42, 10, 24, 250), outline=PINK, width=5)
    spaced(d, 30, 'ERROR', cinzel(30), PINK, 12, cx=err.width / 2)
    center(d, 76, 'MOTIVATION', anton(76), WHITE, cx=err.width / 2)
    center(d, 168, 'NOT FOUND.', anton(76), PINK, cx=err.width / 2)
    ticks = []
    for word, st in SYS_TICKS:
        L = Image.new('RGBA', (WX1 - WX0 - 80, 86), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        d.rounded_rectangle((0, 8, 70, 78), 14, fill=PINK)
        check(d, 14, 24, 42, BLACK)
        d.text((100, 0), word, font=anton(72), fill=WHITE)
        ticks.append((L, st))
    return dict(bg=garage_bg('garage_cables', bright=0.22), head=head, err=err, ticks=ticks,
                l1=text_layer(['YOU AGAINST YOU.'], 120), l2=text_layer(['~RIP IT, BIG DOG.~'], 120),
                sign=tee_signoff('laurel_tee.jpg', 'DISCIPLINE ~INSTALLED.~'))


def system_frame(A, f):
    END = 285
    if f >= END:
        return sign_frame(A['sign'], f - END)
    im = A['bg'].copy()
    im.alpha_composite(A['head'], (0, 0))
    k = max(0, 1 - (f - SYS_ERR) / 8) if f >= SYS_ERR else 0
    sx = int(16 * k * (1 if f % 2 else -1))

    win = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(win)
    d.rounded_rectangle((WX0, WY0, WX1, WY1), 34, fill=(18, 17, 20, 235), outline=(52, 50, 56), width=2)
    d.line((WX0, WY0 + 78, WX1, WY0 + 78), fill=(52, 50, 56), width=2)
    ready = f >= 200
    d.ellipse((WX0 + 32, WY0 + 28, WX0 + 54, WY0 + 50), fill=PINK if ready or f % 30 < 20 else (90, 30, 55))
    d.text((WX0 + 74, WY0 + 22), 'SYSTEM  ·  READY' if ready else 'SYSTEM  ·  05:00', font=inter(30, 'Bold'),
           fill=PINK if ready else GREY)

    def bar(y, label, pct, col):
        d.text((WX0 + 40, y), label, font=inter(40, 'SemiBold'), fill=WHITE)
        p = f'{int(pct)}%'
        d.text((WX1 - 40 - d.textlength(p, font=inter(40, 'SemiBold')), y), p, font=inter(40, 'SemiBold'), fill=col)
        d.rounded_rectangle((WX0 + 40, y + 66, WX1 - 40, y + 94), 14, fill=(48, 46, 52))
        w = (WX1 - WX0 - 80) * pct / 100
        if w > 28:
            d.rounded_rectangle((WX0 + 40, y + 66, WX0 + 40 + w, y + 94), 14, fill=col)

    if f < SYS_INST:
        # crawls to 3% and stalls; goes grey when it fails
        pct = min(3, max(0, (f - 15) / 22)) if f >= 15 else 0
        bar(WY0 + 120, 'Loading MOTIVATION', pct, PINK if f < SYS_ERR else (110, 106, 112))
    else:
        pct = 100 * ease((f - SYS_INST) / (SYS_DONE - SYS_INST)) ** 1.2 if f < SYS_DONE else 100
        bar(WY0 + 120, 'Installing DISCIPLINE', pct, PINK)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.alpha_composite(win, (sx, 0))
    if SYS_ERR <= f < SYS_INST:
        pop(out, A['err'], (WX0 + 40 + sx, WY0 + 290), f, SYS_ERR, frames=4)
    for i, (L, st) in enumerate(A['ticks']):
        pop(out, L, (WX0 + 40, WY0 + 290 + i * 112), f, st, frames=4)
    im.alpha_composite(out)
    pop(im, A['l1'], (0, 1225), f, 210, frames=4)
    pop(im, A['l2'], (0, 1355), f, 240, frames=4)
    return im


# ---------------- fit check: the coach rates your gym fit ----------------

FIT = [  # (who, text or IMG:name, start). Coach lines are his; 'me' lines are drafts.
    ('me', 'New gym fit. Thoughts?', 20),
    ('me', 'IMG:plain', 30),
    ('dots', '', 45),
    ('coach', 'My girlfriend lifts harder.', 75),
    ('me', "It's a shirt bro", 105),
    ('dots', '', 120),
    ('coach', 'Pay attention.', 150),
    ('coach', 'IMG:heart_tee.jpg', 165),
    ('coach', 'Love that pain, lad.', 180),
    ('me', 'where do I get that', 210),
    ('dots', '', 222),
    ('coach', 'Get it, big dog.', 240),
]
FIT_TOP, FIT_BOT = 560, 1470


def plain_tee(s=330):
    L = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, 0, s - 1, s - 1), 36, fill=(66, 64, 70, 255))
    c, k = s / 2, s / 330
    tee = [(c - 70, 70), (c - 30, 60), (c - 18, 78), (c + 18, 78), (c + 30, 60), (c + 70, 70), (c + 125, 120),
           (c + 95, 160), (c + 66, 140), (c + 66, 270), (c - 66, 270), (c - 66, 140), (c - 95, 160), (c - 125, 120)]
    d.polygon([(c + (x - c) * k, y * k) for x, y in tee], fill=(150, 148, 152))
    d.chord((c - 20, 66, c + 20, 92), 0, 180, fill=(66, 64, 70))
    return L


def photo_bubble(img, s=360):
    ph = Image.open(f'{SRC}/{img}').convert('RGB')
    side = int(min(ph.size) * .86)
    x0, y0 = (ph.width - side) // 2, (ph.height - side) // 2
    ph = ph.crop((x0, y0, x0 + side, y0 + side)).resize((s - 12, s - 12), Image.LANCZOS)
    L = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(L).rounded_rectangle((0, 0, s - 1, s - 1), 38, fill=PINK + (255,))
    m = Image.new('L', ph.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, ph.width - 1, ph.height - 1), 32, fill=255)
    L.paste(ph, (6, 6), m)
    return L


def fit_assets():
    tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    items = []
    for i, (who, text, st) in enumerate(FIT):
        if who == 'dots':
            L = Image.new('RGBA', (W, 90), (0, 0, 0, 0))
            ImageDraw.Draw(L).rounded_rectangle((80, 0, 250, 86), 40, fill=(70, 20, 40, 255))
            items.append(dict(L=L, st=st, end=FIT[i + 1][2], dots=True, push=True))
            continue
        coach = who == 'coach'
        after_dots = i > 0 and FIT[i - 1][0] == 'dots'
        if text.startswith('IMG:'):
            B = plain_tee() if text == 'IMG:plain' else photo_bubble(text[4:])
            L = Image.new('RGBA', (W, B.height), (0, 0, 0, 0))
            L.alpha_composite(B, (80 if coach else W - 80 - B.width, 0))
        else:
            big = text == 'Get it, big dog.'
            f = inter(70 if big else 54 if coach else 46, 'Bold' if coach else 'SemiBold')
            tw = tmp.textlength(text, font=f)
            bw_, bh = int(tw + 76), (112 if big else 96 if coach else 88)
            L = Image.new('RGBA', (W, bh), (0, 0, 0, 0))
            d = ImageDraw.Draw(L)
            x0 = 80 if coach else W - 80 - bw_
            d.rounded_rectangle((x0, 0, x0 + bw_, bh), 38, fill=(PINK if coach else BUB) + (255,))
            d.text((x0 + 38, (bh - f.size * 1.2) / 2), text, font=f, fill=BLACK if coach else WHITE)
        items.append(dict(L=L, st=st, end=None, dots=False, push=not after_dots))
    head = Image.new('RGBA', (W, FIT_TOP), (0, 0, 0, 0))
    d = ImageDraw.Draw(head)
    spaced(d, 190, 'POV', cinzel(34), PINK, 12)
    center(d, 240, 'YOU SEND THE GARAGE COACH', anton(68), WHITE)
    center(d, 318, 'YOUR NEW GYM FIT', anton(68), WHITE)
    d.line((80, 430, W - 80, 430), fill=(40, 38, 42), width=2)
    d.ellipse((90, 452, 160, 522), fill=PINK)
    crown_cross(d, 125, 461, 16, BLACK)
    d.text((180, 454), 'Garage Coach', font=inter(36, 'Bold'), fill=WHITE)
    d.text((180, 496), 'online', font=inter(26, 'Regular'), fill=PINK)
    return dict(bg=garage_bg('garage_night', blur=9, bright=0.26), items=items, head=head,
                sign=tee_signoff('heart_tee.jpg', 'FIT CHECK: ~PASSED.~'))


def fit_frame(A, f):
    END = 300
    if f >= END:
        return sign_frame(A['sign'], f - END)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vis = [it for it in A['items'] if it['st'] <= f and (it['end'] is None or f < it['end'])]
    gap = 26
    newest = vis[-1] if vis else None
    push = 0
    if newest and newest['push']:
        push = (1 - ease((f - newest['st']) / 5)) * (newest['L'].height + gap)
    y = FIT_BOT + push
    for it in reversed(vis):
        y -= it['L'].height
        if y + it['L'].height < FIT_TOP - 100:
            break
        if it is newest and f - it['st'] < 5:
            pop(im, it['L'], (0, y), f, it['st'], frames=5)
        else:
            im.alpha_composite(it['L'], (0, int(y)))
        if it['dots']:
            d = ImageDraw.Draw(im)
            for i in range(3):
                on = (f // 5) % 3 == i
                d.ellipse((110 + i * 40, y + 32, 134 + i * 40, y + 56), fill=PINK if on else (130, 40, 80))
        y -= gap
    mask = Image.new('L', (W, H), 255)
    md = ImageDraw.Draw(mask)
    md.rectangle((0, 0, W, FIT_TOP), fill=0)
    for i in range(60):
        md.line((0, FIT_TOP + i, W, FIT_TOP + i), fill=int(255 * i / 59))
    chat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    chat.paste(im, (0, 0), mask)
    out = A['bg'].copy()
    out.alpha_composite(chat)
    out.alpha_composite(A['head'], (0, 0))
    return out


REELS = {
    'fit': (fit_assets, fit_frame, 378, 'DSGym_Reel_fit_check.mp4', [40, 90, 112, 158, 172, 186, 215, 250, 330]),
    'system': (system_assets, system_frame, 363, 'DSGym_Reel_system.mp4', [60, 100, 140, 170, 200, 225, 250, 300]),
    'barbell': (barbell_assets, barbell_frame, 408, 'DSGym_Reel_barbell.mp4', [20, 60, 120, 180, 214, 228, 240, 290, 340]),
    'alarm': (alarm_assets, alarm_frame, 348, 'DSGym_Reel_5am_alarm.mp4', [160, 200, 240, 300]),
    'boys': (boys_assets, boys_frame, 408, 'DSGym_Reel_the_boys.mp4', [110, 165, 225, 300]),
    'fight': (fight_assets, fight_frame, 363, 'DSGym_Reel_light_day.mp4', [65, 160, 200, 250, 320]),
}


def render(name, stills=False):
    mk, frame, n, fn, checks = REELS[name]
    A = mk()
    if stills:
        for f in checks:
            frame(A, f).convert('RGB').save(f'/tmp/claude-0/s/621660594336/scratchpad/{name}_{f}.jpg')
        return
    out = os.path.join(OUT, fn)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow',
                          '-crf', '18', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
                          '-vf', 'scale=out_range=tv', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(frame(A, f).convert('RGB').tobytes())
    p.stdin.close()
    p.wait()
    print(out)


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(REELS)
    for nm in names:
        render(nm, '--stills' in sys.argv)
