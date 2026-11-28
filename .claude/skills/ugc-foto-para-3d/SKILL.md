---
name: ugc-foto-para-3d
description: Gera um modelo 3D de acessório UGC do Roblox a partir de uma foto (boné, touca, óculos, colar, mochila, cabelo...). Use para "faz um UGC dessa foto", "transforma essa imagem em 3D", "gera o modelo pelo Meshy". Cobre preparar a foto, gerar pela Meshy API ou por sites grátis, e entregar para o ugc-preparar-roblox.
---

# Foto → modelo 3D

Modelos locais como TRELLIS.2 e Hunyuan3D pedem uma GPU NVIDIA com 16–24 GB. Sem isso, **a geração 3D é feita na nuvem**. Todo o resto (limpeza, textura, prévia) roda no Blender local. Para não depender de IA paga, use `ugc-modelar-claude`.

## 1. Conferir a foto antes de gerar
Olhe a imagem (Read) e avise o usuário se:
- tiver mais de um objeto, ou se o item estiver sendo usado por alguém (cabeça, mão). O ideal é o **item sozinho**;
- o item estiver cortado ou muito de lado. Melhor de frente ou em 3/4;
- o fundo estiver poluído. Prefira fundo liso; o Meshy remove o fundo, mas fundo limpo dá resultado melhor;
- tiver logo ou marca de terceiros. Isso **reprova no Marketplace** sem licença (ver `ugc-publicar`);
- a resolução tiver menos de 512 px.
Várias fotos do mesmo item (frente, lado, trás) melhoram muito o resultado nos sites que aceitam multi-view.

## 2A. Gerar pela Meshy API (automático, pago)
Precisa da variável `MESHY_API_KEY`, com a chave de https://www.meshy.ai/developers/keys em um plano com créditos. O plano grátis não usa a API.
**Sempre confirme com o usuário antes**: cada geração gasta créditos (~30 com textura 2K).

```bash
S=".claude/skills/ugc-toolkit/scripts"
"$S/ugc.sh" py "$S/meshy_client.py" balance
"$S/ugc.sh" py "$S/meshy_client.py" image-to-3d --image "<Item>/01_foto/foto.png" \
    --out "<Item>/02_gerado" --polycount 3800
```
- `--polycount 3800`: o Meshy já entrega abaixo do limite de 4000 tris. Sem essa opção vem com ~30k e o `ugc_prep` reduz e assa a textura.
- `--texture-prompt "black knitted beanie, white embroidered text"`: guia a textura.
- `--pbr`: gera também normal/roughness/metallic (para SurfaceAppearance).
- `--smart`: topologia mais limpa (meshy-t2.5).
- Saída: `modelo.glb`, `modelo.fbx`, `textura_base_color.png`, `thumbnail.png`, `meshy_task.json`.
- Se der erro de rede, **não reenvie**. Use `get --kind image-to-3d --id <id> --out ...`.

## 2B. Sem API (grátis ou com créditos do site, manual)
O usuário gera no site e baixa o **GLB**. Planos e limites mudam, então confira no site.
- **Meshy** (meshy.ai): Image to 3D. Dá para baixar GLB/FBX.
- **Tripo** (tripo3d.ai): rápido e bom para objetos simples.
- **Hunyuan3D** (Tencent, 3d.hunyuan.tencent.com): bom em textura e aceita multi-view.
- **TRELLIS.2** (Microsoft, Space no Hugging Face): open source, licença MIT. Fila grátis.
Depois de baixar, coloque o arquivo em `<Item>/02_gerado/` e siga.

## 3. Entregar para a próxima etapa
Abra a `thumbnail.png` ou rode uma prévia rápida e confira se o formato ficou certo. Depois use **`ugc-preparar-roblox`**:
```bash
"$S/ugc.sh" blender "$S/ugc_prep.py" --in "<Item>/02_gerado/modelo.glb" --out "<Item>/03_roblox" --type hat --name <Item>
```

## Problemas comuns de modelo gerado por IA
- **Partes grudadas ou derretidas** (ex.: pompom fundido na touca): gere de novo com outra foto ou outro ângulo. Não dá para consertar com script.
- **Fundo ou chão incluído na malha**: recorte a foto antes de gerar.
- **Muitos pedaços soltos**: o `ugc_prep` junta tudo em 1 malha; o `ugc_check` aponta buracos.
- **Textura com luz e sombra "assadas"**: use `ugc-textura` (retexture com `--keep-uv` ou recolor).
