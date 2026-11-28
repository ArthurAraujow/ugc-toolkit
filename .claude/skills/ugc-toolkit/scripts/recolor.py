"""Troca uma cor da textura por outra mantendo o relevo/sombra (malha, tecido, dobras).
Uso:
  ugc.sh blender recolor.py --tex in.png --out out.png --from red --to white
       [--region x0,y0,x1,y1] [--region ...] [--exclude x0,y0,x1,y1] [--tol 0.08] [--minsat 0.25]
--from: red orange yellow green cyan blue purple pink  |  hex:#RRGGBB  |  any (qualquer cor saturada)
        | dark (pixels escuros) | light (pixels claros)
--to:   white black gray  |  #RRGGBB  (ex.: #1E90FF)
--region/--exclude: retângulos em pixels, origem no canto SUPERIOR esquerdo (como no uv_map.py).
Várias trocas de uma vez: rode o script em sequência usando a saída como entrada."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ugc_common import *

a = args(lambda p: (
    p.add_argument("--tex", required=True), p.add_argument("--out", required=True),
    p.add_argument("--from", dest="src", required=True), p.add_argument("--to", dest="dst", required=True),
    p.add_argument("--region", action="append", default=[]), p.add_argument("--exclude", action="append", default=[]),
    p.add_argument("--tol", type=float, default=0.08, help="largura da faixa de matiz (0-0.5)"),
    p.add_argument("--minsat", type=float, default=0.25),
    p.add_argument("--strength", type=float, default=1.0),
))
_, t = load_pixels(a.tex)
h, w = t.shape[:2]
rgb = t[..., :3]
mx = rgb.max(-1); mn = rgb.min(-1); delta = mx - mn
sat = np.where(mx > 1e-6, delta / np.maximum(mx, 1e-6), 0)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
d = np.maximum(delta, 1e-6)
hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)

HUES = {"red": 0.0, "orange": 0.08, "yellow": 0.16, "green": 0.33, "cyan": 0.5, "blue": 0.62, "purple": 0.76, "pink": 0.9}
def soft(x, lo, width): return np.clip((x - lo) / width, 0, 1)

s = a.src.lower()
if s in HUES or s.startswith("hex:"):
    if s.startswith("hex:"):
        hx = s.split("#")[-1]; c = np.array([int(hx[i:i+2], 16) / 255 for i in (0, 2, 4)])
        cmx, cmn = c.max(), c.min(); cd = max(cmx - cmn, 1e-6)
        h0 = (((c[1]-c[2])/cd) % 6 if cmx == c[0] else ((c[2]-c[0])/cd + 2 if cmx == c[1] else (c[0]-c[1])/cd + 4)) / 6
    else:
        h0 = HUES[s]
    dh = np.abs(((hue - h0 + 0.5) % 1.0) - 0.5)
    mask = (1 - soft(dh, a.tol, a.tol)) * soft(sat, a.minsat * 0.6, a.minsat * 0.4) * soft(mx, 0.03, 0.05)
elif s == "any":
    mask = soft(sat, a.minsat * 0.6, a.minsat * 0.4) * soft(mx, 0.03, 0.05)
elif s == "dark":
    mask = 1 - soft(lum, 0.12, 0.1)
elif s == "light":
    mask = soft(lum, 0.6, 0.15)
else:
    raise SystemExit(f"--from desconhecido: {a.src}")

rows = np.arange(h)[:, None]; cols = np.arange(w)[None, :]
def rect(spec):
    x0, y0, x1, y1 = [int(v) for v in spec.split(",")]
    # converte de topo-esquerda para linhas de baixo p/ cima
    return ((cols >= x0) & (cols < x1) & (rows >= h - y1) & (rows < h - y0)).astype(np.float32)
if a.region:
    reg = np.zeros((h, w), np.float32)
    for sp in a.region: reg = np.maximum(reg, rect(sp))
    mask = mask * reg
for sp in a.exclude:
    mask = mask * (1 - rect(sp))
mask = mask * a.strength

sel = mask > 0.6
if not sel.any():
    raise SystemExit("Nenhum pixel com essa cor na área escolhida. Ajuste --from/--tol/--region.")
# sombra/relevo: brilho do pixel normalizado dentro da seleção
v = mx
lo, hi = np.percentile(v[sel], 2), np.percentile(v[sel], 99)
shade = np.clip((v - lo) / max(hi - lo, 1e-4), 0, 1)

dd = a.dst.lower()
if dd == "white": tgt = np.array([0.985, 0.985, 1.0])
elif dd == "black": tgt = np.array([0.09, 0.09, 0.09])
elif dd == "gray": tgt = np.array([0.5, 0.5, 0.5])
elif dd.startswith("#") and len(dd) == 7: tgt = np.array([int(dd[i:i+2], 16) / 255 for i in (1, 3, 5)])
else: raise SystemExit(f"--to desconhecido: {a.dst}")
tl = float(tgt @ np.array([0.2126, 0.7152, 0.0722]))
if tl > 0.7:      # claro: sombras viram cinza claro
    out_rgb = tgt[None, None] * (0.55 + 0.45 * shade[..., None] ** 0.75)
elif tl < 0.15:   # escuro: relevo sutil em tons de grafite
    out_rgb = tgt[None, None] * (0.45 + 1.0 * shade[..., None])
else:             # cor média: mantém contraste original em volta da cor alvo
    out_rgb = np.clip(tgt[None, None] * (0.35 + 0.9 * shade[..., None]), 0, 1)

m = mask[..., None]
t[..., :3] = rgb * (1 - m) + out_rgb * m
save_pixels(t, a.out)
print(f"Pixels trocados: {int(sel.sum())} ({100*sel.mean():.1f}% da imagem) -> {a.out}")
