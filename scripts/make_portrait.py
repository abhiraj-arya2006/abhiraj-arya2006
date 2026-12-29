"""Photo -> animated portrait of contribution squares (SVG for GitHub, GIF for anywhere else).
Usage: python make_portrait.py photo.jpg out_dir [debug_dir]
Crop and cut-out coordinates are tuned for the 1500x2000 mountain photo."""
import random, sys
import cv2, numpy as np
from PIL import Image, ImageDraw

N, STEP, SQ, PAD = 76, 8, 6.6, 14         # grid, pitch, square size, margin
X0, Y0, SIDE = 706, 966, 252             # head-and-shoulders crop in the photo
CYCLE, SPREAD, BUCKETS = 10.0, 2.6, 40   # seconds per loop, build time, delay steps
W = N * STEP + 2 * PAD - 1
THEMES = {
    "dark": dict(bg="#0d0709", empty="#1c0d10", flash="#ffb3a8",
                 ramp=["#430b10", "#7a1219", "#b81c23", "#ee4040", "#ff9a8c"]),
    "light": dict(bg="#fff6f4", empty="#fbe6e2", flash="#ff3b30",
                  ramp=["#45080d", "#86121a", "#c4262b", "#ea655f", "#f5a79f"]),
}

LEVELS = 10
def ramp(stops):
    v = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in stops], float)
    x = np.linspace(0, len(stops) - 1, LEVELS)
    return ["#%02x%02x%02x" % tuple(int(np.interp(a, range(len(stops)), v[:, k])) for k in range(3)) for a in x]
for _t in THEMES.values(): _t["pal"] = ramp(_t["ramp"])

def cut_out(img):
    """GrabCut the person from a wider crop; returns a 0..1 mask of the full photo."""
    x, y, w, h = 600, 920, 540, 520
    roi = img[y:y+h, x:x+w]
    m = np.full((h, w), cv2.GC_BGD, np.uint8)
    poly = lambda pts, v: cv2.fillPoly(m, [np.array(pts) - (x, y)], v)
    poly([(738,1090),(745,985),(800,962),(870,966),(925,1010),(918,1110),(905,1165),(1000,1210),
          (1075,1330),(1080,1440),(650,1440),(662,1230),(760,1165)], cv2.GC_PR_FGD)
    poly([(775,1030),(800,995),(860,995),(890,1030),(885,1100),(850,1155),(800,1150),(775,1100)], cv2.GC_FGD)
    poly([(800,1150),(870,1150),(960,1230),(1020,1330),(1020,1440),(700,1440),(705,1240)], cv2.GC_FGD)
    poly([(755,1158),(784,1158),(789,1172),(768,1186),(755,1186)], cv2.GC_BGD)
    poly([(883,1148),(905,1148),(905,1172),(893,1170),(884,1160)], cv2.GC_BGD)
    cv2.grabCut(roi, m, None, np.zeros((1,65)), np.zeros((1,65)), 8, cv2.GC_INIT_WITH_MASK)
    fg = np.isin(m, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = (lab == 1 + st[1:, 4].argmax()).astype(np.float32)
    out = np.zeros(img.shape[:2], np.float32); out[y:y+h, x:x+w] = fg
    return out

def cells(path, debug=None):
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    mask = cut_out(img)
    crop = lambda a: a[Y0:Y0+SIDE, X0:X0+SIDE]
    g = cv2.cvtColor(crop(img), cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip(g + 0.9 * (g - cv2.GaussianBlur(g, (0, 0), 4)), 0, 255)   # keep glasses, eyes, lips crisp
    mk = crop(mask)
    if debug:
        Image.fromarray((crop(img)[:, :, ::-1] * mk[..., None]).astype(np.uint8)).resize((688, 688)).save(debug + "/cut.png")
    small = cv2.resize(g * mk, (N, N), interpolation=cv2.INTER_AREA)
    cov = cv2.resize(mk, (N, N), interpolation=cv2.INTER_AREA)
    tone = small / np.maximum(cov, 1e-3)
    lev = np.interp(tone, [15, 45, 80, 120, 155, 190], [0, .18, .42, .72, .92, 1])
    jacket = np.clip((np.arange(N) * SIDE / N + Y0 - 1140) / 25, 0, 1)[:, None] * (tone > 150)
    lev = lev * (1 - .42 * jacket)               # stop the white jacket outshining the face
    rnd, out = random.Random(7), []
    for r in range(N):
        for c in range(N):
            if cov[r, c] > 0.5:
                order = 0.7 * rnd.random() + 0.3 * (1 - r / N)
                out.append((r, c, min(LEVELS - 1, int(lev[r, c] * LEVELS)), int(order * (BUCKETS - 1)), rnd.random() < .10))
    return out

def svg(cs, t):
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{W}" height="{W}" role="img" aria-label="Pixel portrait of Abhii built from contribution squares">',
         '<style>', f'.p{{animation:b {CYCLE}s linear infinite both}}.t{{animation-name:k}}']
    p += [f'.c{i}{{--c:{c};fill:{c}}}' for i, c in enumerate(t["pal"])]
    p += [f'.d{i}{{animation-delay:{i*SPREAD/BUCKETS:.2f}s}}' for i in range(BUCKETS)]
    f = t["flash"]
    a = f'0%{{opacity:0;fill:{f}}}2%{{opacity:1;fill:{f}}}6%{{opacity:1;fill:var(--c)}}'
    z = '66%{opacity:1}70%,100%{opacity:0;fill:var(--c)}'
    p += [f'@keyframes b{{{a}{z}}}', f'@keyframes k{{{a}30%{{opacity:1}}33%{{opacity:.45}}37%{{opacity:1}}50%{{opacity:1}}53%{{opacity:.5}}57%{{opacity:1}}{z}}}',
          '@media (prefers-reduced-motion:reduce){.p{animation:none}}', '</style>',
          f'<defs><pattern id="e" x="{PAD}" y="{PAD}" width="{STEP}" height="{STEP}" patternUnits="userSpaceOnUse"><rect width="{SQ}" height="{SQ}" rx="1.5" fill="{t["empty"]}"/></pattern></defs>',
          f'<rect width="{W}" height="{W}" rx="12" fill="{t["bg"]}"/><rect x="{PAD}" y="{PAD}" width="{N*STEP}" height="{N*STEP}" fill="url(#e)"/>']
    p += [f'<rect class="p{" t" if tw else ""} c{l} d{d}" x="{PAD+c*STEP}" y="{PAD+r*STEP}" width="{SQ}" height="{SQ}" rx="1.5"/>' for r, c, l, d, tw in cs]
    return "\n".join(p) + "\n</svg>\n"

def frame(cs, t, time):
    rgb = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)
    im = Image.new("RGB", (W, W), t["bg"]); d = ImageDraw.Draw(im)
    sq = lambda r, c, f: d.rectangle([PAD+c*STEP, PAD+r*STEP, PAD+c*STEP+6, PAD+r*STEP+6], fill=f)
    for r in range(N):
        for c in range(N): sq(r, c, t["empty"])
    e, fl = rgb(t["empty"]), rgb(t["flash"])
    for r, c, l, b, tw in cs:
        q = ((time - b * SPREAD / BUCKETS) % CYCLE) / CYCLE * 100
        if time < b * SPREAD / BUCKETS and q > 70: continue
        op = np.interp(q, [0, 2, 66, 70], [0, 1, 1, 0])
        if tw: op *= np.interp(q, [30, 33, 37, 50, 53, 57], [1, .45, 1, 1, .5, 1])
        if op <= 0: continue
        col = rgb(t["pal"][l]); mix = np.interp(q, [2, 6], [1, 0])
        sq(r, c, tuple(int(v) for v in e*(1-op) + (col*(1-mix) + fl*mix)*op))
    return im

if __name__ == "__main__":
    photo, out = sys.argv[1:3]; dbg = sys.argv[3] if len(sys.argv) > 3 else None
    cs = cells(photo, dbg)
    for name, t in THEMES.items():
        open(f"{out}/portrait-{name}.svg", "w", encoding="utf-8", newline="\n").write(svg(cs, t))
    fps = 12.5; fr = [frame(cs, THEMES["dark"], i / fps) for i in range(int(CYCLE * fps))]
    pal = Image.new("RGB", (W * 2, W)); pal.paste(fr[12], (0, 0)); pal.paste(fr[50], (W, 0))
    pal = pal.quantize(128)
    fr = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in fr]
    fr[0].save(f"{out}/portrait.gif", save_all=True, append_images=fr[1:], duration=80, loop=0, optimize=False)
    if dbg:
        sh = Image.new("RGB", (W * 3, W))
        for i, (n, s) in enumerate([("dark", 1.2), ("dark", 5), ("light", 5)]): sh.paste(frame(cs, THEMES[n], s), (W * i, 0))
        sh.save(dbg + "/sheet.png")
    print(len(cs), "squares")
