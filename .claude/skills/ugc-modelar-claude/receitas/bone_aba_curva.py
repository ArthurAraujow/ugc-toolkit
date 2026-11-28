"""Receita: boné aba curva azul-marinho, 6 gomos com costura, botão no topo e emblema bordado.
Rodar:  ugc.sh blender receitas/bone_aba_curva.py --out "PASTA"   """
import os, sys
sys.path.insert(0, os.environ["UGC_MODEL_LIB"])
from ugc_build import *

AZUL, BRANCO = "#1B2A4E", "#F0F0F0"
m = Model("Bone_Aba_Curva", type="hat", tex=1024)

gomos = [seam("#0B1430", axis="u", pos=(k + 0.5) / 6, width=0.0025) for k in range(6)]
m.add(cap_crown(radius=1.0, height=1.0, nu=36, nv=12),
      layer(fabric(AZUL, weave=140), *gomos,
            logo_circle(BRANCO, u=0.5, v=0.5, radius=0.2, ring=AZUL, symbol="UGC", symbol_color=AZUL)),
      name="copa", detail=1.5)
m.add(cap_brim(radius=0.96, length=0.85, spread_deg=120, droop=0.08, thickness=0.05, z=0.04),
      layer(fabric(AZUL, weave=90), seam("#0B1430", axis="v", pos=0.85), seam("#0B1430", axis="v", pos=0.7)),
      name="aba")
m.add(place(superellipsoid("botao", (0.09, 0.09, 0.04), 0.6, 1, 12, 6), (0, 0, 1.01)),
      solid(AZUL), name="botao", detail=0.3)
m.build()
