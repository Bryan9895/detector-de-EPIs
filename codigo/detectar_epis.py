"""Mostra detecções de EPIs por webcam ou arquivo com pesos treinados."""
import argparse
from collections import deque
from pathlib import Path
from time import perf_counter


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pesos", type=Path, required=True, help="Caminho do best.pt")
    p.add_argument("--fonte", default="0", help="Índice da webcam, imagem ou vídeo local")
    p.add_argument("--device", default="cpu")
    p.add_argument("--imgsz", type=int, default=416)
    p.add_argument("--conf", type=float, default=0.35)
    p.add_argument("--sem-janela", action="store_true", help="Processa sem exibir janela")
    p.add_argument("--max-frames", type=int, default=0, help="0 processa até o fim")
    a = p.parse_args()
    if not a.pesos.is_file() or a.pesos.suffix != ".pt":
        p.error("Informe um arquivo .pt local gerado pelo treinamento de EPIs.")
    if a.pesos.stem in {"yolo26n", "yolo11n", "yolov8n"}:
        p.error("Esses pesos gerais não foram treinados para EPIs. Use best.pt.")
    if not 0 <= a.conf <= 1 or a.imgsz < 32 or a.imgsz % 32 or a.max_frames < 0:
        p.error("Confira --conf, --imgsz (múltiplo de 32) e --max-frames.")
    fonte = int(a.fonte) if a.fonte.isdecimal() else Path(a.fonte).expanduser()
    if isinstance(fonte, Path) and not fonte.is_file():
        p.error("Arquivo de imagem/vídeo não encontrado.")

    import cv2
    from ultralytics import YOLO
    modelo = YOLO(str(a.pesos), task="detect")
    tempos = deque(maxlen=20)
    quadros = 0
    janela = "PIBIC Jr | Detector de EPIs"
    cap = None
    try:
        imagem = isinstance(fonte, Path) and fonte.suffix.lower() in {
            ".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"
        }
        if not imagem:
            cap = cv2.VideoCapture(fonte if isinstance(fonte, int) else str(fonte))
            if not cap.isOpened():
                raise SystemExit(f"Não consegui abrir a fonte: {a.fonte}")
            if isinstance(fonte, int):
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        while not a.max_frames or quadros < a.max_frames:
            inicio = perf_counter()
            if imagem:
                frame = cv2.imread(str(fonte))
                if frame is None:
                    raise SystemExit(f"Não consegui ler a imagem: {fonte}")
            else:
                ok, frame = cap.read()
                if not ok:
                    if isinstance(fonte, int):
                        raise SystemExit("Não consegui ler um quadro da webcam.")
                    break
            r = modelo.predict(frame, imgsz=a.imgsz, conf=a.conf,
                               device=a.device, verbose=False)[0]
            quadros += 1
            total = len(r.boxes) if r.boxes is not None else 0
            if a.sem_janela:
                print(f"Quadro {quadros}: {total} detecções")
                if total:
                    for b in r.boxes:
                        print(f"  {r.names[int(b.cls.item())]}: {b.conf.item():.2f}")
                if imagem:
                    break
                continue
            tela = r.plot()
            fps = len(tempos) / sum(tempos) if tempos else 0
            texto = f"Deteccoes: {total}" if imagem else f"Deteccoes: {total} | FPS: {fps:.1f}"
            cv2.putText(tela, texto, (12, 29), cv2.FONT_HERSHEY_SIMPLEX,
                        0.65, (0, 255, 255), 2)
            cv2.imshow(janela, tela)
            tecla = cv2.waitKey(0 if imagem else 1) & 0xFF
            tempos.append(max(perf_counter() - inicio, 1e-9))
            if imagem or tecla in (ord("q"), 27) or cv2.getWindowProperty(janela, cv2.WND_PROP_VISIBLE) < 1:
                break
    except KeyboardInterrupt:
        pass
    finally:
        if cap is not None:
            cap.release()
        if not a.sem_janela:
            cv2.destroyAllWindows()
    if not quadros:
        raise SystemExit("Nenhum quadro foi processado.")
    print(f"Quadros processados: {quadros}")


if __name__ == "__main__":
    main()

