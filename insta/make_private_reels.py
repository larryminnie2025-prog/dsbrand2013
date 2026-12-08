"""Private DS Gym Reels made from the owner's own garage photos.

Not for posting. The photos stay in the scratchpad and the clips go to ../private,
which git ignores, so neither ends up in the public repo.

Run: python3 make_private_reels.py [face_reveal|again|dress_code] [--stills]
Then: python3 make_music.py private phonk [name ...]
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps
from make_insta import anton, cinzel, spaced, BLACK, WHITE, PINK, GREY
from make_reels import W, H, FPS, ease, pop, text_layer, tee_signoff, sign_frame

S = '/tmp/claude-0/s/621660594336/scratchpad'
UP = f'{S}/up'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'private')

# Personal items on the back wall come out (source pixels, after rotation). With an offset,
# a patch of plain brick from that far away is copied over the item; without one it's blurred.
HIDE = {
    'sit': [((930, 385, 1025, 510), (-125, -235)), ((1120, 100, 1195, 175), (-60, -80)),
            ((1245, 0, 1440, 185), None), ((1445, 45, 1560, 160), None)],
    'pull': [((940, 405, 1040, 530), (-120, -235)), ((1130, 120, 1205, 205), (-60, -80)),
             ((1250, 0, 1445, 205), None), ((1450, 65, 1565, 200), None)],
    'dog_coach': [], 'dog_crew': [],
}
# where the gold IC XC NIKA print sits on the coach's back (kept in colour in dress_code)
PRINT = {'sit': (690, 465, 962, 740), 'pull': (735, 470, 880, 715), 'dog_coach': (550, 330, 790, 575)}
SIT_SHIFT = (-12, -20)   # the phone moved a touch between the two lift photos


def load(name):
    im = Image.open(f'{UP}/{name}_up.jpg').convert('RGB')
    for (x0, y0, x1, y1), off in HIDE[name]:
        p = 24
        bx = (max(0, x0 - p), max(0, y0 - p), min(im.width, x1 + p), min(im.height, y1 + p))
        if off:
            reg = im.crop((bx[0] + off[0], bx[1] + off[1], bx[2] + off[0], bx[3] + off[1]))
            # match the patch to the light around the item, so it doesn't show as a box
            ring = np.asarray(im.crop(bx)).astype(float)
            inner = np.zeros(ring.shape[:2], bool)
            inner[y0 - bx[1]:y1 - bx[1], x0 - bx[0]:x1 - bx[0]] = True
            want = ring[~inner].mean(0)
            have = np.asarray(reg).astype(float)[~inner].mean(0)
            reg = Image.fromarray(np.clip(np.asarray(reg) * (want / have), 0, 255).astype('uint8'))
            feather = 9
        else:
            reg = ImageEnhance.Brightness(im.crop(bx).filter(ImageFilter.GaussianBlur(30))).enhance(.75)
            feather = 8
        m = Image.new('L', reg.size, 0)
        ImageDraw.Draw(m).rectangle((x0 - bx[0] - 6, y0 - bx[1] - 6, x1 - bx[0] + 6, y1 - bx[1] + 6), fill=255)
        im.paste(reg, bx[:2], m.filter(ImageFilter.GaussianBlur(feather)))
    return im


def grade(im, keep=None):
    """Black and white like the rest of the brand; `keep` leaves the gold print in colour."""
    g = ImageEnhance.Contrast(ImageOps.grayscale(im).convert('RGB')).enhance(1.25)
    g = ImageEnhance.Brightness(g).enhance(.92)
    if keep:
        hsv = np.asarray(im.convert('HSV')).astype(float)
        sat = np.clip((hsv[..., 1] - 45) / 70, 0, 1)
        reg = Image.new('L', im.size, 0)
        ImageDraw.Draw(reg).ellipse(keep, fill=255)
        reg = np.asarray(reg.filter(ImageFilter.GaussianBlur(25))) / 255
        m = Image.fromarray((np.clip(sat * reg, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.5))
        col = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.4)).enhance(1.15)
        g = Image.composite(col, g, m)
    return g


def view(src, cx, cy, w, out=(W, H), shift=(0, 0)):
    """Crop `w` source px wide at the output's shape, centred on cx, cy, kept inside the photo."""
    h = w * out[1] / out[0]
    if h > src.height:
        h = src.height
        w = h * out[0] / out[1]
    x0 = min(max(cx - w / 2, 0), src.width - w) + shift[0]
    y0 = min(max(cy - h / 2, 0), src.height - h) + shift[1]
    x0, y0 = max(0, x0), max(0, y0)
    return src.resize(out, Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert('RGBA')


def kb(src, a, b, t, out=(W, H), shift=(0, 0)):
    """Slow push between two framings (cx, cy, w); t runs 0..1."""
    t = max(0., min(1., t))
    c = [a[i] + (b[i] - a[i]) * t for i in range(3)]
    return view(src, *c, out=out, shift=shift)


def shadowed(L, pad=30, strength=.8):
    out = Image.new('RGBA', (L.width, L.height + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(L, (0, pad))
    a = out.split()[3].filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12))
    sh = Image.new('RGBA', out.size, BLACK + (0,))
    sh.putalpha(a.point(lambda v: int(v * strength)))
    sh.alpha_composite(out)
    return sh


def txt(lines, fs, maxw=800, cx=470):
    return shadowed(text_layer(lines, fs, maxw=maxw, cx=cx))


def label(text, size=30, col=WHITE, track=8, cx=470):
    im = Image.new('RGBA', (W, int(size * 1.7)), (0, 0, 0, 0))
    spaced(ImageDraw.Draw(im), 0, text, cinzel(size), col, track, cx=cx)
    return shadowed(im, strength=.9)


def grad(top=True, h=700, a=.8):
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    for i in range(h):
        y = i if top else H - 1 - i
        d.line((0, y, W, y), fill=BLACK + (int(255 * a * (1 - i / h) ** 1.5),))
    return g


def flash(im, f, start, frames=4, peak=200):
    if start <= f < start + frames:
        v = int(peak * (1 - (f - start) / frames))
        im.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, v)))


def slam(f, start, frames=6, amt=.12):
    """Framing scale: starts punched in, settles to 1."""
    return 1 - amt * (1 - ease((f - start) / frames)) if f >= start else 1


# ---------------- face reveal: the Garage Coach finally shows his face ----------------
FACE = (816, 760, 640)          # dog close-up framing in dog_coach (cx, cy, width)

def face_assets():
    dc, cr = grade(load('dog_coach')), grade(load('dog_crew'))
    tease = view(dc, 757, 1008, 1134).filter(ImageFilter.GaussianBlur(40))
    tease = ImageEnhance.Brightness(tease).enhance(.3)
    return dict(dc=dc, cr=cr, tease=tease, top=grad(True, 760), bot=grad(False, 820, .85),
                sub=label('THE GARAGE COACH', 34, PINK, 10),
                ask=txt(['YOU ASKED FOR A', '~FACE REVEAL.~'], 150),
                n={k: txt([k], 380) for k in '321'},
                name=txt(['THE GARAGE ~COACH.~'], 110),
                est=label('DS GYM  ·  EST. 2013', 28, WHITE, 8),
                l1=txt(['PAY ~ATTENTION.~'], 130),
                l2=txt(['MY GIRLFRIEND', 'LIFTS ~HARDER.~'], 130),
                l3=txt(['GET IT, ~BIG DOG.~'], 130),
                sign=tee_signoff('nika_tee.jpg', 'BIG DOG ~APPROVED.~', fy=.3, zoom=.8))


def face_frame(A, f):
    END = 300
    if f >= END:
        return sign_frame(A['sign'], f - END)
    if f < 105:
        im = A['tease'].copy()
        pop(im, A['sub'], (0, 520), f, 0)
        pop(im, A['ask'], (0, 580), f, 4)
        for k, st in (('3', 60), ('2', 75), ('1', 90)):
            if st <= f < st + 15:
                pop(im, A['n'][k], (0, 900), f, st, frames=4)
        return im
    if f < 120:                                  # one beat of black before the drop
        return Image.new('RGBA', (W, H), BLACK + (255,))
    if f < 195:
        s = slam(f, 120)
        a, b = FACE, (816, 720, 560)
        t = (f - 120) / 75
        c = [a[i] + (b[i] - a[i]) * t for i in range(3)]
        im = view(A['dc'], c[0], c[1], c[2] * s)
        im.alpha_composite(A['bot'])
        im.alpha_composite(A['top'])
        pop(im, A['name'], (0, 1250), f, 124, frames=5, slide=60)
        pop(im, A['est'], (0, 1420), f, 128, frames=5, slide=40)
        pop(im, A['l1'], (0, 190), f, 150)
        flash(im, f, 120)
        return im
    if f < 240:
        im = kb(A['dc'], (757, 1008, 1134 * slam(f, 195, amt=.08)), (790, 900, 1000), (f - 195) / 45)
        im.alpha_composite(A['top'])
        pop(im, A['l2'], (0, 190), f, 195)
        return im
    im = kb(A['cr'], (980, 1008, 1134 * slam(f, 240, amt=.08)), (990, 1008, 1060), (f - 240) / 60)
    im.alpha_composite(A['bot'])
    pop(im, A['l3'], (0, 1310), f, 240)
    flash(im, f, 240, 3, 120)
    return im


# ---------------- again: the two of them repping, stop-motion on the beat ----------------
BAND_Y = 545
PULL_BOX = (380, 170, 1980, 1512)                 # both raised arms fit in the band
AG_LINES = [(0, ['SLOW IT DOWN.']), (30, ['SLOW IT DOWN.', '~RIP IT.~']), (60, ['AGAIN.']),
            (90, ['AGAIN. AGAIN.']), (120, ['AGAIN. AGAIN.', '~AGAIN.~']), (150, ['DID I SAY', '~ONE MORE?~']),
            (180, ['~ANOTHER REP.~']), (225, ['DO WHAT I', '~F**KN SAY,~ LAD.'])]


def ag_state(f):
    """'up' (arms up, gripping) or 'down', and the rep count so far."""
    if f < 30:
        return 'down', 0
    if f < 150:
        if f < 60:                              # up on 30, down on 60, up on 75 ...
            return 'up', 0
        k = (f - 60) // 15
        return ('down' if k % 2 == 0 else 'up'), min(4, k // 2 + 1)
    if f < 180:
        return 'down', 4
    if f < 270:
        k = int((f - 180) / 7.5)                # double time after the drop
        return ('up' if k % 2 == 0 else 'down'), 4 + (k + 1) // 2
    return 'up', 10


def again_assets():
    sit, pull = grade(load('sit')), grade(load('pull'))
    bw_, bh = PULL_BOX[2] - PULL_BOX[0], PULL_BOX[3] - PULL_BOX[1]
    size = (W, round(W * bh / bw_))
    def band(src, box, z=1.):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        w, h = (box[2] - box[0]) / z, (box[3] - box[1]) / z
        return src.resize(size, Image.BICUBIC, box=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)).convert('RGBA')
    sbox = tuple(v + SIT_SHIFT[i % 2] for i, v in enumerate(PULL_BOX))
    # sit box starts above the photo; nudge it down and keep the same size
    if sbox[1] < 0:
        sbox = (sbox[0], 0, sbox[2], sbox[3] - sbox[1])
    lines = {st: txt(l, 118, maxw=860, cx=W // 2) for st, l in AG_LINES}
    return dict(band=band, sit=sit, pull=pull, sbox=sbox, size=size, lines=lines,
                head=label('THE GARAGE COACH', 28, PINK, 10, cx=W // 2),
                rep=label('REP', 30, WHITE, 10, cx=740),
                nums={n: shadowed(text_layer([f'~{n}~'], 190, cx=740)) for n in range(1, 11)},
                cache={}, sign=tee_signoff('heart_tee.jpg', 'LOVE THAT ~PAIN,~ LAD.'))


def again_frame(A, f):
    END = 300
    if f >= END:
        return sign_frame(A['sign'], f - END)
    state, reps = ag_state(f)
    z = 1 + .06 * ease((f - 150) / 30) if 150 <= f < 180 else 1.
    key = (state, round(z, 3))
    if key not in A['cache']:
        src, box = (A['pull'], PULL_BOX) if state == 'up' else (A['sit'], A['sbox'])
        A['cache'][key] = A['band'](src, box, z)
    ph = A['cache'][key]
    prev = ag_state(f - 1)[0] if f else state
    jx = 8 if state != prev and f >= 30 else 0     # a little kick on each change
    im = Image.new('RGBA', (W, H), BLACK + (255,))
    im.alpha_composite(ph, (jx, BAND_Y))
    d = ImageDraw.Draw(im)
    d.rectangle((0, BAND_Y - 6, W, BAND_Y - 1), fill=PINK)
    pop(im, A['head'], (0, 150), f, 0)
    st = max(s for s, _ in AG_LINES if s <= f)
    pop(im, A['lines'][st], (0, 205), f, st, frames=4)
    if reps:
        im.alpha_composite(A['rep'], (0, 1180))
        first = next(g for g in range(f + 1) if ag_state(g)[1] == reps)
        pop(im, A['nums'][reps], (0, 1195), f, first, frames=4)
    return im


# ---------------- dress code: the IC XC NIKA tee and the bouncer on the door ----------------
def dress_assets():
    sit = grade(load('sit'), PRINT['sit'])
    pull = grade(load('pull'), PRINT['pull'])
    dc = grade(load('dog_coach'), PRINT['dog_coach'])
    return dict(sit=sit, pull=pull, dc=dc, top=grad(True, 760), bot=grad(False, 820, .85),
                ds=label('DS GYM', 34, PINK, 14),
                code=txt(['~DRESS CODE.~'], 190),
                strict=label('STRICTLY ENFORCED', 26, WHITE, 10),
                nika=label('IC XC NIKA', 40, PINK, 18),
                means=txt(['JESUS CHRIST', '~CONQUERS.~'], 120),
                sec=txt(['~SECURITY~', 'ON THE DOOR.'], 140),
                held=txt(['YOU WANT TO BE', '~HELD DOWN?~'], 130),
                inn=txt(['~YOU\'RE IN.~'], 190),
                sign=tee_signoff('nika_tee.jpg', 'GOD CONQUERS ~FEAR.~', fy=.3, zoom=.8))


def dress_frame(A, f):
    END = 285
    if f >= END:
        return sign_frame(A['sign'], f - END)
    if f < 60:
        im = kb(A['sit'], (830, 756, 850), (835, 700, 760), f / 60)
        im.alpha_composite(A['top'])
        pop(im, A['ds'], (0, 200), f, 0)
        pop(im, A['code'], (0, 245), f, 4)
        pop(im, A['strict'], (0, 470), f, 12)
        return im
    if f < 120:
        im = kb(A['sit'], (837, 600, 560 * slam(f, 60)), (837, 590, 520), (f - 60) / 60)
        im.alpha_composite(A['bot'])
        pop(im, A['nika'], (0, 1190), f, 62)
        pop(im, A['means'], (0, 1250), f, 70)
        flash(im, f, 60, 3, 120)
        return im
    if f < 180:
        im = kb(A['dc'], (757, 1008, 1134 * slam(f, 120, amt=.08)), (780, 950, 1040), (f - 120) / 60)
        im.alpha_composite(A['top'])
        pop(im, A['sec'], (0, 190), f, 122)
        return im
    if f < 225:
        im = kb(A['dc'], (816, 760, 600 * slam(f, 180)), (816, 730, 540), (f - 180) / 45)
        im.alpha_composite(A['top'])
        pop(im, A['held'], (0, 190), f, 180)
        flash(im, f, 180)
        return im
    im = kb(A['pull'], (900, 756, 850 * slam(f, 225, amt=.08)), (880, 720, 800), (f - 225) / 60)
    im.alpha_composite(A['bot'])
    pop(im, A['inn'], (0, 1240), f, 225)
    return im


REELS = {
    'face_reveal': (face_assets, face_frame, 378, [10, 70, 125, 160, 200, 250, 330]),
    'again': (again_assets, again_frame, 378, [10, 40, 125, 160, 190, 230, 280, 330]),
    'dress_code': (dress_assets, dress_frame, 363, [20, 80, 140, 190, 240, 320]),
}


def render(name, stills=False):
    mk, frame, n, checks = REELS[name]
    A = mk()
    os.makedirs(OUT, exist_ok=True)
    if stills:
        for f in checks:
            frame(A, f).convert('RGB').save(f'{S}/priv_{name}_{f}.jpg')
        return
    out = os.path.join(OUT, f'DSGym_Private_{name}.mp4')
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
