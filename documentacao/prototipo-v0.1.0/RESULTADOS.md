# Resultados da primeira versão

## Treino executado

- Modelo inicial: YOLO26n pré-treinado; CPU, 4 threads configuradas via OMP/MKL, resolução 320, lote 4, 3 épocas, workers 0, semente 42.
- Dataset: Personal Protective Equipment v4. Cópia limpa com 1.446 imagens de treino, 420 de validação e 211 de teste.
- Ambiente: execução em nuvem, PyTorch 2.15.0+cpu, Ultralytics 8.4.231 e OpenCV 5.1.0.95. Não mede o FPS do Lenovo.
- O arquivo metricas-treino.csv registra as épocas e a validação de cada época.

## Teste separado do treinamento (320 px)

| Classe | Imagens | Objetos anotados | Precisão | Recall | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|---:|---:|
| all | 211 | 916 | 0.903 | 0.791 | 0.872 | 0.642 |
| boots | 145 | 300 | 0.957 | 0.867 | 0.936 | 0.647 |
| gloves | 9 | 13 | 0.777 | 0.535 | 0.652 | 0.443 |
| helmet | 150 | 164 | 0.957 | 0.819 | 0.928 | 0.666 |
| human | 151 | 194 | 0.881 | 0.842 | 0.9 | 0.738 |
| vest | 189 | 245 | 0.941 | 0.89 | 0.946 | 0.716 |

As métricas acima são calculadas pelo Ultralytics no split test; não significam que o sistema acerte essa fração em qualquer cenário. A detecção por OpenCV foi executada em uma foto e oito quadros de vídeo, sem interface gráfica. A webcam e o FPS do notebook ainda não foram testados.

Os pesos best.pt foram gerados pelo treinamento acima e não estão versionados nesta branch. Para reproduzir, siga o [guia](GUIA.md). Protótipo de pesquisa, não indicado para liberar acesso ou verificar conformidade de segurança automaticamente.
