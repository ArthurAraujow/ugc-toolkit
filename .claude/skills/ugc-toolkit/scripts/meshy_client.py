"""Cliente da API do Meshy (foto -> 3D, retextura, remesh), só com a biblioteca padrão do Python.
Roda com o Python do Blender:  ugc.sh py meshy_client.py <comando> [opções]
Precisa da variável MESHY_API_KEY (chave em https://www.meshy.ai/developers/keys, plano pago com créditos).

Comandos:
  balance
  image-to-3d --image foto.png --out PASTA [--polycount 4000] [--pbr] [--texture-prompt "..."]
              [--smart] [--formats glb,fbx]                 (~30 créditos com textura 2K; --smart: meshy-t2.5)
  retexture   --model modelo.glb --out PASTA (--prompt "..." | --style-image ref.png) [--keep-uv] [--pbr]
                                                            (~10 créditos)
  remesh      --model modelo.glb --out PASTA [--polycount 3800] (~5 créditos)
  get         --kind image-to-3d|retexture|remesh --id TASK --out PASTA   (baixa uma tarefa já criada)
Não reenvie um comando após erro de rede: cheque a tarefa com 'get' (a API não tem idempotência)."""
import argparse, base64, json, mimetypes, os, sys, time, urllib.request, urllib.error

API = "https://api.meshy.ai/openapi/v1"


def key():
    k = os.environ.get("MESHY_API_KEY", "").strip()
    if not k:
        sys.exit("ERRO: defina MESHY_API_KEY (crie em https://www.meshy.ai/developers/keys).")
    return k


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": f"Bearer {key()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"{}"), r.headers
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:500]
        hint = {401: "chave inválida", 402: "sem créditos / plano grátis não usa API",
                429: "limite de requisições, espere", 400: "parâmetro inválido"}.get(e.code, "")
        sys.exit(f"ERRO HTTP {e.code} {hint}: {msg}")


def data_uri(path, octet=False):
    mime = "application/octet-stream" if octet else (mimetypes.guess_type(path)[0] or "image/png")
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def src(path_or_url, octet=False):
    return path_or_url if path_or_url.startswith(("http://", "https://")) else data_uri(path_or_url, octet)


def wait(kind, tid):
    t0 = time.time(); last = None
    while True:
        task, hdr = call("GET", f"/{kind}/{tid}")
        st, pr = task.get("status"), task.get("progress", 0)
        if (st, pr) != last:
            print(f"  [{int(time.time()-t0):4d}s] {st} {pr}%", flush=True); last = (st, pr)
        if st == "SUCCEEDED":
            return task
        if st in ("FAILED", "CANCELED"):
            sys.exit(f"Tarefa {st}: {task.get('task_error')}")
        if time.time() - t0 > 3600:
            sys.exit(f"Tempo esgotado. Tarefa {tid} continua no Meshy; baixe depois com: get --kind {kind} --id {tid}")
        time.sleep(float(hdr.get("Retry-After") or 5))


def download(task, out):
    os.makedirs(out, exist_ok=True)
    saved = []
    def dl(url, name):
        p = os.path.join(out, name)
        urllib.request.urlretrieve(url, p); saved.append(p)
    for fmt, url in (task.get("model_urls") or {}).items():
        if url and fmt in ("glb", "fbx", "obj", "mtl"):
            dl(url, f"modelo.{fmt}")
    for i, tex in enumerate(task.get("texture_urls") or []):
        for kind, url in tex.items():
            if url:
                dl(url, f"textura_{kind}{'' if i == 0 else '_' + str(i)}.png")
    if task.get("thumbnail_url"):
        dl(task["thumbnail_url"], "thumbnail.png")
    with open(os.path.join(out, "meshy_task.json"), "w", encoding="utf-8") as f:
        json.dump(task, f, indent=2)
    print(f"\nTarefa {task['id']} ({task.get('consumed_credits', '?')} créditos). Arquivos:")
    for p in saved:
        print("  " + p)
    print("Os links do Meshy expiram em ~3 dias; os arquivos acima já estão salvos.")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("balance")
    i = sub.add_parser("image-to-3d")
    i.add_argument("--image", required=True); i.add_argument("--out", required=True)
    i.add_argument("--polycount", type=int, default=None); i.add_argument("--pbr", action="store_true")
    i.add_argument("--texture-prompt"); i.add_argument("--smart", action="store_true")
    i.add_argument("--formats", default="glb,fbx")
    r = sub.add_parser("retexture")
    r.add_argument("--model", required=True); r.add_argument("--out", required=True)
    r.add_argument("--prompt"); r.add_argument("--style-image"); r.add_argument("--keep-uv", action="store_true")
    r.add_argument("--pbr", action="store_true")
    m = sub.add_parser("remesh")
    m.add_argument("--model", required=True); m.add_argument("--out", required=True)
    m.add_argument("--polycount", type=int, default=3800)
    g = sub.add_parser("get")
    g.add_argument("--kind", required=True, choices=["image-to-3d", "retexture", "remesh"])
    g.add_argument("--id", required=True); g.add_argument("--out", required=True)
    a = p.parse_args()

    if a.cmd == "balance":
        print(call("GET", "/balance")[0]); return
    if a.cmd == "get":
        download(wait(a.kind, a.id), a.out); return
    if a.cmd == "image-to-3d":
        body = {"image_url": src(a.image), "should_texture": True, "enable_pbr": a.pbr,
                "target_formats": a.formats.split(","), "origin_at": "center"}
        if a.smart:
            body.update(model_type="smart-topology", ai_model="meshy-t2.5")
        if a.polycount:
            body.update(should_remesh=True, topology="triangle", target_polycount=a.polycount)
        if a.texture_prompt:
            body["texture_prompt"] = a.texture_prompt
        kind = "image-to-3d"
    elif a.cmd == "retexture":
        if not (a.prompt or a.style_image):
            sys.exit("Use --prompt ou --style-image")
        body = {"model_url": src(a.model, octet=True), "enable_original_uv": a.keep_uv,
                "enable_pbr": a.pbr, "target_formats": ["glb", "fbx"]}
        if a.style_image:
            body["image_style_url"] = src(a.style_image)
        else:
            body["text_style_prompt"] = a.prompt
        kind = "retexture"
    else:
        body = {"model_url": src(a.model, octet=True), "target_formats": ["glb", "fbx"],
                "topology": "triangle", "target_polycount": a.polycount}
        kind = "remesh"
    res, _ = call("POST", f"/{kind}", body)
    tid = res.get("result")
    print(f"Tarefa criada: {kind} {tid}")
    download(wait(kind, tid), a.out)


if __name__ == "__main__":
    main()
