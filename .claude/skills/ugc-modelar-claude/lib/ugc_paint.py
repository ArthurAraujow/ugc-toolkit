"""Pintura procedural de textura para UGC (só numpy, sem Blender).

Um "pintor" é uma função p(w, h, rng) -> array (h, w, 3) float 0-1.
Linha 0 = v=0 (BAIXO da peça), coluna 0 = u=0. Assim o array casa direto com o UV.
Nas peças de volta (touca, barra, faixa), u=0.5 é a FRENTE.

Pintores base:  solid, gradient, stripes, checker, knit, rib, fabric, denim, leather, metal, fuzz, gem
Camadas extra:  layer(base, text(...), seam(...), border(...), dots(...), logo_circle(...))
Cores: "#RRGGBB" ou nomes em COLORS.
"""
import numpy as np

# Esticamento vertical do atlas (o montador ajusta antes de pintar cada peça). Pixels em v valem 1/STRETCH em 3D.
STRETCH = [1.0]

COLORS = {
    "black": "#141414", "white": "#F2F2F2", "red": "#C0141E", "blue": "#1E5BC8", "navy": "#14204A",
    "green": "#1F8A3A", "yellow": "#F2C81E", "orange": "#E8701E", "pink": "#F27AB4", "purple": "#7A3AC8",
    "gray": "#808080", "brown": "#6B4226", "beige": "#D8C3A0", "gold": "#D4A62A", "silver": "#C8CCD2",
    "cream": "#F0E6D2", "lilac": "#B9A2E8", "teal": "#1E9A9A", "wine": "#6E1028",
}


def C(c):
    if isinstance(c, (tuple, list, np.ndarray)):
        return np.array(c[:3], np.float32)
    c = COLORS.get(c, c)
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def _grid(w, h):
    x = (np.arange(w, dtype=np.float32) + 0.5) / w
    y = (np.arange(h, dtype=np.float32) + 0.5) / h
    return np.meshgrid(x, y)  # X[h,w], Y[h,w]


def noise(w, h, cx, cy, rng):
    """Ruído suave (value noise) com cx × cy células."""
    cx, cy = max(int(cx), 1), max(int(cy), 1)
    g = rng.random((cy + 1, cx + 1)).astype(np.float32)
    xs = np.linspace(0, cx, w, dtype=np.float32); ys = np.linspace(0, cy, h, dtype=np.float32)
    x0 = np.minimum(xs.astype(int), cx - 1); y0 = np.minimum(ys.astype(int), cy - 1)
    fx = xs - x0; fy = ys - y0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    top = a + (b - a) * fx[None]; bot = c + (d - c) * fx[None]
    return top + (bot - top) * fy[:, None]


def fbm(w, h, base, rng, octaves=3):
    out = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(octaves):
        out += amp * noise(w, h, base * 2 ** o, base * 2 ** o * h / max(w, 1), rng); tot += amp; amp *= 0.5
    return out / tot


def _field(color, w, h, rng):
    """Cor fixa ou outro pintor como cor de base."""
    if callable(color):
        return color(w, h, rng)
    return np.broadcast_to(C(color), (h, w, 3)).astype(np.float32).copy()


def _blur(m, r):
    if r < 1:
        return m
    k = 2 * r + 1
    c = np.cumsum(np.pad(m, ((r + 1, r), (0, 0)), mode="edge"), axis=0)
    m = (c[k:] - c[:-k]) / k
    c = np.cumsum(np.pad(m, ((0, 0), (r + 1, r)), mode="edge"), axis=1)
    return (c[:, k:] - c[:, :-k]) / k


# ----------------------------------------------------------------- pintores base
def solid(color, var=0.05, scale=8):
    def p(w, h, rng):
        n = fbm(w, h, scale, rng)
        return np.clip(_field(color, w, h, rng) * (1 + var * (n - 0.5) * 2)[..., None], 0, 1)
    return p


def gradient(c_bottom, c_top, axis="v", power=1.0):
    def p(w, h, rng):
        X, Y = _grid(w, h)
        t = (Y if axis == "v" else X) ** power
        return C(c_bottom) * (1 - t[..., None]) + C(c_top) * t[..., None]
    return p


def stripes(colors, count=6, axis="v", soft=0.0, offset=0.0):
    """Listras repetindo 'colors'. axis v = horizontais (empilhadas de baixo p/ cima); u = verticais."""
    cols = [C(c) for c in colors]
    def p(w, h, rng):
        X, Y = _grid(w, h)
        t = ((Y if axis == "v" else X) * count + offset) % len(cols)
        idx = np.floor(t).astype(int) % len(cols)
        out = np.stack(cols)[idx]
        if soft:
            out = np.stack([_blur(out[..., k], int(soft * min(w, h) / count)) for k in range(3)], -1)
        return out
    return p


def checker(c1, c2, nu=8, nv=8):
    def p(w, h, rng):
        X, Y = _grid(w, h)
        m = ((np.floor(X * nu) + np.floor(Y * nv)) % 2)[..., None]
        return C(c1) * (1 - m) + C(c2) * m
    return p


def knit(color, cols=56, stitch_ratio=0.75, depth=0.45):
    """Tricô (pontos em V). cols = pontos em volta da peça. color pode ser outro pintor (ex.: stripes)."""
    def p(w, h, rng):
        base = _field(color, w, h, rng)
        X, Y = _grid(w, h)
        cw = w / cols
        rows = max(1, int(round(h / (cw * stitch_ratio * STRETCH[0]))))
        x = (X * cols) % 1.0; y = (Y * rows) % 1.0
        chev = (y + np.abs(x - 0.5) * 0.9) % 1.0
        lobe = np.sin(np.pi * chev) ** 0.7
        groove = np.sin(np.pi * x) ** 0.35
        fiber = fbm(w, h, cols * 1.5, rng, 2)
        shade = (1 - depth) + depth * (0.75 * lobe * groove + 0.25 * fiber)
        return np.clip(base * shade[..., None] * 1.08, 0, 1)
    return p


def rib(color, cols=40, depth=0.5, stitch_rows=None):
    """Canelado (barra de touca, punho, gola): sulcos verticais."""
    def p(w, h, rng):
        base = _field(color, w, h, rng)
        X, Y = _grid(w, h)
        x = (X * cols) % 1.0
        rows = stitch_rows or max(1, int(h / (w / cols) * 0.8 / STRETCH[0]))
        y = (Y * rows) % 1.0
        ridge = np.sin(np.pi * x) ** 0.8
        st = 0.85 + 0.15 * np.sin(np.pi * ((y + np.abs(x - 0.5)) % 1.0)) ** 0.5
        fiber = fbm(w, h, cols, rng, 2)
        shade = (1 - depth) + depth * ridge * st * (0.85 + 0.15 * fiber)
        return np.clip(base * shade[..., None] * 1.1, 0, 1)
    return p


def fabric(color, weave=90, depth=0.22):
    """Tecido de trama (boné, mochila, lona)."""
    def p(w, h, rng):
        base = _field(color, w, h, rng)
        X, Y = _grid(w, h)
        n = weave; nv_ = max(1, int(weave * h / w / STRETCH[0]))
        fx = (X * n) % 1; fy = (Y * nv_) % 1
        over = ((np.floor(X * n) + np.floor(Y * nv_)) % 2) > 0
        sh = np.where(over, np.sin(np.pi * fx) ** 0.5, np.sin(np.pi * fy) ** 0.5)
        n2 = fbm(w, h, 12, rng)
        shade = (1 - depth) + depth * sh * (0.8 + 0.4 * n2)
        return np.clip(base * shade[..., None] * 1.05, 0, 1)
    return p


def denim(color="#2B4A7A", weave=110):
    def p(w, h, rng):
        X, Y = _grid(w, h)
        diag = np.sin((X * weave + Y * weave * h / w) * np.pi * 2) * 0.5 + 0.5
        n = fbm(w, h, 20, rng)
        light = 0.75 + 0.15 * diag + 0.2 * (n - 0.5)
        white = (rng.random((h, w)) < 0.04)[..., None] * 0.25
        return np.clip(_field(color, w, h, rng) * light[..., None] + white, 0, 1)
    return p


def leather(color="#5A3520", grain=40, shine=0.15):
    def p(w, h, rng):
        n1 = fbm(w, h, grain, rng, 3); n2 = fbm(w, h, grain * 3, rng, 2)
        cells = np.abs(n2 - 0.5) < 0.04
        shade = 0.85 + 0.25 * (n1 - 0.5) - 0.18 * cells + shine * (fbm(w, h, 3, rng) - 0.3)
        return np.clip(_field(color, w, h, rng) * shade[..., None], 0, 1)
    return p


def metal(color="silver", brushed=True, shine=0.45, axis="u"):
    """Metal: faixa de brilho + riscos escovados. Ouro: metal('gold'); prata: metal('silver')."""
    def p(w, h, rng):
        base = _field(color, w, h, rng)
        X, Y = _grid(w, h)
        t = Y if axis == "u" else X
        band = np.exp(-((t - 0.62) / 0.12) ** 2) * shine + np.exp(-((t - 0.2) / 0.08) ** 2) * shine * 0.35
        dark = 0.62 + 0.38 * t
        streak = noise(w, h, 6, h // 2, rng) if (brushed and axis == "u") else noise(w, h, w // 2, 6, rng) if brushed else 0.5
        shade = dark * (0.9 + 0.2 * streak)
        out = base * shade[..., None] + band[..., None] * (0.6 + 0.4 * base)
        return np.clip(out, 0, 1)
    return p


def fuzz(colors, blob=10, grain=0.25):
    """Pelúcia/pompom: mistura manchada de cores + granulado."""
    cols = [C(c) for c in (colors if isinstance(colors, (list, tuple)) else [colors])]
    def p(w, h, rng):
        n = fbm(w, h, blob, rng)
        idx = np.clip((n * len(cols) * 1.2 - 0.1).astype(int), 0, len(cols) - 1)
        out = np.stack(cols)[idx]
        g = rng.random((h, w)).astype(np.float32)
        return np.clip(out * (1 - grain + grain * 2 * g)[..., None], 0, 1)
    return p


def gem(color="#1E90FF", facets=6):
    def p(w, h, rng):
        X, Y = _grid(w, h)
        f = (np.floor(X * facets) + np.floor(Y * facets) * 3) % 5 / 5
        return np.clip(C(color) * (0.55 + 0.6 * f[..., None]) + 0.15, 0, 1)
    return p


# ----------------------------------------------------------------- camadas
def layer(base, *overlays):
    """Pinta 'base' e aplica camadas por cima (text, seam, border, dots, logo_circle)."""
    def p(w, h, rng):
        arr = base(w, h, rng)
        for ov in overlays:
            arr = ov(arr, w, h, rng)
        return arr
    return p


_FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000", "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00010 00100 00000 00100", ".": "00000 00000 00000 00000 00000 01100 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", "'": "00100 00100 01000 00000 00000 00000 00000",
    "&": "01100 10010 10100 01000 10101 10010 01101", "#": "01010 01010 11111 01010 11111 01010 01010",
    "*": "00000 00100 10101 01110 10101 00100 00000", "+": "00000 00100 00100 11111 00100 00100 00000",
    "<": "00000 01010 11111 11111 01110 00100 00000",  # use '<' para coração
    "/": "00001 00010 00010 00100 01000 01000 10000", ":": "00000 01100 01100 00000 01100 01100 00000",
}


def text_mask(txt, px_per_dot, bold=0.35, smooth=0.5):
    """Máscara (linhas de cima p/ baixo) do texto com cantos arredondados."""
    txt = txt.upper()
    s = max(int(px_per_dot), 2)
    gw = 6 * len(txt) - 1
    m = np.zeros((7 * s + 2 * s, gw * s + 2 * s), np.float32)
    for k, ch in enumerate(txt):
        rows = _FONT.get(ch, _FONT["?"]).split()
        for r, line in enumerate(rows):
            for c, bit in enumerate(line):
                if bit == "1":
                    m[s + r * s: s + (r + 1) * s, s + (k * 6 + c) * s: s + (k * 6 + c + 1) * s] = 1
    m = _blur(m, max(1, int(s * smooth)))
    return np.clip((m - (0.5 - bold * 0.5)) * 4, 0, 1)


def text(txt, color="white", u=0.5, v=0.5, height=0.35, style="stitch", outline=None, max_width=0.9, bold=0.6):
    """Texto centrado em (u, v) da peça. height = fração da altura da peça.
    style: 'stitch' (bordado), 'print' (estampa lisa), 'knit' (tricô, pixelado). outline: cor do contorno."""
    def ov(arr, w, h, rng):
        sy = STRETCH[0]
        dot = height * h / 7                      # pixels por ponto da fonte, na vertical
        txtw = (6 * len(txt) - 1) * dot / sy      # largura em pixels de u
        if txtw > max_width * w:
            dot *= max_width * w / txtw
        m = text_mask(txt, dot, bold=bold, smooth=0.15 if style == "knit" else 0.5)[::-1]  # para baixo->cima
        if abs(sy - 1) > 0.01:  # compensa o esticamento vertical do atlas
            cols = np.clip((np.arange(max(int(m.shape[1] / sy), 1)) * sy).astype(int), 0, m.shape[1] - 1)
            m = m[:, cols]
        mh, mw = m.shape
        x0 = int(u * w - mw / 2); y0 = int(v * h - mh / 2)
        full = np.zeros((h, w), np.float32)
        xs0, ys0 = max(x0, 0), max(y0, 0)
        xs1, ys1 = min(x0 + mw, w), min(y0 + mh, h)
        if xs1 <= xs0 or ys1 <= ys0:
            return arr
        full[ys0:ys1, xs0:xs1] = m[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        col = C(color)
        if outline:
            ring = np.clip(_blur(full, max(2, int(dot * 0.4))) * 3, 0, 1)
            arr = arr * (1 - ring[..., None]) + C(outline) * ring[..., None]
        if style == "stitch":
            X, Y = _grid(w, h)
            thread = 0.78 + 0.22 * np.sin((X * w + Y * h) * 0.9) ** 2
            g = 0.9 + 0.2 * rng.random((h, w)).astype(np.float32)
            shade = (thread * g)[..., None]
            edge = np.clip(_blur(full, 2) - full * 0.0, 0, 1)
            arr = arr * (1 - edge[..., None] * 0.35)  # sombra leve em volta
            arr = arr * (1 - full[..., None]) + np.clip(col * shade, 0, 1) * full[..., None]
        elif style == "knit":
            arr = arr * (1 - full[..., None]) + np.clip(col * (arr / np.maximum(arr.max(), 1e-3) * 0.4 + 0.75), 0, 1) * full[..., None]
        else:
            arr = arr * (1 - full[..., None]) + col * full[..., None]
        return np.clip(arr, 0, 1)
    return ov


def seam(color="#000000", axis="v", pos=0.5, width=0.004, dash=0.012, alpha=0.6):
    """Costura tracejada. axis v = linha horizontal na altura pos; u = linha vertical."""
    def ov(arr, w, h, rng):
        X, Y = _grid(w, h)
        d = np.abs((Y if axis == "v" else X) - pos)
        along = (X if axis == "v" else Y)
        on = (d < width) & (((along / dash) % 1.0) < 0.6)
        m = on[..., None] * alpha
        return arr * (1 - m) + C(color) * m
    return ov


def border(color, width=0.06, sides="tb"):
    """Faixa de cor nas bordas: t (topo), b (baixo), l, r."""
    def ov(arr, w, h, rng):
        X, Y = _grid(w, h)
        m = np.zeros((h, w), bool)
        if "t" in sides: m |= Y > 1 - width
        if "b" in sides: m |= Y < width
        if "l" in sides: m |= X < width
        if "r" in sides: m |= X > 1 - width
        arr = arr.copy(); arr[m] = arr[m] * 0.3 + C(color) * 0.7
        return arr
    return ov


def dots(color, n=8, radius=0.25, jitter=0.0):
    def ov(arr, w, h, rng):
        X, Y = _grid(w, h)
        nv_ = max(1, int(n * h / w / STRETCH[0]))
        fx = (X * n) % 1 - 0.5; fy = (Y * nv_) % 1 - 0.5
        m = (np.sqrt(fx ** 2 + (fy * h / nv_ / (w / n)) ** 2) < radius)[..., None]
        return np.where(m, C(color), arr)
    return ov


def logo_circle(color, u=0.5, v=0.55, radius=0.18, ring=None, symbol=None, symbol_color="white"):
    """Emblema redondo (bordado) com símbolo/letra opcional no meio."""
    def ov(arr, w, h, rng):
        X, Y = _grid(w, h)
        sy = STRETCH[0]; r = radius * h / sy
        d = np.sqrt(((X - u) * w) ** 2 + ((Y - v) * h / sy) ** 2)
        m = np.clip(r - d, 0, 1)[..., None]
        out = arr * (1 - m) + C(color) * m
        if ring:
            rm = np.clip(1 - np.abs(d - r * 0.85) / (r * 0.07), 0, 1)[..., None]
            out = out * (1 - rm) + C(ring) * rm
        if symbol:
            out = text(symbol, symbol_color, u, v, radius * 0.9, "stitch",
                       max_width=1.3 * r / w)(out, w, h, rng)
        return out
    return ov
