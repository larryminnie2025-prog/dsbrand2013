"""Feed preview: the three scheduled TikToks as they will look in the For You feed.

Builds a UI overlay (handle, caption, sound line, side buttons) on top of each
sound Reel, puts a short title card before each one, and joins them into one
preview video with sound. Also writes a 3-up still of the same thing.

Preview only: this is never posted.
"""
import os, subprocess, json
from PIL import Image, ImageDraw, ImageFilter
from make_insta import anton, cinzel, inter, spaced, center, crown_cross, wrap

HERE = os.path.dirname(os.path.abspath(__file__))
S = '/tmp/claude-0/s/621660594336/scratchpad/feed_preview'
os.makedirs(S, exist_ok=True)
W, H = 1080, 1920
BLACK, WHITE, PINK, GREY = (8, 7, 9), (242, 239, 234), (255, 51, 133), (150, 146, 150)
HANDLE = 'dsbrand2013'

POSTS = [
    dict(file='DSGym_Reel_the_boys_sound.mp4', still=300, n='POST 1 OF 3', when='TONIGHT · 6PM',
         what='The Boys group chat', day='Tue 6pm',
         caption='The group chat an hour before session. Garage gym banter, Melbourne. '
                 '#gymtok #gymhumor #garagegym #melbourne'),
    dict(file='DSGym_Reel_5am_alarm_sound.mp4', still=200, n='POST 2 OF 3', when='THURSDAY · 6PM',
         what='Your 5am alarm', day='Thu 6pm',
         caption='Your 5am alarm when the Garage Coach runs it. '
                 '#gymtok #5amclub #gymmotivation #garagegym'),
    dict(file='DSGym_Reel_light_day_sound.mp4', still=250, n='POST 3 OF 3', when='SATURDAY · 10AM',
         what='Asked the coach for a light day', day='Sat 10am',
         caption='Asked the coach for a light day. Big mistake. '
                 '#gymtok #gymhumor #legday #garagegym'),
]


def shadow_layer(draw_fn):
    """Draw white UI with a soft dark shadow so it reads on any frame."""
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sh), (0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    fg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(fg), None)
    return Image.alpha_composite(sh, fg)


def heart(d, cx, cy, r, col):
    d.ellipse((cx - r, cy - r * .7, cx, cy + r * .3), fill=col)
    d.ellipse((cx, cy - r * .7, cx + r, cy + r * .3), fill=col)
    d.polygon([(cx - r * .97, cy - r * .05), (cx + r * .97, cy - r * .05), (cx, cy + r * 1.0)], fill=col)


def bubble(d, cx, cy, r, col):
    d.ellipse((cx - r, cy - r * .85, cx + r, cy + r * .75), fill=col)
    d.polygon([(cx + r * .2, cy + r * .5), (cx + r * .75, cy + r * 1.05), (cx + r * .7, cy + r * .2)], fill=col)


def bookmark(d, cx, cy, r, col):
    w = r * .75
    d.polygon([(cx - w, cy - r), (cx + w, cy - r), (cx + w, cy + r), (cx, cy + r * .45), (cx - w, cy + r)], fill=col)


def share(d, cx, cy, r, col):
    d.polygon([(cx + r, cy - r * .1), (cx + r * .05, cy - r * .95), (cx + r * .05, cy - r * .45),
               (cx - r * .3, cy - r * .4), (cx - r, cy + r * .2), (cx - r, cy + r * .9),
               (cx - r * .55, cy + r * .25), (cx + r * .05, cy + r * .2), (cx + r * .05, cy + r * .75)], fill=col)


def note(d, x, y, col):
    d.ellipse((x, y + 20, x + 16, y + 32), fill=col)
    d.rectangle((x + 12, y, x + 16, y + 26), fill=col)
    d.polygon([(x + 16, y), (x + 28, y + 6), (x + 28, y + 12), (x + 16, y + 6)], fill=col)


def overlay(post):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # soft dark fade behind the caption, like the app
    g = Image.new('L', (1, H), 0)
    for y in range(H):
        g.putpixel((0, y), 0 if y < 1450 else int(min(1, (y - 1450) / 470) ** 1.4 * 185))
    fade = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    fade.putalpha(g.resize((W, H)))
    im = Image.alpha_composite(im, fade)

    cap_font = inter(36, 'Regular')
    probe = ImageDraw.Draw(im)
    lines = wrap(probe, post['caption'], cap_font, 820)

    def ui(d, sh):
        c = sh or WHITE
        c2 = sh or (225, 222, 218)
        # top tabs
        f = inter(36, 'SemiBold')
        d.text((370, 92), 'Following', font=f, fill=sh or (200, 196, 200), anchor='mm')
        d.text((660, 92), 'For You', font=f, fill=c, anchor='mm')
        if not sh:
            d.rounded_rectangle((630, 124, 690, 130), 3, fill=WHITE)
        # right column
        x = 990
        d.ellipse((x - 52, 960 - 52, x + 52, 960 + 52), fill=sh or WHITE)
        heart(d, x, 1160, 40, c)
        bubble(d, x, 1305, 38, c)
        bookmark(d, x, 1450, 32, c)
        share(d, x, 1585, 38, c)
        # handle, caption, sound
        d.text((40, 1612), '@' + HANDLE, font=inter(40, 'Bold'), fill=c)
        y = 1672
        for ln in lines:
            d.text((40, y), ln, font=cap_font, fill=c2)
            y += 46
        note(d, 42, y + 22, c)
        d.text((86, y + 18), 'original sound - ' + HANDLE, font=inter(34, 'Medium'), fill=c)
        # spinning sound disc
        d.ellipse((x - 42, 1780 - 42, x + 42, 1780 + 42), fill=sh or (40, 38, 42))

    im = Image.alpha_composite(im, shadow_layer(ui))
    d = ImageDraw.Draw(im)
    x = 990
    d.ellipse((x - 47, 960 - 47, x + 47, 960 + 47), fill=BLACK)
    crown_cross(d, x, 960 - 30, 26, PINK)
    d.ellipse((x - 20, 1010 - 20, x + 20, 1010 + 20), fill=PINK)
    d.rectangle((x - 11, 1008, x + 11, 1012), fill=WHITE)
    d.rectangle((x - 2, 999, x + 2, 1021), fill=WHITE)
    d.ellipse((x - 26, 1780 - 26, x + 26, 1780 + 26), fill=BLACK)
    crown_cross(d, x, 1780 - 17, 14, PINK)
    return im


def title_card(post):
    im = Image.new('RGB', (W, H), BLACK)
    d = ImageDraw.Draw(im)
    spaced(d, 760, post['n'], cinzel(34), PINK, 10)
    center(d, 830, post['when'], anton(120), WHITE)
    center(d, 1000, post['what'], inter(44, 'Medium'), GREY)
    spaced(d, 1500, 'PREVIEW · NOT LIVE YET', cinzel(24), GREY, 8)
    return im


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    rate = json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate',
         '-of', 'json', os.path.join(HERE, POSTS[0]['file'])]))['streams'][0]['sample_rate']
    ins, parts, stills = [], [], []
    for i, p in enumerate(POSTS):
        ov, tc = f'{S}/ov{i}.png', f'{S}/tc{i}.png'
        overlay(p).save(ov)
        title_card(p).save(tc)
        ins += ['-loop', '1', '-framerate', '30', '-t', '1.2', '-i', tc,
                '-f', 'lavfi', '-t', '1.2', '-i', f'anullsrc=r={rate}:cl=stereo',
                '-i', os.path.join(HERE, p['file']), '-i', ov]
        b = i * 4
        parts.append(f'[{b}:v]format=yuv420p,setsar=1[t{i}];'
                     f'[{b + 2}:v][{b + 3}:v]overlay=0:0,format=yuv420p,setsar=1[r{i}];')
        # still frame for the 3-up
        fr = f'{S}/fr{i}.png'
        run(['ffmpeg', '-y', '-i', os.path.join(HERE, p['file']), '-vf', f'select=eq(n\\,{p["still"]})',
             '-frames:v', '1', fr])
        stills.append(Image.alpha_composite(Image.open(fr).convert('RGBA'), Image.open(ov)).convert('RGB'))
    chain = ''.join(f'[t{i}][{i * 4 + 1}:a][r{i}][{i * 4 + 2}:a]' for i in range(3))
    fc = ''.join(parts) + chain + 'concat=n=6:v=1:a=1[v][a]'
    tmp, out = f'{S}/preview_tmp.mp4', os.path.join(HERE, 'DSGym_TikTok_feed_preview.mp4')
    run(['ffmpeg', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
         '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', '30',
         '-c:a', 'aac', '-b:a', '192k', tmp])
    run(['ffmpeg', '-y', '-i', tmp, '-c', 'copy', '-bsf:v',
         'h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1',
         '-movflags', '+faststart', out])

    # 3-up still
    tw, th, gap, top = 540, 960, 40, 40
    sheet = Image.new('RGB', (3 * tw + 4 * gap, top + th + 110), (18, 17, 20))
    d = ImageDraw.Draw(sheet)
    for i, (p, st) in enumerate(zip(POSTS, stills)):
        x = gap + i * (tw + gap)
        sheet.paste(st.resize((tw, th), Image.LANCZOS), (x, top))
        d.text((x + tw / 2, top + th + 55), f"{p['day']}  ·  Post {i + 1}", font=inter(34, 'SemiBold'),
               fill=PINK, anchor='mm')
    sheet.save(os.path.join(HERE, 'DSGym_TikTok_week1_preview.jpg'), quality=92)
    print(out)


if __name__ == '__main__':
    main()
