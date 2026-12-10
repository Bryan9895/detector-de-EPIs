"""Copia um Roboflow YOLO extraído eliminando fotos byte a byte idênticas."""
import argparse
from hashlib import sha256
from pathlib import Path
from shutil import copy2

from treinar_epis import EXTENSOES, preparar


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("origem", type=Path)
    p.add_argument("destino", type=Path, help="Uma nova pasta que ainda não existe")
    a = p.parse_args()
    origem, dest = a.origem.resolve(), a.destino.resolve()
    if dest.is_relative_to(origem) or dest.exists() or not (origem / "data.yaml").is_file():
        p.error("Informe um dataset com data.yaml e um destino novo fora dele.")
    divisao_val = [d for d in ("valid", "val") if (origem / d / "images").is_dir()]
    if len(divisao_val) != 1 or not (origem / "train" / "images").is_dir():
        p.error("O dataset precisa de train e uma única pasta valid ou val.")
    dest.mkdir(parents=True, exist_ok=False)
    copy2(origem / "data.yaml", dest / "data.yaml")
    for pth in origem.glob("README*"):
        if pth.is_file():
            copy2(pth, dest / pth.name)
    vistos = set()
    # Se a mesma imagem estiver em mais de um split, preserve o teste antes da validação e do treino.
    for split in ("test", divisao_val[0], "train"):
        fonte = origem / split / "images"
        if not fonte.is_dir():
            continue
        fonte_labels = origem / split / "labels"
        if not fonte_labels.is_dir():
            raise SystemExit(f"Faltou a pasta labels em {split}. Confira a exportação.")
        for d in ("images", "labels"):
            (dest / split / d).mkdir(parents=True)
        removidas = 0
        for img in sorted(fonte.rglob("*")):
            if not img.is_file() or img.suffix.lower() not in EXTENSOES:
                continue
            h = sha256(img.read_bytes()).digest()
            if h in vistos:
                removidas += 1
                continue
            vistos.add(h)
            relativo = img.relative_to(fonte)
            novo = dest / split / "images" / relativo
            novo.parent.mkdir(parents=True, exist_ok=True)
            copy2(img, novo)
            rotulo = relativo.with_suffix(".txt")
            original = fonte_labels / rotulo
            if original.is_file():
                novo = dest / split / "labels" / rotulo
                novo.parent.mkdir(parents=True, exist_ok=True)
                copy2(original, novo)
        print(f"{split}: {removidas} cópias exatas omitidas.", flush=True)
    try:
        preparar(dest)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"A cópia não passou na auditoria: {exc}") from exc
    print(f"Cópia auditada: {dest}")


if __name__ == "__main__":
    main()

