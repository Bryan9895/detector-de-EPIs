# Detector de EPIs · Protótipo v0.1.0

O treinamento parte do **YOLO26n** e aprende as classes definidas no dataset escolhido. O **OpenCV** lê a câmera, foto ou vídeo e exibe os resultados do modelo. O protótipo mostra caixas, classes, confiança e FPS. Não é um sistema certificado: ausência de detecção não comprova ausência de EPI nem conformidade de uso.

## 1. Instale no Ubuntu

Execute os comandos na raiz do repositório:

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
~~~

Se o Ubuntu não incluir suporte a venv, instale o pacote `python3-venv`. A instalação acima usa a versão CPU do PyTorch; não precisa de placa de vídeo dedicada.

## 2. Execute o modelo

A branch não inclui pesos. Se já tiver o `best.pt` do pacote v0.1.0, copie-o para `modelos/best.pt`. Caso contrário, gere os pesos na seção 4. Com os pesos disponíveis, não é preciso baixar datasets para usar a webcam:

~~~bash
python codigo/detectar_epis.py --pesos modelos/best.pt --fonte 0 --imgsz 320
~~~

Para testar uma foto, troque `--fonte 0` por `--fonte caminho/da/foto.jpg`. Se a webcam padrão não for a certa, tente `--fonte 1`. O modelo é experimental; confira os resultados visualmente.

## 3. Audite os datasets

Baixe as exportações da [release datasets-v1](https://github.com/Bryan9895/detector-de-EPIs/releases/tag/datasets-v1), confirme as permissões de uso e descompacte cada ZIP numa pasta separada, fora do código. Passe o diretório que contém o `data.yaml` e as pastas `train`, `valid` (ou `val`) e, se existir, `test`.

~~~bash
python codigo/treinar_epis.py --auditar ~/datasets/epi-v3 ~/datasets/epi-v4
~~~

O relatório lista classes, caixas por divisão, imagens sem caixas e cópias exatas. O script para se uma imagem idêntica aparecer em divisões diferentes ou se uma anotação for inválida. Ele não encontra imagens parecidas ou reencodificadas: revise amostras manualmente, sobretudo fotos sem caixas e imagens que vieram do mesmo vídeo. Não junte os seis ZIPs: versões podem repetir imagens ou discordar nos IDs. Escolha uma exportação que contenha as classes que você quer demonstrar e tenha exemplos no treino e na validação.

### Exportação usada para a primeira versão

Use a exportação v4 de [Personal Protective Equipment (Roboflow)](https://universe.roboflow.com/rafi-akbar-wmhre/personal-protective-equipment-ncp9n/dataset/4), indicada como CC BY 4.0 na própria exportação. Classes: botas, luvas, capacete, pessoa e colete. Não inclui óculos. O ZIP usado foi `Personal.Protective.Equipment.v4i.yolo26.zip` e passou na conferência do SHA-256 (`a85fe9a8217640bdd06e7838fecf0359de74423e9d7cb5408c221108a1359072`). A exportação original continha fotos idênticas em mais de uma divisão. Para reproduzir a limpeza sem tocar nos originais:

~~~bash
python codigo/limpar_dataset.py ~/datasets/epi-v4 ~/datasets/epi-v4-limpo
~~~

A cópia descartou 15 duplicatas exatas e preservou primeiro o teste, depois a validação e por último o treino. Ficaram 1.446 imagens de treino, 420 de validação e 211 de teste. Luvas são a classe menos frequente no treino (91 caixas, contra 2.110 de botas); observe esse desbalanceamento na avaliação. A auditoria não exclui imagens quase iguais entre as divisões.

## 4. Faça o primeiro treino

Um teste rápido de instalação (1 época, não serve para julgar qualidade):

~~~bash
python codigo/treinar_epis.py ~/datasets/epi-v4-limpo --epocas 1 --imgsz 320 --lote 2
~~~

Primeiro treino para avaliar o protótipo:

~~~bash
python codigo/treinar_epis.py ~/datasets/epi-v4-limpo --epocas 20 --imgsz 416 --lote 4 --device cpu
~~~

Troque o caminho pelo dataset que passou na auditoria. O programa imprime o caminho do `best.pt` e do `results.csv`; se já houver execução anterior, a pasta pode ganhar um número. Use o caminho **impresso pelo treino que você quer testar**. A primeira execução baixa os pesos iniciais oficiais. Não confunda `yolo26n.pt` (genérico) com `best.pt` (treinado para o dataset).

## 5. Abra o detector

~~~bash
python codigo/detectar_epis.py --pesos modelos/treino-epis/weights/best.pt --fonte 0
~~~

`0` é a webcam padrão. Para imagem ou vídeo, passe `--fonte caminho/do/arquivo`. Pressione **Q** ou **Esc** para sair. Em terminal sem interface gráfica, use `--sem-janela --max-frames 30` para receber as detecções em texto. Use pesos de fonte confiável e, idealmente, os gerados por você.

## Ajustes para o IdeaPad (i3, 8 GB de RAM, sem GPU dedicada)

| Configuração | Por que comecei por ela |
|---|---|
| YOLO26n + CPU | A variante nano é a menor da família. CPU evita depender de uma GPU dedicada. |
| Entrada 416 px | Meio-termo inicial: tende a custar menos que 640 px e preservar mais detalhes que 320 px. Se o FPS ficar ruim, compare com 320. Se perder itens pequenos, experimente 480. |
| Webcam solicitada em 640×480 | Evita capturar em resolução muito alta sem necessidade; a câmera pode negociar outra resolução. |
| Lote 4 no treino; workers 0 | Limita o uso de memória e evita processos extras de carregamento nesse notebook. Se faltar RAM, use lote 2, depois 1. |
| 20 épocas no primeiro treino | Dá uma referência inicial sem assumir que treinar por mais tempo vai melhorar. Use as métricas de validação para decidir se vale continuar. |
| Confiança 0,35 na detecção | Ponto de partida para mostrar as caixas. Aumente se aparecerem detecções erradas demais; diminua se itens verdadeiros sumirem e confira também os erros. |

Esses valores são um ponto de partida, não um benchmark do teu notebook. Para escolher entre 320, 416 e 480, repita o **mesmo vídeo**, com os **mesmos pesos, confiança e iluminação**; compare o FPS exibido depois de aquecer e conte erros em cenas com itens pequenos, distantes ou pouco iluminados. O FPS mostrado inclui leitura, modelo e desenho da janela. Para uma comparação mais precisa, deixe a janela aberta e rode o mesmo arquivo do começo, sem mudar outros aplicativos ou configurações entre medições. A qualidade do treino deve ser avaliada à parte, pelas métricas de validação e por imagens que o modelo não viu.

Referência da API: [Ultralytics YOLO26](https://docs.ultralytics.com/pt/models/yolo26) e [treino com dataset próprio](https://docs.ultralytics.com/pt/modes/train).


## Avaliação separada do treino

Com os datasets disponíveis, rode no conjunto de **validação** ao comparar parâmetros. Guarde o **teste** para medir a configuração escolhida:

~~~bash
python codigo/treinar_epis.py ~/datasets/epi-v4-limpo --avaliar-pesos modelos/best.pt --split val --imgsz 416
python codigo/treinar_epis.py ~/datasets/epi-v4-limpo --avaliar-pesos modelos/best.pt --split test --imgsz 320
~~~

Observe o *recall* por classe (quantos EPIs realmente presentes foram encontrados) e o mAP50–95 (qualidade média da detecção e da posição das caixas). Nunca use só o FPS para escolher.

Se a câmera engasgar no notebook, você pode comparar o uso de 2 e 4 threads, mantendo o resto igual. Exemplo com 2:

~~~bash
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 python codigo/detectar_epis.py --pesos modelos/best.pt --fonte 0 --imgsz 320
~~~
