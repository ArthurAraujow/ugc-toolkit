---
name: ugc-toolkit
description: Ponto de entrada do UGC Toolkit (Roblox UGC com Blender + Claude). Use para qualquer pedido de criar, consertar, texturizar, conferir ou publicar um acessório UGC do Roblox — "faz um UGC dessa foto", "deixa essa touca azul", "isso passa no Roblox?", "faz a prévia". Explica o fluxo completo e diz qual skill do toolkit usar em cada etapa.
---

# UGC Toolkit — Roblox UGC com Blender + Claude

Fluxo completo, da foto ao Marketplace. Cada etapa tem a sua skill:

| Etapa | Skill | O que faz |
|---|---|---|
| 1. Criar o 3D (sem custo) | `ugc-modelar-claude` | **Padrão.** Claude monta peças paramétricas e pinta a textura por código |
| 1b. Foto → 3D por IA | `ugc-foto-para-3d` | Para formas orgânicas complexas (Meshy API ou sites) |
| 2. Deixar pronto p/ Roblox | `ugc-preparar-roblox` | 1 malha, ≤4000 tris, textura única, tamanho do tipo, FBX + validação |
| 3. Textura | `ugc-textura` | Mapa UV, trocar cores, retexturizar com IA, redimensionar |
| 4. Prévia | `ugc-preview` | Folha de vitrine (frente, trás, lados, 3/4, topo) |
| 5. Publicar | `ugc-publicar` | Checklist, regras do Marketplace, taxas, nome/descrição, preço |

Comece pela etapa em que o pedido está. Ex.: "troca o vermelho por branco" → direto em `ugc-textura`.

## Scripts (pasta `scripts/` desta skill)

Todos rodam pelo runner, a partir da raiz do projeto:

```bash
S=".claude/skills/ugc-toolkit/scripts"
"$S/ugc.sh" blender "$S/ugc_check.py" --in modelo.fbx --type hat
```

- `ugc.sh blender <script>`: roda dentro do Blender sem interface. `ugc.sh py <script>`: Python do Blender (para a API).
- Blender: achado sozinho (Steam ou Program Files) ou pela variável `BLENDER`. Testado com Blender 5.3.
- Opções com número negativo usam `=`: `--rot=-45,0,0`.

| Script | Para quê |
|---|---|
| `ugc_check.py` | Relatório OK/AVISO/ERRO contra as regras de acessório rígido |
| `ugc_prep.py` | Limpa, reduz tris, assa textura, escala pro tipo, exporta FBX + PNG + .blend |
| `uv_map.py` | UV desenhado sobre a textura + lista de regiões em pixels |
| `recolor.py` | Troca de cor mantendo relevo/sombra, por região |
| `render_preview.py` | Folha de prévia com 6 vistas |
| `meshy_client.py` | Meshy API: foto→3D, retexture, remesh, saldo |
| `ugc_common.py` | Limites por tipo (bounding box, attachments), funções comuns |

## Regras do Roblox embutidas (acessório rígido)
- 1 malha, **≤ 4000 triângulos**, fechada (sem buracos), sem n-gons.
- Textura **≤ 2048 px** (1024 basta quase sempre), 1 textura por malha.
- Bounding box por tipo e escala (Hat normal: 1.87 × 2.5 × 1.87 studs) — tabela em `scripts/ugc_common.py`.
- Convenção do toolkit: 1 unidade do Blender = 1 stud. Sempre confira o tamanho no Studio.
- Detalhes, taxas e política: skill `ugc-publicar`.

## Organização de arquivos sugerida
```
<projeto>/<Item>/
  01_foto/      foto original e recortada
  02_gerado/    saída do Meshy (modelo.glb, texturas)
  03_roblox/    saída do ugc_prep (Item.fbx, Item_textura.png, Item.blend)
  04_textura/   variações de cor
  05_preview/   folhas de prévia
```

## Como o Claude deve trabalhar
1. Sempre **olhe** o resultado (Read na imagem gerada) antes de dizer que ficou bom.
2. Depois de mexer na malha ou na textura: `ugc_check.py` + `render_preview.py`.
3. Modelo torto na prévia → refaça o `ugc_prep.py` com `--rot=X,Y,Z`. Frente invertida → `--front +y` na prévia.
4. Nunca gaste créditos do Meshy nem taxas do Roblox sem o usuário pedir.
5. Outras skills úteis já instaladas: `lihfolk:roblox-blender-modeling` (modelar do zero com controle de qualidade) e `lihfolk:roblox-asset-import` (importar no Studio).
