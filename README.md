# UGC Toolkit — Roblox UGC com Blender + Claude Code

Skills do [Claude Code](https://claude.com/claude-code) e scripts do Blender para criar acessórios UGC do Roblox:
da ideia ou foto até um FBX validado, com textura e prévia. O Claude modela e texturiza **só com código**,
sem serviço pago de IA 3D.

## O que faz
- **Modelar sem IA paga** (`ugc-modelar-claude`): peças paramétricas (copa de touca, barra dobrada, pompom,
  copa e aba de boné, corrente, chifre, óculos, coroa, alça, tubos, esferas...) e pintura procedural de textura
  (tricô, canelado, tecido, jeans, couro, metal, listras, texto bordado, emblema, costuras). Tudo vira uma malha e uma textura.
- **Preparar para o Roblox** (`ugc-preparar-roblox`): junta em 1 malha, reduz para ≤ 4000 triângulos, assa a textura,
  escala no bounding box oficial do tipo (hat, hair, face, neck, shoulder, front, back, waist) e exporta o FBX.
- **Validar** (`ugc_check.py`): relatório OK/AVISO/ERRO com as regras de acessório rígido.
- **Textura** (`ugc-textura`): mapa UV desenhado sobre a textura, troca de cor que mantém relevo e sombra, retextura por IA (opcional).
- **Prévia** (`ugc-preview`): folha com frente, trás, lados, 3/4 e topo.
- **Publicar** (`ugc-publicar`): checklist do Marketplace, taxas, categoria, preço, nome e descrição.
- **Foto → 3D por IA** (`ugc-foto-para-3d`, opcional): cliente da API do Meshy, ou sites como Tripo, Hunyuan3D e TRELLIS.2.

## Requisitos
- [Blender](https://www.blender.org/) 4.2+ (testado no 5.3). Os scripts acham o Blender sozinhos; se não acharem, defina a variável `BLENDER`.
- Claude Code (as skills ficam em `.claude/skills/`).
- Bash (no Windows: Git Bash).
- Opcional: `MESHY_API_KEY` para foto → 3D pela API do Meshy (plano pago).

## Como usar
Clone o repositório e abra a pasta no Claude Code. As skills carregam sozinhas. Exemplos de pedido:
- "Cria uma touca preta com barra dobrada e escrito I KEEP"
- "Faz um boné azul-marinho com emblema"
- "Essa touca passa no Roblox?" (valida um FBX)
- "Faz uma versão branca dessa textura"
- "Faz a folha de prévia"

Ou rode os scripts direto:
```bash
cd .claude/skills
# modelar a partir de uma receita
ugc-toolkit/scripts/ugc.sh blender ugc-modelar-claude/receitas/touca_ikeep.py --out ../../saida/touca
# validar
ugc-toolkit/scripts/ugc.sh blender ugc-toolkit/scripts/ugc_check.py --in ../../saida/touca/Touca_IKEEP.fbx --type hat
# prévia
ugc-toolkit/scripts/ugc.sh blender ugc-toolkit/scripts/render_preview.py --in ../../saida/touca/Touca_IKEEP.fbx \
  --tex ../../saida/touca/Touca_IKEEP_textura.png --out ../../saida/touca/folha.png
```

## Estrutura
```
.claude/skills/
  ugc-toolkit/          fluxo geral + scripts (ugc.sh, ugc_check, ugc_prep, uv_map, recolor, render_preview, meshy_client)
  ugc-modelar-claude/   lib/ (peças, pintura, montador) + receitas/ (touca, boné, colar)
  ugc-preparar-roblox/  ugc-textura/  ugc-preview/  ugc-publicar/  ugc-foto-para-3d/
```

## Regras do Roblox usadas (acessório rígido)
- 1 malha, ≤ 4000 triângulos, fechada, textura ≤ 2048 px.
- Bounding box por tipo e escala de corpo (ex.: Hat normal 1.87 × 2.5 × 1.87 studs).

Fonte: [Roblox Creator Hub — Rigid accessory specifications](https://create.roblox.com/docs/art/accessories/specifications).
As regras e taxas mudam, então confira antes de publicar.

## Limitações
- A modelagem por código vai bem em itens geométricos e estilizados. Formas orgânicas complexas (rostos, pelúcias, cabelo realista) ficam melhores com IA 3D.
- Convenção: 1 unidade do Blender = 1 stud. Confira o tamanho no Roblox Studio (Accessory Fitting Tool).
- O cliente da API do Meshy ainda não foi testado com uma chave real.

## Créditos e referências
- Inspirado em [m9ssah/UGC-pipeline](https://github.com/m9ssah/UGC-pipeline).
- Referências: [EL4CTEO/blender-skills](https://github.com/el4cteo/blender-skills), [Meshy API](https://docs.meshy.ai/en/api/image-to-3d).
