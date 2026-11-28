---
name: ugc-preparar-roblox
description: Deixa um modelo 3D pronto para ser acessório UGC rígido do Roblox e confere se passa nas regras. Use para "deixa pronto pro Roblox", "isso passa no Roblox?", "tem muitos triângulos", "reduz os polígonos", "tá do tamanho errado", "junta numa malha só", "valida esse FBX", ou depois de gerar um modelo com ugc-foto-para-3d.
---

# Preparar para o Roblox (malha, tamanho, export) + validar

```bash
S=".claude/skills/ugc-toolkit/scripts"
```

## 1. Diagnóstico primeiro
```bash
"$S/ugc.sh" blender "$S/ugc_check.py" --in modelo.fbx --type hat [--tex textura.png] [--scale normal]
```
Tipos: hat, hair, face, eyebrow, neck, shoulder, front, back, waist. Escalas: normal (padrão), slender, classic.
O script imprime OK, AVISO ou ERRO e termina com código 1 se houver ERRO. Explique os itens ao usuário em linguagem simples.

## 2. Preparar
```bash
"$S/ugc.sh" blender "$S/ugc_prep.py" --in modelo.glb --out "<Item>/03_roblox" --type hat --name <Item> \
    [--tris 3800] [--tex 1024] [--bake auto|yes|no] [--fill 0.9] [--rot=X,Y,Z] [--tex-in textura.png]
```
O que ele faz, em ordem:
1. Importa glb/gltf/fbx/obj/stl e junta tudo em **1 malha**. Aplica rotação e escala.
2. Funde vértices duplicados e remove vértices soltos. Isso fecha boa parte das "arestas abertas".
3. Reduz os triângulos até `--tris` (Decimate em passos). O padrão é 3800, deixando folga sob os 4000.
4. Textura:
   - Com 1 material: copia a textura e reduz para `--tex`.
   - Com vários materiais, sem UV ou com mais de 3× o alvo de tris (`--bake auto`): cria UV novo e **assa** a cor do modelo original numa textura só (Cycles CPU).
   - `--bake yes` força o bake. Use quando a redução estragar o UV ou para "limpar" um UV picotado.
5. Centraliza e escala até ocupar `--fill` (90%) do bounding box do tipo.
6. Exporta `<Item>.fbx` (textura embutida), `<Item>_textura.png` e `<Item>.blend`.

Depois **sempre**: rode `ugc_check.py` no FBX gerado e faça a prévia (`ugc-preview`).
- Modelo torto na prévia: refaça com `--rot=-45,0,0` (por exemplo). Use sempre `=` antes de valores negativos.
- FBX sem textura embutida: passe a textura com `--tex-in`.

## 3. Avisos comuns e o que fazer
| Aviso | Causa | Ação |
|---|---|---|
| Triângulos > 4000 | Modelo de IA denso | `ugc_prep --tris 3800` |
| Arestas abertas | Buracos, ou UV separado em vértices soltos | `ugc_prep` já funde os vértices; buracos de verdade precisam ser consertados no Blender (Fill) |
| UV de área zero | Faces achatadas no UV | Deixe a linha da textura onde elas caem numa cor sólida, ou use `--bake yes` |
| Vários materiais | Modelo com várias partes | `--bake auto/yes` junta tudo numa textura |
| Modelo muito pequeno | Escala vinda de outro programa | `ugc_prep` escala para o tipo |
| Passa do limite do tipo | Tamanho ou proporção | `--fill 0.85` ou outro `--type` |

## 4. No Roblox Studio (passos manuais do usuário)
1. **Avatar → Accessory Fitting Tool** → importe o FBX → escolha o tipo (Hat...). A ferramenta cria o Accessory, o Handle e o attachment certo.
2. Textura: TextureID da MeshPart ou **SurfaceAppearance** (ColorMap e, se houver, NormalMap/RoughnessMap/MetalnessMap).
3. Material Plastic, Transparency 0, VertexColor 1,1,1. Não pode ter Script nem Part extra dentro do Accessory.
4. Teste em corpos diferentes (R15 normal, slender, classic) e com cabelos.
5. Clique com o botão direito → **Save to Roblox** → Avatar Asset → tipo. A validação roda **antes** de cobrar a taxa. Veja `ugc-publicar`.
