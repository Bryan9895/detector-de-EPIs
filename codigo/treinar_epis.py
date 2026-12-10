"""Audita uma exportação YOLO de EPIs e treina um YOLO26n."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import math

import yaml

RAIZ = Path(__file__).resolve().parents[1]
EXTENSOES = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def preparar(pasta):
    pasta = pasta.resolve()
    config = yaml.safe_load((pasta / "data.yaml").read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("data.yaml inválido.")
    nomes = config.get("names")
    if isinstance(nomes, dict):
        if set(nomes) != set(range(len(nomes))):
            raise ValueError("Os IDs de classe devem começar em 0 e ser consecutivos.")
        nomes = [nomes[i] for i in range(len(nomes))]
    if (not isinstance(nomes, list) or not nomes
            or not all(isinstance(n, str) and n.strip() for n in nomes)
            or len(set(nomes)) != len(nomes)
            or config.get("nc", len(nomes)) != len(nomes)):
        raise ValueError("Confira os nomes, IDs e número de classes em data.yaml.")

    saida = {"path": str(pasta), "names": nomes}
    hashes = {}
    print("Classes:", ", ".join(f"{i}: {n}" for i, n in enumerate(nomes)), flush=True)
    for chave, opcoes in {"train": ["train"], "val": ["valid", "val"], "test": ["test"]}.items():
        dirs = [pasta / nome / "images" for nome in opcoes
                if (pasta / nome / "images").is_dir()]
        if not dirs:
            if chave == "test":
                continue
            raise ValueError(f"Pasta images ausente para a divisão {chave}.")
        if len(dirs) != 1:
            raise ValueError(f"Divisão ambígua para {chave}: mantenha apenas uma.")
        imagens = dirs[0]
        labels = imagens.parent / "labels"
        arquivos = sorted(p for p in imagens.rglob("*") if p.is_file()
                          and p.suffix.lower() in EXTENSOES)
        if not arquivos or not labels.is_dir():
            raise ValueError(f"Divisão {chave} sem imagens ou pasta labels.")
        contagem = Counter()
        sem_caixas = 0
        repetidas = 0
        for img in arquivos:
            h = sha256(img.read_bytes()).digest()
            anterior = hashes.setdefault(h, (chave, img))
            if anterior[0] != chave:
                raise ValueError(f"Imagem idêntica em duas divisões: {anterior[1]} e {img}.")
            repetidas += anterior[1] != img
            txt = labels / img.relative_to(imagens).with_suffix(".txt")
            linhas = txt.read_text(encoding="utf-8-sig").splitlines() if txt.is_file() else []
            tem_caixa = False
            for numero, linha in enumerate(linhas, 1):
                if not linha.strip():
                    continue
                try:
                    classe, *coordenadas = linha.split()
                    idx = int(classe)
                    x, y, w, h = [float(c) for c in coordenadas]
                    if (not 0 <= idx < len(nomes)
                            or not all(math.isfinite(v) and 0 <= v <= 1 for v in (x, y, w, h))
                            or not (w > 0 and h > 0)):
                        raise ValueError
                except ValueError:
                    raise ValueError(f"Anotação YOLO inválida: {txt}:{numero}") from None
                contagem[idx] += 1
                tem_caixa = True
            sem_caixas += not tem_caixa
        if chave != "test" and not contagem:
            raise ValueError(f"Divisão {chave} sem nenhuma caixa anotada.")
        saida[chave] = imagens.relative_to(pasta).as_posix()
        resumo = ", ".join(f"{n}={contagem[i]}" for i, n in enumerate(nomes))
        print(f"{chave}: {len(arquivos)} imagens; {sem_caixas} sem caixa; "
              f"{repetidas} cópias exatas na própria divisão. {resumo}", flush=True)
        faltando = [n for i, n in enumerate(nomes) if not contagem[i]]
        if faltando:
            print(f"Aviso ({chave}): classes sem exemplos: {', '.join(faltando)}", flush=True)
    return saida


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("datasets", nargs="+", type=Path, help="Pastas extraídas contendo data.yaml")
    p.add_argument("--auditar", action="store_true", help="Só inspecionar; pode passar várias pastas")
    p.add_argument("--avaliar-pesos", type=Path, help="Avalia um best.pt sem treinar")
    p.add_argument("--split", choices=("val", "test"), default="test")
    p.add_argument("--epocas", type=int, default=20)
    p.add_argument("--imgsz", type=int, default=416)
    p.add_argument("--lote", type=int, default=4)
    p.add_argument("--device", default="cpu", help="cpu ou 0 para GPU compatível")
    a = p.parse_args()
    if a.auditar and a.avaliar_pesos:
        p.error("Escolha --auditar ou --avaliar-pesos.")
    if a.avaliar_pesos and (not a.avaliar_pesos.is_file() or a.avaliar_pesos.suffix != ".pt"):
        p.error("Informe um best.pt local.")
    if not a.auditar and len(a.datasets) != 1:
        p.error("Use um dataset por treino; não misture versões sem revisar classes e duplicatas.")
    if a.epocas < 1 or a.imgsz < 32 or a.imgsz % 32 or a.lote < 1:
        p.error("Use épocas e lote positivos e imgsz múltiplo de 32.")
    configs = []
    falhas = 0
    for pasta in a.datasets:
        print(f"\nDataset: {pasta}", flush=True)
        try:
            configs.append(preparar(pasta))
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"Não passou na auditoria: {exc}", flush=True)
            falhas += 1
    if falhas:
        raise SystemExit(1)
    if a.auditar:
        return
    from ultralytics import YOLO, settings
    settings.update({"sync": False})
    from tempfile import TemporaryDirectory

    pasta_modelos = RAIZ / "modelos"
    pasta_modelos.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="epi-yaml-") as tmp:
        arquivo = Path(tmp) / "dataset.yaml"
        arquivo.write_text(yaml.safe_dump(configs[0], allow_unicode=True), encoding="utf-8")
        if a.avaliar_pesos:
            if a.split not in configs[0]:
                p.error(f"O dataset não tem a divisão {a.split}.")
            treinado = YOLO(str(a.avaliar_pesos))
            classes = treinado.names
            if isinstance(classes, dict):
                classes = [classes[i] for i in sorted(classes)]
            if classes != configs[0]["names"]:
                p.error("Classes dos pesos e do dataset não coincidem na mesma ordem.")
            treinado.val(data=str(arquivo), split=a.split,
                                          imgsz=a.imgsz, batch=a.lote,
                                          device=a.device, workers=0, plots=False,
                                          project=str(pasta_modelos), name=f"avaliacao-{a.split}")
            return
        pesos = pasta_modelos / "yolo26n.pt"
        modelo = YOLO(str(pesos) if pesos.is_file() else "yolo26n.pt")
        modelo.train(data=str(arquivo), epochs=a.epocas, imgsz=a.imgsz, batch=a.lote,
                     device=a.device, workers=0, seed=42, plots=False,
                     project=str(pasta_modelos), name="treino-epis")
        melhor = Path(modelo.trainer.best)
        if not melhor.is_file():
            raise SystemExit("O treino terminou sem gravar best.pt.")
        print(f"\nPesos: {melhor}")
        dados = Path(modelo.trainer.save_dir) / "results.csv"
        print(f"Métricas do treino e validação: {dados}")


if __name__ == "__main__":
    main()

