---
name: ugc-textura
description: Estuda e edita texturas de UGC do Roblox no Blender — mapa UV, trocar cores (vermelho→branco, versão preta, azul...), recolorir só uma parte, retexturizar com IA (Meshy), redimensionar, mapas PBR. Use para "estuda o UV", "faz uma versão preta", "troca a cor da barra", "muda o texto", "faz uma textura nova pra esse modelo".
---

# Textura de UGC

```bash
S=".claude/skills/ugc-toolkit/scripts"
```

## 1. Estudar: saber o que é cada parte da textura
```bash
"$S/ugc.sh" blender "$S/uv_map.py" --in modelo.fbx --tex textura.png --out "<Item>/04_textura/mapa_uv.png"
```
- Desenha o UV em verde por cima da textura e lista as maiores ilhas com o **retângulo em pixels**, com origem no topo-esquerda, e a **posição 3D relativa** (z = altura: 1 é o topo do modelo).
- **Olhe o mapa (Read)** e também uma prévia renderizada (`ugc-preview`) antes de dizer o que é cada região. O layout plano engana. Exemplo real: na touca, o quadrado vermelho parecia o topo, mas era a barra dobrada.
- Ilhas de 1–2 faces viram costuras. Pinte passando um pouco da borda.
- Áreas sem nenhuma linha verde não aparecem no modelo e podem ser pintadas à vontade.

## 2. Trocar cor mantendo relevo e sombra (tricô, dobras, costuras)
```bash
"$S/ugc.sh" blender "$S/recolor.py" --tex in.png --out out.png --from red --to white \
    [--region x0,y0,x1,y1] [--exclude x0,y0,x1,y1] [--tol 0.08] [--minsat 0.25]
```
- `--from`: red orange yellow green cyan blue purple pink | `hex:#RRGGBB` | `any` (qualquer cor saturada) | `dark` | `light`.
- `--to`: white | black | gray | `#RRGGBB`.
- `--region` (pode repetir): restringe a uma parte usando os retângulos do `uv_map.py`. Ex.: só a barra fica branca e o pompom continua vermelho.
- Várias trocas: encadeie, usando a saída de uma como entrada da próxima.
- Para combinar com uma parte que já existe (ex.: barra preta igual ao corpo preto), compare as duas na prévia e ajuste com `--to #RRGGBB`.
- Sempre faça a prévia na touca/modelo e olhe antes de entregar. Manchas escuras indicam `--minsat` alto demais. Áreas que não mudaram pedem `--tol` maior.

Receitas que já funcionaram (touca "I KEEP"):
- Barra vermelha → branca: `--from red --to white --region 0,0,1070,1060` (textura de 2000 px).
- Versão toda preta: `--from red --to black --region <barra>` e depois `--from red --to white` no pompom.

## 3. Textura nova com IA (mantendo o UV), via Meshy
Precisa de `MESHY_API_KEY` e gasta ~10 créditos. **Confirme antes com o usuário.**
```bash
"$S/ugc.sh" py "$S/meshy_client.py" retexture --model "<Item>/03_roblox/<Item>.fbx" --out "<Item>/04_textura/ia" \
    --prompt "black knitted beanie, white embroidered I KEEP text" --keep-uv [--pbr]
"$S/ugc.sh" py "$S/meshy_client.py" retexture --model modelo.glb --out PASTA --style-image referencia.png --keep-uv
```
`--keep-uv` mantém o UV atual, então a textura nova serve no mesmo FBX. Sem essa opção, use o `modelo.fbx` que o Meshy devolver.

## 4. Edição manual guiada (texto, logo, padrões)
Para trocar texto ou colocar um desenho, o usuário edita no editor de imagem dele (Photopea, Krita, Photoshop) usando o **retângulo do `uv_map.py`** como guia. Em faixas que dão a volta (barra, corpo de touca), a largura da ilha equivale a 360°, e o centro da ilha costuma ser a frente ou as costas. Confirme na prévia.

## 5. Redimensionar e PBR
- Limite do Roblox: 2048 px. Use 1024 na maioria dos acessórios: carrega mais rápido e a diferença não aparece.
- `ugc_prep.py --tex 1024` já redimensiona. Para fazer só isso: `ugc_prep.py --in modelo.fbx --tex-in textura.png --tex 1024 --no-fit --tris 99999 --bake no`.
- PBR (SurfaceAppearance): ColorMap + NormalMap + RoughnessMap + MetalnessMap, todos no mesmo UV. O Meshy gera com `--pbr`.

## Regras do Marketplace que afetam textura
- Não use logo ou marca de terceiros sem licença. Não use texto em excesso.
- Não reproduza a identidade visual do Roblox.
