---
name: ugc-preview
description: Renderiza prévias de UGC do Roblox no Blender — folha de vitrine com frente, trás, esquerda, direita, 3/4 e topo, para conferir textura/forma ou divulgar. Use para "renderiza", "faz a prévia", "mostra como ficou", "folha de apresentação", e sempre depois de mudar malha ou textura.
---

# Prévia / folha de vitrine

```bash
S=".claude/skills/ugc-toolkit/scripts"
"$S/ugc.sh" blender "$S/render_preview.py" --in "<Item>/03_roblox/<Item>.fbx" --tex textura.png \
    --out "<Item>/05_preview/folha.png" [--bg dark|light|#RRGGBB] [--size 512] [--samples 32] [--front -y|+y|-x|+x]
```
- Gera a folha 3×2 (FRENTE, TRÁS, ESQUERDA, DIREITA, 3/4, TOPO) e também cada vista em um arquivo separado (`folha_frente.png`...).
- Renderiza no Cycles pela CPU. Com `--size 512 --samples 32`, leva uns 30–60 s. Para uma conferência rápida, use `--size 320 --samples 16`.
- **Olhe a folha (Read)** e diga o que viu: orientação, cores, costuras, partes faltando.

## Problemas e ajustes
| Problema | Ajuste |
|---|---|
| A "FRENTE" mostra as costas (ex.: texto aparece em TRÁS) | `--front +y`, ou gire o modelo com `ugc_prep --rot=0,0,180` |
| Modelo inclinado | Refaça o `ugc_prep.py` com `--rot=X,Y,Z` |
| Tudo preto ou vazio | Modelo minúsculo ou sem textura. Rode o `ugc_prep` antes e passe `--tex` |
| Linhas ou costuras na textura | Ilhas UV picotadas. Pinte passando da borda, ou use `ugc_prep --bake yes` |

## Para divulgar
- `--bg dark` combina com folhas estilo "FRONT / BACK / LEFT / RIGHT" em fundo escuro. Títulos e textos o usuário coloca num editor, se quiser.
- A imagem final do Marketplace é a thumbnail gerada pelo próprio Roblox. A folha serve para redes sociais e para conferência.
