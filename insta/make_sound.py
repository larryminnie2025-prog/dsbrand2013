"""Self-made sound beds for the DS Gym Reels (no samples, no licensed music).
Every sound is synthesised here, so it uploads as "original sound" with no copyright risk.
Run: python3 make_sound.py   -> writes DSGym_Reel_*_sound.mp4 next to the silent files."""
import os, subprocess, wave
import numpy as np

SR, FPS = 48000, 30
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(2013)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def env(n, attack=0.004, decay=0.2):
    x = np.arange(n) / SR
    a = np.clip(x / attack, 0, 1)
    return a * np.exp(-x / decay)


def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode='same')


def ping(f=1320, dur=0.35, vol=0.5):
    x = t(dur)
    s = np.sin(2 * np.pi * f * x) + 0.45 * np.sin(2 * np.pi * f * 1.5 * x) + 0.2 * np.sin(2 * np.pi * f * 2 * x)
    return vol * s * env(len(x), 0.002, 0.09)


def coach_ping(vol=0.6):
    # deeper two-note ping for the coach
    a = ping(784, 0.18, vol)
    b = ping(1047, 0.35, vol)
    out = np.zeros(len(a) // 2 + len(b))
    out[:len(a)] += a
    out[len(a) // 2:] += b
    return out


def tick(vol=0.25):
    n = int(SR * 0.018)
    return vol * lowpass(rng.standard_normal(n), 6) * env(n, 0.001, 0.006)


def kick(vol=0.55):
    x = t(0.22)
    f = 50 + 90 * np.exp(-x / 0.03)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return vol * np.sin(ph) * env(len(x), 0.002, 0.08)


def hat(vol=0.12):
    n = int(SR * 0.05)
    nz = rng.standard_normal(n)
    nz = nz - lowpass(nz, 4)
    return vol * nz * env(n, 0.001, 0.012)


def thud(vol=0.95):
    x = t(0.6)
    f = 42 + 110 * np.exp(-x / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * env(len(x), 0.001, 0.18)
    n = int(SR * 0.03)
    click = np.zeros(len(x))
    click[:n] = lowpass(rng.standard_normal(n), 3) * env(n, 0.0005, 0.006)
    return vol * (body + 0.5 * click)


def alarm(dur, vol=0.35):
    x = t(dur)
    tone = np.sign(np.sin(2 * np.pi * 988 * x)) * 0.6 + np.sin(2 * np.pi * 1976 * x) * 0.3
    gate = ((x % 0.5) < 0.09) | (((x % 0.5) > 0.14) & ((x % 0.5) < 0.23))
    g = lowpass(gate.astype(float), 96)
    return vol * lowpass(tone, 3) * g


def whoosh(dur=0.7, vol=0.35, down=True):
    n = int(SR * dur)
    nz = rng.standard_normal(n)
    shape = np.sin(np.linspace(0, np.pi, n)) ** 2
    k = np.linspace(4, 40, n).astype(int) if down else np.linspace(40, 4, n).astype(int)
    out = np.zeros(n)
    blk = 1200
    for i in range(0, n, blk):
        seg = nz[max(0, i - 64):i + blk + 64]
        lp = lowpass(seg, int(k[i]))
        out[i:i + blk] = lp[(i - max(0, i - 64)):(i - max(0, i - 64)) + len(out[i:i + blk])]
    return vol * 3 * out * shape


def signoff_hit():
    x = t(2.4)
    pad = (np.sin(2 * np.pi * 55 * x) + 0.5 * np.sin(2 * np.pi * 82.4 * x)) * np.exp(-x / 0.9) * 0.35
    out = pad.copy()
    th = thud(0.9)
    out[:len(th)] += th
    return out


class Track:
    def __init__(self, frames):
        self.a = np.zeros(int(SR * frames / FPS) + SR)
        self.n = int(SR * frames / FPS)

    def add(self, frame, snd, gain=1.0):
        i = int(SR * frame / FPS)
        j = min(len(self.a), i + len(snd))
        self.a[i:j] += gain * snd[:j - i]

    def beat(self, start, end, vol=1.0):
        # 120 BPM: kick every 15 frames, hat on the off-beat
        for f in range(start, end, 15):
            self.add(f, kick(0.4 * vol))
            self.add(f + 7.5, hat(0.08 * vol))

    def typing(self, start, end):
        for f in range(start, end, 3):
            if rng.random() < 0.8:
                self.add(f + rng.random(), tick(0.18))

    def write(self, path):
        a = self.a[:self.n]
        fade = int(SR * 0.25)
        a[-fade:] *= np.linspace(1, 0, fade)
        a = a / max(1e-9, np.abs(a).max()) * 0.89  # about -1 dBFS peak
        pcm = (a * 32767).astype(np.int16)
        with wave.open(path, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())


def alarm_track():
    T = Track(348)
    T.beat(0, 270, 0.7)
    for f in (30, 60):
        T.add(f, ping(1320, 0.35, 0.45))
    T.add(90, coach_ping(0.6))
    T.add(120, tick(0.5))
    T.add(120, alarm(2.0), 1.0)          # alarm rings 120-180
    T.add(180, thud())                   # NO.
    T.add(182, whoosh(0.9, 0.4))         # snooze falls away
    T.add(225, thud(0.8))                # YOUR 5AM ALARM.
    T.add(270, signoff_hit())
    return T


def boys_track():
    T = Track(408)
    T.beat(0, 330, 0.7)
    for f in (15, 45, 75, 105):
        T.add(f, ping(1175, 0.3, 0.4))
    T.typing(120, 150)
    T.add(150, coach_ping(0.6))
    T.add(180, coach_ping(0.6))
    T.add(210, coach_ping(0.6))
    T.add(210, thud(0.6))
    for i, f in enumerate((240, 255, 270, 285)):
        T.add(f, ping(1175 + i * 110, 0.25, 0.4))
    T.add(330, signoff_hit())
    return T


def fight_track():
    T = Track(363)
    T.beat(0, 285, 0.7)
    T.add(30, whoosh(0.25, 0.25, down=False))
    T.add(30, ping(1568, 0.2, 0.3))      # sent
    T.typing(45, 75)
    T.add(75, coach_ping(0.6))
    T.add(105, ping(1568, 0.2, 0.3))
    T.typing(120, 150)
    T.add(150, coach_ping(0.6))
    T.typing(180, 210)
    T.add(210, thud())                    # DO WHAT I
    T.add(225, thud())                    # F**KN SAY, LAD.
    T.add(285, signoff_hit())
    return T


TRACKS = {'5am_alarm': alarm_track, 'the_boys': boys_track, 'light_day': fight_track}

if __name__ == '__main__':
    for name, fn in TRACKS.items():
        wav = f'/tmp/claude-0/s/621660594336/scratchpad/{name}.wav'
        fn().write(wav)
        src = os.path.join(OUT, f'DSGym_Reel_{name}.mp4')
        dst = os.path.join(OUT, f'DSGym_Reel_{name}_sound.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-i', wav, '-map', '0:v', '-map', '1:a',
                        '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest',
                        '-movflags', '+faststart', dst], check=True)
        print(dst)
