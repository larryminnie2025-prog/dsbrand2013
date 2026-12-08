"""Music beds for the DS Gym Reels, version 2.

Everything is synthesised here (no samples, no licensed music), so TikTok labels it
"original sound" and nothing can be muted for copyright.

Two styles, both 120 BPM in A minor so they lock to the 15-frame cuts and the pings:
  phonk - pitched 808 cowbell riff, distorted 808, clap on 2 and 4 (the gym TikTok sound)
  trap  - dark FM bells over a pad, sliding 808, triplet hat rolls

Each Reel is arranged: filtered intro -> one beat of silence -> the drop lands on the
punch line -> hard stop and a big hit on the sign-off card.

Run:  python3 make_music.py sample          -> The Boys clip in both styles, to choose from
      python3 make_music.py private phonk [name ...]  -> the private Reels in ../private
      python3 make_music.py all phonk|trap [reel ...]  -> the Reels in that style (default: all)
"""
import os, sys, subprocess, json, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from make_sound import ping, coach_ping, tick, thud, alarm, whoosh

SR, FPS = 48000, 30
STEP = SR * 60 // 120 // 4          # one 16th at 120 BPM = 6000 samples
BAR = STEP * 16                     # 2 s = 60 frames
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = '/tmp/claude-0/s/621660594336/scratchpad/music'
os.makedirs(SCR, exist_ok=True)
rng = np.random.default_rng(2013)


# ---------- helpers ----------
def _f(kind, fc, order=2):
    return butter(order, fc, kind, fs=SR, output='sos')


def lp(x, fc, o=2): return sosfilt(_f('low', fc, o), x)
def hp(x, fc, o=2): return sosfilt(_f('high', fc, o), x)
def bp(x, lo, hi, o=2): return sosfilt(_f('band', [lo, min(hi, SR / 2 - 100)], o), x)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def ts(n): return np.arange(n) / SR


def ad(n, a, d):
    x = ts(n)
    return np.clip(x / a, 0, 1) * np.exp(-x / d)


# ---------- instruments ----------
def kick():
    n = int(.4 * SR); x = ts(n)
    f = 46 + 150 * np.exp(-x / .032)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / .2)
    click = hp(rng.standard_normal(n), 2500) * np.exp(-x / .004) * .5
    return np.tanh(2.4 * (body + click)) * .95


def bass808(m, dur, glide=None):
    n = int(dur * SR); x = ts(n)
    f0 = hz(m)
    f = f0 * (1 + .5 * np.exp(-x / .012))
    if glide is not None:
        g = np.clip((x - dur * .55) / (dur * .35), 0, 1)
        f = f * (hz(glide) / f0) ** (g * g * (3 - 2 * g))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    s = np.tanh(3.2 * s) / np.tanh(3.2)            # harmonics so phones can hear it
    s = lp(s, 1100)
    amp = np.clip(x / .003, 0, 1) * np.exp(-x / max(.35, dur * .9))
    rel = min(n, int(.02 * SR))
    amp[-rel:] *= np.linspace(1, 0, rel)
    return s * amp


def clap():
    n = int(.4 * SR); x = ts(n)
    e = np.zeros(n)
    for i, d in enumerate((0, .010, .021, .033)):
        k = int(d * SR)
        e[k:] += ad(n - k, .0005, .005 if i < 3 else .11)
    c = bp(rng.standard_normal(n), 900, 6000) * e
    body = np.sin(2 * np.pi * 185 * x) * np.exp(-x / .03) * .45
    return np.tanh(1.6 * (c + body))


HAT_F = (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)


def hat(open_=False):
    n = int((.3 if open_ else .07) * SR); x = ts(n)
    s = sum(np.sign(np.sin(2 * np.pi * f * 1.7 * x)) for f in HAT_F) / 6
    s = hp(s + .4 * rng.standard_normal(n), 7000, 4)
    return s * ad(n, .0005, .09 if open_ else .016)


def cowbell(m, dur=.3):
    n = int(dur * SR); x = ts(n)
    f = hz(m)
    s = .55 * np.sign(np.sin(2 * np.pi * f * x)) + .55 * np.sign(np.sin(2 * np.pi * f * 1.4836 * x))
    s = bp(s, f * .9, f * 5)
    s = np.tanh(1.8 * s)
    return s * np.clip(x / .001, 0, 1) * (.65 * np.exp(-x / .025) + .35 * np.exp(-x / .16))


def bell(m, dur=1.4):
    n = int(dur * SR); x = ts(n)
    f = hz(m)
    idx = 2.2 * np.exp(-x / .22)
    s = np.sin(2 * np.pi * f * x + idx * np.sin(2 * np.pi * f * 3.5 * x))
    s += .25 * np.sin(2 * np.pi * f * 2 * x) * np.exp(-x / .3)
    return s * ad(n, .002, .7)


def pad(ms, dur):
    n = int(dur * SR); x = ts(n)
    out = np.zeros((2, n))
    for m in ms:
        for ch, det in ((0, -.09), (1, .09)):
            f = hz(m) * 2 ** (det / 12)
            out[ch] += 2 * ((x * f + ch * .3) % 1) - 1
    env = np.clip(x / .35, 0, 1) * np.clip((dur - x) / .3, 0, 1)
    return np.vstack([lp(out[0], 1300), lp(out[1], 1300)]) * env / len(ms)


def crash():
    n = int(2.2 * SR)
    s = hp(rng.standard_normal((2, n)), 4000)
    return s * ad(n, .001, .6)


def reverb_ir(sec=1.1):
    n = int(sec * SR)
    ir = rng.standard_normal((2, n)) * np.exp(-ts(n) / (sec / 5))
    return np.vstack([lp(ir[0], 6000), lp(ir[1], 6000)]) * .04


IR = reverb_ir()

# ---------- patterns (4-bar loop: Am | F | Am | E) ----------
ROOTS = (33, 29, 33, 28)                      # A1 F1 A1 E1
STYLES = {
    'phonk': dict(
        kick=[(0, 6, 10), (0, 6, 10), (0, 6, 10), (0, 6, 10, 14)],
        b808=[[(0, 6), (6, 4), (10, 6)]] * 3 + [[(0, 6), (6, 4), (10, 4), (14, 2)]],
        clap=(4, 12),
        hats=[range(0, 16, 2), list(range(0, 12, 2)) + [12, 13, 14, 15], range(0, 16, 2),
              list(range(0, 8, 2)) + list(range(8, 16))],
        lead=[{0: 69, 3: 69, 6: 72, 8: 71, 11: 69, 14: 76},
              {0: 65, 3: 65, 6: 69, 8: 67, 11: 65, 14: 72},
              {0: 69, 3: 69, 6: 72, 8: 71, 11: 69, 14: 76},
              {0: 68, 3: 68, 6: 71, 8: 69, 11: 68, 14: 76}],
        lead_fn=lambda m: cowbell(m), lead_gain=.34, pad=False, last_note=81),
    'trap': dict(
        kick=[(0, 10), (0, 10), (0, 10), (0, 7, 10)],
        b808=[[(0, 10), (10, 6)]] * 3 + [[(0, 7), (7, 3), (10, 6, 33 + 12)]],
        clap=(4, 12),
        hats=[range(0, 16, 2), list(range(0, 12, 2)) + ['t12', 't13.33', 't14.67'],
              range(0, 16, 2), list(range(0, 8, 2)) + ['t8', 't8.67', 't9.33', 't10', 't10.67',
                                                       't11.33', 12, 13, 14, 15]],
        lead=[{0: 76, 4: 72, 6: 71, 8: 69, 12: 71},
              {0: 72, 4: 69, 6: 67, 8: 65, 12: 67},
              {0: 76, 4: 72, 6: 71, 8: 69, 12: 71},
              {0: 76, 4: 71, 6: 68, 8: 64, 12: 68}],
        lead_fn=lambda m: bell(m), lead_gain=.3, pad=True, last_note=81),
}
CHORDS = ((57, 60, 64), (53, 57, 60), (57, 60, 64), (56, 59, 64))


def render_bed(style, n, drop, end, gap=True, mutes=()):
    """drop/end in frames. A bar starts exactly on the drop; the loop's first bar (Am) lands there."""
    P = STYLES[style]
    st = {k: np.zeros((2, n + 3 * SR)) for k in ('kick', 'bass', 'clap', 'hats', 'lead', 'pad')}
    d0, e0 = SR * drop // FPS, SR * end // FPS
    first = -((d0 // BAR) + 1)
    kicks = []

    def put(k, pos, s, g=1., pan=0.):
        if pos < 0 or pos >= e0:
            return
        s = np.atleast_2d(s)
        if s.shape[0] == 1:
            s = np.vstack([s[0] * (1 - max(0, pan)), s[0] * (1 + min(0, pan))])
        j = min(st[k].shape[1], pos + s.shape[1])
        st[k][:, pos:j] += g * s[:, :j - pos]

    bar = first
    while d0 + bar * BAR < e0:
        b0, li = d0 + bar * BAR, bar % 4
        for s in P['kick'][li]:
            put('kick', b0 + s * STEP, kick()); kicks.append(b0 + s * STEP)
        for ev in P['b808'][li]:
            s, ln = ev[0], ev[1]
            put('bass', b0 + s * STEP, bass808(ROOTS[li], ln * STEP / SR, ev[2] if len(ev) > 2 else None))
        for s in P['clap']:
            put('clap', b0 + s * STEP, clap())
        for i, s in enumerate(P['hats'][li]):
            pos = b0 + int(float(str(s).lstrip('t')) * STEP)
            put('hats', pos, hat(), .8 if str(s).startswith('t') else 1., pan=.25 if i % 2 else -.25)
        for s, m in P['lead'][li].items():
            put('lead', b0 + s * STEP, P['lead_fn'](m))
        if P['pad']:
            put('pad', b0, pad(CHORDS[li], BAR / SR + .2))
        bar += 1

    # sidechain: bass, pad and lead dip under every kick
    duck = np.ones(st['bass'].shape[1])
    for k in kicks:
        if 0 <= k < len(duck):
            seg = 1 - .45 * np.exp(-ts(min(int(.25 * SR), len(duck) - k)) / .07)
            duck[k:k + len(seg)] = np.minimum(duck[k:k + len(seg)], seg)
    for k in ('bass', 'pad', 'lead'):
        st[k] *= duck

    lead = st['lead']
    lead = lead + np.vstack([np.roll(lead[1], int(.011 * SR)) * .5, np.roll(lead[0], int(.007 * SR)) * .5])
    wet = np.vstack([fftconvolve(lead[0] * .5 + st['clap'][0] * .3, IR[0])[:lead.shape[1]],
                     fftconvolve(lead[1] * .5 + st['clap'][1] * .3, IR[1])[:lead.shape[1]]])
    lead_lp = np.vstack([lp(lead[0], 900), lp(lead[1], 900)])

    N = lead.shape[1]
    sec = np.zeros(N, int)                       # 0 intro, 1 main
    sec[d0:] = 1
    g_intro = {'kick': 0, 'bass': 0, 'clap': 0, 'hats': .45, 'pad': .7}
    mix = np.zeros((2, N))
    gains = {'kick': .9, 'bass': .8, 'clap': .5, 'hats': .2, 'pad': .2}
    for k, g in gains.items():
        mix += st[k] * g * np.where(sec == 1, 1., g_intro[k])
    mix += np.where(sec == 1, lead, lead_lp * 1.4) * P['lead_gain']
    mix += wet * .9

    # one beat of silence before the drop, and any muted stretch
    def cut(a, b, fade=.012):
        a, b = max(0, a), min(N, b)
        if b <= a:
            return
        f = int(fade * SR)
        mix[:, a:b] = 0
        mix[:, max(0, a - f):a] *= np.linspace(1, 0, a - max(0, a - f))
        mix[:, b:b + f] *= np.linspace(0, 1, len(range(b, min(N, b + f))))
    if gap:
        cut(d0 - STEP * 4, d0)
    for a, b in mutes:
        cut(SR * a // FPS, SR * b // FPS)
    cut(e0, N, fade=.02)

    # sign-off hit: kick + long 808 + crash + the last lead note ringing out
    hit = np.zeros((2, int(2.6 * SR)))
    k_ = kick(); hit[:, :len(k_)] += .9 * k_
    b_ = bass808(33, 2.4); hit[:, :len(b_)] += .85 * b_
    c_ = crash(); hit[:, :c_.shape[1]] += .12 * c_
    l_ = P['lead_fn'](P['last_note']) * P['lead_gain']
    lw = np.vstack([fftconvolve(l_, IR[0]), fftconvolve(l_, IR[1])])[:, :hit.shape[1]]
    hit[:, :lw.shape[1]] += lw * 2.5
    hit[:, :len(l_)] += l_
    j = min(N, e0 + hit.shape[1])
    mix[:, e0:j] += hit[:, :j - e0]
    return mix[:, :n]


# ---------- the three Reels ----------
class Mix:
    def __init__(self, frames):
        self.n = SR * frames // FPS
        self.a = np.zeros((2, self.n + SR))

    def add(self, frame, snd, gain=1.):
        i = int(SR * frame / FPS)
        j = min(self.a.shape[1], i + len(snd))
        self.a[:, i:j] += gain * snd[:j - i]

    def typing(self, a, b):
        for f in range(a, b, 3):
            if rng.random() < .8:
                self.add(f + rng.random(), tick(.18))

    def write(self, path):
        a = self.a[:, :self.n]
        f = int(SR * .25)
        a[:, -f:] *= np.linspace(1, 0, f)
        a = np.tanh(1.3 * a / np.abs(a).max()) / np.tanh(1.3) * .89
        pcm = (a.T * 32767).astype(np.int16)
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(pcm.tobytes())


MUSIC = .62    # music under the pings


def boys(style):
    M = Mix(408)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=150, end=330)
    for f in (15, 45, 75, 105):
        M.add(f, ping(1175, .3, .4))
    M.typing(120, 150)
    for f in (150, 180, 210):
        M.add(f, coach_ping(.6))
    for i, f in enumerate((240, 255, 270, 285)):
        M.add(f, ping(1175 + i * 110, .25, .4))
    return M


def alarm_reel(style):
    M = Mix(348)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=180, end=270, gap=False, mutes=[(120, 180)])
    for f in (30, 60):
        M.add(f, ping(1320, .35, .45))
    M.add(90, coach_ping(.6))
    M.add(120, tick(.5))
    M.add(120, alarm(2.0))
    M.add(180, thud(.8))
    M.add(182, whoosh(.9, .35))
    return M


def light_day(style):
    M = Mix(363)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=210, end=285)
    M.add(30, whoosh(.25, .25, down=False))
    M.add(30, ping(1568, .2, .3))
    M.typing(45, 75)
    M.add(75, coach_ping(.6))
    M.add(105, ping(1568, .2, .3))
    M.typing(120, 150)
    M.add(150, coach_ping(.6))
    M.typing(180, 195)
    M.add(225, thud(.6))
    return M


def clank(vol=.6):
    """Plates slamming onto the sleeve: a thud plus a short metal ring."""
    n = int(.9 * SR); x = ts(n)
    ring = sum(a * np.sin(2 * np.pi * f * x) * np.exp(-x / d)
               for f, a, d in ((410, 1., .22), (1130, .6, .12), (1870, .45, .08), (2690, .3, .05)))
    hitn = hp(rng.standard_normal(n), 1500) * np.exp(-x / .01) * .6
    out = .45 * ring + hitn
    th = thud(.9)
    out[:len(th)] += th
    return vol * out


def barbell(style):
    M = Mix(408)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=150, end=330, mutes=[(225, 270)])
    for f, v in ((30, .55), (90, .6), (150, .7), (210, .85)):
        M.add(f, clank(v))                      # plates land on the downbeat
    for f in (45, 105, 165):
        M.add(f, coach_ping(.45))
    M.add(225, thud(.9))                        # DROP THE WEIGHT. - beat cuts out
    for f, v in ((232, .4), (237, .35), (242, .3)):
        M.add(f, whoosh(.45, v))
    for f, v in ((250, .35), (255, .3), (260, .25)):
        M.add(f, clank(v))                      # plates hit the floor
    M.add(270, thud(.8))                        # LIFT IT F**KN PROPERLY. - beat back in
    return M


def error_buzz(vol=.45):
    """Two short low blasts: the system failing."""
    out = np.zeros(int(.4 * SR))
    for st in (0, .2):
        n = int(.14 * SR); x = ts(n)
        b = (np.sign(np.sin(2 * np.pi * 98 * x)) + .5 * np.sign(np.sin(2 * np.pi * 147 * x))) * np.clip(x / .004, 0, 1)
        b[-int(.01 * SR):] *= np.linspace(1, 0, int(.01 * SR))
        i = int(st * SR)
        out[i:i + n] += lp(b, 1800)
    return vol * out


def system(style):
    M = Mix(363)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=210, end=285, mutes=[(90, 120)])
    for f in (15, 37, 59, 81):
        M.add(f, tick(.35))                     # loading crawls
    M.add(90, error_buzz())                     # MOTIVATION NOT FOUND - music dies
    M.add(90, thud(.6))
    M.add(120, whoosh(.5, .3, down=False))      # installing DISCIPLINE
    M.typing(120, 165)
    for f, hzv in ((165, 659), (180, 880), (195, 1047)):
        M.add(f, ping(hzv, .35, .5))            # DISCIPLINE / STRENGTH / FAITH
    M.add(210, thud(.8))                        # YOU AGAINST YOU. - drop
    M.add(210, coach_ping(.45))
    M.add(240, thud(.7))                        # RIP IT, BIG DOG.
    return M


def fit_check(style):
    M = Mix(378)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=150, end=300)
    for f in (20, 30, 105, 210):
        M.add(f, whoosh(.2, .2, down=False))     # you send
        M.add(f, ping(1568, .2, .3))
    for a, b in ((45, 75), (120, 150), (222, 240)):
        M.typing(a, b)
    for f in (75, 150, 165, 180):
        M.add(f, coach_ping(.5))
    M.add(240, coach_ping(.55))                  # Get it, big dog.
    M.add(240, thud(.7))
    return M


# ---------- private Reels (from his own garage photos; never committed) ----------
def face_reveal(style):
    M = Mix(378)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=120, end=300)
    M.add(0, whoosh(.3, .25, down=False))
    for f, hzv in ((60, 880), (75, 880), (90, 1319)):
        M.add(f, ping(hzv, .3, .5))              # 3, 2, 1
    M.add(120, thud(.95))                        # the reveal lands on the drop
    M.add(120, whoosh(.6, .4))
    for f in (150, 195, 240):
        M.add(f, coach_ping(.5))
    M.add(240, thud(.6))                         # GET IT, BIG DOG.
    return M


def again(style):
    from make_private_reels import ag_state
    M = Mix(378)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=180, end=300, gap=False, mutes=[(150, 180)])
    prev = None
    for f in range(300):
        st = ag_state(f)[0]
        if prev is not None and st != prev:
            if st == 'down':
                M.add(f, clank(.45 if f < 180 else .3))   # the stack lands
            else:
                M.add(f, whoosh(.18, .15, down=False))
        prev = st
    M.add(0, coach_ping(.45))
    M.add(150, thud(.9))                         # DID I SAY ONE MORE? - beat stops dead
    M.add(180, thud(.9))                         # ANOTHER REP. - drop
    M.add(225, coach_ping(.5))
    M.add(270, thud(.7))
    return M


def dress_code(style):
    M = Mix(363)
    M.a[:, :] += MUSIC * render_bed(style, M.a.shape[1], drop=180, end=285)
    M.add(4, thud(.5))                           # DRESS CODE.
    M.add(60, whoosh(.35, .35))                  # punch in on the print
    M.add(60, thud(.6))
    M.add(122, thud(.6))                         # SECURITY ON THE DOOR.
    M.add(180, thud(.95))                        # HELD DOWN? - drop
    M.add(180, coach_ping(.5))
    M.add(225, ping(1319, .3, .45))              # YOU'RE IN.
    return M


PRIVATE = {'face_reveal': face_reveal, 'again': again, 'dress_code': dress_code}
PRIV_DIR = os.path.join(os.path.dirname(HERE), 'private')

REELS = {'the_boys': boys, '5am_alarm': alarm_reel, 'light_day': light_day, 'barbell': barbell,
         'system': system, 'fit_check': fit_check}


def mux(wav, name, dst, src=None):
    src = src or os.path.join(HERE, f'DSGym_Reel_{name}.mp4')
    m = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json',
                        '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex('{'):])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-i', wav, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest',
                    '-movflags', '+faststart', dst], check=True)
    print(dst)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'sample'
    if mode == 'sample':
        for i, style in enumerate(('phonk', 'trap')):
            wav = f'{SCR}/boys_{style}.wav'
            boys(style).write(wav)
            mux(wav, 'the_boys', os.path.join(HERE, f'DSGym_music_{"AB"[i]}_{style}.mp4'))
    elif mode == 'private':
        style = sys.argv[2]
        for name in sys.argv[3:] or list(PRIVATE):
            wav = f'{SCR}/private_{name}_{style}.wav'
            PRIVATE[name](style).write(wav)
            mux(wav, name, os.path.join(PRIV_DIR, f'DSGym_Private_{name}_sound.mp4'),
                src=os.path.join(PRIV_DIR, f'DSGym_Private_{name}.mp4'))
    else:
        style = sys.argv[2]
        only = sys.argv[3:] or list(REELS)
        for name, fn in ((k, REELS[k]) for k in only):
            wav = f'{SCR}/{name}_{style}.wav'
            fn(style).write(wav)
            mux(wav, name, os.path.join(HERE, f'DSGym_Reel_{name}_sound.mp4'))
