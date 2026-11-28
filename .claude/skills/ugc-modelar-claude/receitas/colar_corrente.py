"""Receita: colar de corrente dourada com pingente redondo e pedra azul.
Rodar:  ugc.sh blender receitas/colar_corrente.py --out "PASTA"   """
import os, sys, math
sys.path.insert(0, os.environ["UGC_MODEL_LIB"])
from ugc_build import *

m = Model("Colar_Corrente", type="neck", tex=1024)
# caminho: círculo deitado em volta do pescoço, caindo na frente (-Y)
pts = []
for k in range(40):
    a = 2 * math.pi * k / 40
    y = -math.cos(a); x = math.sin(a)
    pts.append((x * 0.85, y * 0.85, -0.35 * max(-y, 0) ** 2))
m.add(chain(path=pts, closed=True), metal("gold"), name="corrente")
m.add(place(cylinder("pingente", 0.22, 0.06, nu=24, bevel=0.025), (0, -0.9, -0.56), rot=(90, 0, 0)),
      metal("gold", brushed=False, shine=0.6, axis="v"), name="pingente")
m.add(place(superellipsoid("pedra", (0.11, 0.11, 0.04), 0.8, 1, 12, 6), (0, -0.97, -0.56), rot=(90, 0, 0)),
      gem("#1E6FFF"), name="pedra", detail=0.5)
m.build()
