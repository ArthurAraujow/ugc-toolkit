---
name: ugc-modelar-claude
description: Modela e texturiza UGC do Roblox SÓ com Claude + Blender (sem Meshy/IA 3D, sem custo) — monta peças paramétricas (copa de touca, barra dobrada, pompom, copa e aba de boné, corrente, chifre, óculos, coroa, alça, tubos, esferas) e pinta a textura por código (tricô, canelado, tecido, jeans, couro, metal, listras, texto bordado, emblema, costuras). Use para "cria um boné/touca/colar...", "faz do zero", "modela isso pra mim", "faz igual essa foto sem IA", ou variações de cor/texto de um item.
---

# Modelar e texturizar só com Claude

Você escreve uma **receita** (um script Python curto) que junta peças prontas e diz como pintar cada uma.
O montador cuida do resto: junta as peças numa malha, organiza o UV num atlas, pinta uma textura única,
escala para o tipo de acessório e exporta `FBX + PNG + .blend`. Tudo roda no Blender local, sem custo.

```bash
cd "<projeto>/.claude/skills"
ugc-toolkit/scripts/ugc.sh blender "<Item>/receita.py" --out "<Item>/03_roblox"
ugc-toolkit/scripts/ugc.sh blender ugc-toolkit/scripts/render_preview.py --in "<Item>/03_roblox/<Nome>.fbx" \
    --tex "<Item>/03_roblox/<Nome>_textura.png" --out "<Item>/05_preview/folha.png" --size 320 --samples 16
ugc-toolkit/scripts/ugc.sh blender ugc-toolkit/scripts/ugc_check.py --in "<Item>/03_roblox/<Nome>.fbx" --type hat
```
Use caminhos absolutos para a receita e o `--out` quando a receita estiver fora de `.claude/skills`.

## Fluxo de trabalho (siga sempre)
1. **Entenda a referência.** Se houver foto, olhe (Read) e descreva as peças: forma, proporções, cores, texto, materiais.
2. **Escolha uma receita parecida** em `receitas/` e copie para `<Item>/receita.py`. Receitas testadas:
   `touca_ikeep.py` (touca + barra + pompom + texto), `bone_aba_curva.py` (boné + aba + emblema + gomos),
   `colar_corrente.py` (corrente + pingente + pedra).
3. **Rode, renderize e OLHE a folha.** Compare com a referência e ajuste: proporções, `place()`, cores, tamanho e
   posição do texto (`u`, `v`, `height`). Repita. Normalmente bastam 2–4 rodadas.
4. **Valide** com `ugc_check.py`. O montador já avisa se passar de 4000 triângulos.
5. Entregue para `ugc-publicar` (checklist, nome, preço).

## Esqueleto de receita
```python
import os, sys
sys.path.insert(0, os.environ["UGC_MODEL_LIB"])
from ugc_build import *          # traz peças (ugc_parts) e pintores (ugc_paint)

m = Model("Nome_Item", type="hat", tex=1024)      # type: hat hair face neck shoulder front back waist
m.add(beanie_body(height=1.3), layer(knit("#161616"), text("OLÁ", "white", v=0.45, height=0.15)), name="corpo", detail=1.5)
m.add(place(folded_cuff(height=0.5), (0, 0, -0.04)), rib("#161616"), name="barra")
m.build()
```
Convenções: Z para cima, **frente = -Y**, 1 unidade ≈ raio da cabeça. O montador reescala tudo no final.
Nas peças que dão a volta, **u=0.5 é a frente** e v vai de baixo (0) para cima (1).
`detail` dá mais pixels de textura para uma peça (use >1 em peças com texto ou logo).

## Peças (`lib/ugc_parts.py`)
| Peça | Para quê | Parâmetros principais |
|---|---|---|
| `beanie_body` | Copa de touca ou gorro | radius, height, boxy (2 redondo, 3 quadrado), slouch |
| `folded_cuff` | Barra dobrada, faixa grossa | radius, height, thickness, z |
| `pompom` | Pompom | radius, spikes (espetado), fluff |
| `cap_crown` / `cap_brim` | Copa e aba de boné | height, front_lift / length, spread_deg, droop |
| `ring_band` / `crown_points` | Fita de chapéu, tiara, coroa | radius, height, count |
| `chain` | Corrente de elos | path, link_length, wire (cuidado com tris) |
| `horn` | Chifre curvo | length, base_radius, curve_deg |
| `lens_frame` / `lens` | Óculos | width, height, gap, y (distância da frente) |
| `ribbon` | Alça, fita, laço | path, width, thickness |
| `tube` | Cordão, aro, alça redonda | path, radius (número ou função), tip |
| `torus`, `sphere`, `rounded_box`, `superellipsoid`, `cylinder`, `cone` | Formas básicas (botão, pingente, pedra, espinho, orelha) | size/radius, roundness |
| `lathe` / `grid_mesh` | Forma livre por perfil ou grade | profile [(r,z)...] |

Ferramentas: `place(ob, loc, rot_graus, scale)`, `with_mirror(ob, "x")` (par esquerda/direita),
`arc_path`, `bezier_path` (caminhos para tube, chain e ribbon), `solidify(ob, espessura)`.

## Pintores (`lib/ugc_paint.py`)
Base: `solid`, `gradient`, `stripes`, `checker`, `knit` (tricô), `rib` (canelado), `fabric` (trama), `denim`,
`leather`, `metal("gold"|"silver"|cor)`, `fuzz` (pelúcia/pompom), `gem`.
Camadas, com `layer(base, ...)`: `text` (estilos stitch/print/knit, outline), `logo_circle` (emblema com símbolo),
`seam` (costura tracejada), `border`, `dots`.
Combine: `knit(stripes(["#C0141E", "white"], 8))` faz um tricô listrado.
Cores: "#RRGGBB" ou nomes (black, white, navy, gold, silver, wine, lilac...).
Texto: fonte bitmap A–Z, 0–9 e `! ? . - ' & # * + / :`. Use `<` para coração. Sem acentos: escreva sem eles.

## Orçamento de triângulos
- O alvo é ficar abaixo de 4000. Cada peça custa cerca de `nu × nv × 2`.
- Corrente: cerca de 120 tris por elo. Aumente `link_length` ou reduza `nu`/`nv` se passar.
- O montador imprime o total. Se passar, reduza `nu`/`nv` nas peças grandes primeiro.

## Limites conhecidos (seja honesto com o usuário)
- Ótimo para itens geométricos ou estilizados (chapéus, toucas, coroas, óculos, joias, chifres, auréolas, mochilas simples).
- Fraco para formas orgânicas complexas (rosto, bicho de pelúcia detalhado, cabelo realista). Para esses casos, use `ugc-foto-para-3d`.
- `cap_brim` e `ribbon` usam solidify. A borda fina gera alguns avisos de "UV de área zero" no `ugc_check`, o que é esperado e inofensivo.
- A aba do boné ainda mostra um pequeno degrau na lateral, perto da copa. Se incomodar, ajuste `spread_deg`/`length` ou aproxime `radius` da copa.
- Logos de marcas reais não podem (regra do Marketplace). Crie símbolos próprios.

## Nova peça ou novo pintor
Se precisar de algo que não existe, crie na receita, usando `lathe`, `tube`, `grid_mesh` ou um pintor novo
`def p(w, h, rng): return array (h, w, 3)`. Se ficar bom e for reutilizável, mova para `lib/` e documente aqui.
