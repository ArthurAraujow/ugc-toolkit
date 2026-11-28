"""Receita: touca preta "I KEEP" com barra dobrada e pompom espetado (feita do zero, só com código).
Rodar:  ugc.sh blender receitas/touca_ikeep.py --out "PASTA"   """
import os, sys
sys.path.insert(0, os.environ["UGC_MODEL_LIB"])
from ugc_build import *

PRETO = "#161616"
m = Model("Touca_IKEEP", type="hat", tex=1024)

m.add(beanie_body(radius=1.0, height=1.3, nu=32, nv=12, boxy=2.8),
      layer(knit(PRETO, cols=64, depth=0.55),
            text("I KEEP", "#EDEDED", u=0.5, v=0.47, height=0.15, style="stitch", bold=0.75)),
      name="corpo", detail=1.6)

m.add(place(folded_cuff(radius=0.99, height=0.5, thickness=0.14, nu=32, nv=12), (0, 0, -0.04)),
      rib(PRETO, cols=72, depth=0.55), name="barra")

m.add(place(pompom(radius=0.3, nu=26, nv=14, spikes=0.45, fluff=0.08), (0, 0, 1.47)),
      fuzz(["#F2F2F2", "#F2F2F2", "#1A1A1A"], blob=40, grain=0.3), name="pompom", detail=0.8)

m.build()
