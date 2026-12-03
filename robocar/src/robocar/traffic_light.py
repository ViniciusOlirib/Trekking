
## Importando as Bibliotecas ## 
import cv2
import numpy as np
import argparse
import time

# ============================================================
# ROBOCAR RACE 2026
# Detector de semáforo - Webcam USB
# @author: Vitor Augusto Tibério - vitortiberio@usp.br
# ============================================================

# ============================================================
# Definição dos parâmetros de detecção
# ============================================================

# Faixas HSV iniciais (OpenCV: H = 0.179)
#
# H (Hue): tonalidade da cor.
# S (Saturation): saturação da cor.
# V (Value): intensidade luminosa.
#
# O vermelho possui duas faixas porque a componente H
# é circular no espaço HSV.

## PRECISA TESTAR NA CÂMERA QUE VAI USAR NO ROBÔ PRA VER SE O INTERVALO DO HSV TÁ CORRETO!!!!!!!!

FAIXAS_HSV = {
    "VERMELHO": [
        (np.array([0, 120, 130]), np.array([10, 255, 255])),
        (np.array([170, 120, 130]), np.array([179, 255, 255])),
    ],
    "AMARELO": [
        (np.array([16, 120, 130]), np.array([35, 255, 255])),
    ],
    "VERDE": [
        (np.array([36, 100, 100]), np.array([85, 255, 255])),
    ],
}

# Cores utilizadas para desenhar as bounding boxes.
# O OpenCV utiliza o formato BGR.

CORES_BGR = {
    "VERMELHO": (0, 0, 255),
    "AMARELO": (0, 255, 255),
    "VERDE": (0, 255, 0),
}

# ------------------------------------------------------------
# Parâmetros temporais
# ------------------------------------------------------------

# Quantidade de frames consecutivos necessários para confirmar cada uma das cores do semáforo.
#
# O amarelo exige apenas um frame porque sua duração
# é relativamente curta.
#
# O verde exige três frames para evitar que uma
# detecção isolada autorize a largada.

FRAMES_VERMELHO = 5
FRAMES_AMARELO = 1
FRAMES_VERDE = 3

# Tempo máximo entre duas transições.
#
# Se o amarelo ou o verde não forem encontrados
# dentro desse intervalo, a máquina será reiniciada.
#
# Esse valor é experimental.
TEMPO_MAX_TRANSICAO = 30.0

# ------------------------------------------------------------
# Parâmetros geométricos
# ------------------------------------------------------------

# Área mínima dos contornos em pixels quadrados.
AREA_MINIMA = 150

# Circularidade mínima aceita.
#
# C = 4*pi*A/P²
#
# Para um círculo perfeito, C = 1.
CIRCULARIDADE_MINIMA = 0.65

# Relação largura/altura permitida.
PROPORCAO_MINIMA = 0.70
PROPORCAO_MAXIMA = 1.40

# Tolerância de deslocamento entre frames.
#
# Permite pequenas variações da posição das
# regiões detectadas pela webcam.
FATOR_TOLERANCIA_POSICAO = 0.75


# ============================================================
# Definindo as funções auxiliares
# ============================================================

def detectar_regioes(hsv, cor, area_minima=AREA_MINIMA):
    '''
    Função que detecta as cores do semáforo.

    Etapas:
        1. Segmentação por limiares HSV.
        2. Abertura e fechamento morfológicos.
        3. Identificação dos contornos.
        4. Filtragem por área, circularidade e proporção.
        5. Armazenamento das regiões candidatas.

    Retorno:
        Lista de regiões ordenadas por área.
    '''

    # Inicializa uma máscara binária.
    mascara = np.zeros(
        hsv.shape[:2],
        dtype=np.uint8
    )

    # Percorre os intervalos HSV da cor desejada.
    for minimo, maximo in FAIXAS_HSV[cor]:

        mascara_parcial = cv2.inRange(
            hsv,
            minimo,
            maximo
        )

        # Combina as máscaras com a operação OR.
        mascara = cv2.bitwise_or(
            mascara,
            mascara_parcial
        )

    # Elemento estruturante elíptico.
    # Ajuda a preservar regiões aproximadamente circulares.
    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (5, 5)
    )

    # Realiza a operação de abertura.
    # Abertura = erosão seguida de dilatação.
    # Remove pequenas regiões isoladas.
    mascara = cv2.morphologyEx(
        mascara,
        cv2.MORPH_OPEN,
        kernel
    )

    # Realiza a operação de fechamento.
    # Fechamento = dilatação seguida de erosão.
    # Preenche pequenos espaços internos.
    mascara = cv2.morphologyEx(
        mascara,
        cv2.MORPH_CLOSE,
        kernel
    )

    # Identifica os contornos externos.
    contornos, _ = cv2.findContours(
        mascara,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    regioes = []

    for contorno in contornos:

        # Calcula a área do contorno.
        area = cv2.contourArea(contorno)

        if area < area_minima:
            continue

        # Calcula o perímetro.
        perimetro = cv2.arcLength(
            contorno,
            True
        )

        if perimetro <= 0:
            continue

        # Calcula a circularidade:
        #
        # C = 4*pi*A/P²
        #
        # A: área do contorno.
        # P: perímetro do contorno.
        circularidade = (
            4 * np.pi * area / (perimetro ** 2)
        )

        # Obtém o retângulo delimitador.
        x, y, w, h = cv2.boundingRect(contorno)

        # Calcula a relação largura/altura.
        proporcao = w / max(h, 1)

        # Filtra candidatos aproximadamente circulares.
        if circularidade < CIRCULARIDADE_MINIMA:
            continue

        # Descarta objetos muito alongados.
        if not (
            PROPORCAO_MINIMA
            <= proporcao
            <= PROPORCAO_MAXIMA
        ):
            continue

        # Calcula o centro geométrico.
        centro_x = x + w / 2
        centro_y = y + h / 2

        # Estima o diâmetro da região.
        diametro = (w + h) / 2

        regioes.append({
            "cor": cor,
            "centro": (centro_x, centro_y),
            "bbox": (x, y, w, h),
            "area": area,
            "diametro": diametro,
            "circularidade": circularidade,
        })

    # Ordena os candidatos pela área.
    regioes.sort(
        key=lambda regiao: regiao["area"],
        reverse=True
    )

    return regioes


def distancia_centros(regiao_1, regiao_2):
    '''
    Calcula a distância euclidiana entre os centros
    de duas regiões detectadas.
    '''

    x1, y1 = regiao_1["centro"]
    x2, y2 = regiao_2["centro"]

    return np.sqrt(
        (x2 - x1) ** 2 +
        (y2 - y1) ** 2
    )


def encontrar_regiao_proxima(regioes, referencia):
    '''
    Procura uma região próxima de uma referência.

    Essa função permite acompanhar a mesma lâmpada
    em frames consecutivos.

    Retorno:
        Região mais próxima ou None.
    '''

    if referencia is None:
        return None

    candidatos = []

    for regiao in regioes:

        distancia = distancia_centros(
            regiao,
            referencia
        )

        # Define a tolerância de deslocamento.
        tolerancia = max(
            8,
            FATOR_TOLERANCIA_POSICAO *
            referencia["diametro"]
        )

        if distancia > tolerancia:
            continue

        # Verifica a semelhança dos diâmetros.
        razao_diametros = (
            regiao["diametro"] /
            max(referencia["diametro"], 1)
        )

        if not 0.6 <= razao_diametros <= 1.6:
            continue

        candidatos.append(
            (distancia, regiao)
        )

    if not candidatos:
        return None

    # Retorna o candidato mais próximo.
    return min(
        candidatos,
        key=lambda item: item[0]
    )[1]


def candidato_abaixo(regioes, referencia, distancia_esperada=None):
    '''
    Procura uma região aproximadamente abaixo de outra.

    Verificações:
        1. Posição vertical.
        2. Alinhamento horizontal.
        3. Semelhança dos diâmetros.
        4. Espaçamento entre as lâmpadas.

    Retorno:
        Região mais compatível ou None.
    '''

    if referencia is None:
        return None

    x_ref, y_ref = referencia["centro"]
    diametro_ref = referencia["diametro"]

    candidatos = []

    for regiao in regioes:

        x, y = regiao["centro"]
        diametro = regiao["diametro"]

        dx = abs(x - x_ref)
        dy = y - y_ref

        # A próxima lâmpada deve estar abaixo.
        if dy <= 0:
            continue

        # Limita o desalinhamento horizontal.
        tolerancia_x = max(
            15,
            diametro_ref
        )

        if dx > tolerancia_x:
            continue

        # Exige diâmetros aproximadamente semelhantes.
        razao = diametro / max(diametro_ref, 1)

        if not 0.4 <= razao <= 2.5:
            continue

        if distancia_esperada is None:

            # Busca inicial com tolerância ampla.
            if not (
                0.6 * diametro_ref
                <= dy
                <= 6.0 * diametro_ref
            ):
                continue

            erro = (
                dx / max(diametro_ref, 1)
                + abs(dy - 2.0 * diametro_ref)
                / max(diametro_ref, 1)
            )

        else:

            # Utiliza a distância observada
            # entre vermelho e amarelo.
            if distancia_esperada <= 0:
                continue

            if not (
                0.5 * distancia_esperada
                <= dy
                <= 1.5 * distancia_esperada
            ):
                continue

            erro = (
                dx / max(diametro_ref, 1)
                + abs(dy - distancia_esperada)
                / distancia_esperada
            )

        candidatos.append(
            (erro, regiao)
        )

    if not candidatos:
        return None

    # Retorna o candidato com menor erro geométrico.
    return min(
        candidatos,
        key=lambda item: item[0]
    )[1]


# ============================================================
# Definição das classes
# ============================================================

class ControleLargada:
    '''
    Classe que controla a partida do Robô.

    Implementa uma máquina de estados finitos:

        AGUARDANDO_VERMELHO
                |
                v
        AGUARDANDO_AMARELO
                |
                v
        AGUARDANDO_VERDE
                |
                v
        LARGADA_AUTORIZADA

    A validação utiliza:
        - Cor detectada.
        - Posição da região.
        - Geometria aproximada.
        - Confirmação temporal.

    A autorização é apenas lógica.
    Nenhum motor é acionado nesta versão.
    '''

    def __init__(self):
        self.resetar()

    def resetar(self):
        '''
        Reinicia completamente a máquina de estados.

        Todas as referências espaciais e temporais
        da sequência anterior são eliminadas.

        Após pressionar R, o sistema deve observar
        novamente a sequência desde o vermelho.
        '''

        # Estado inicial da máquina.
        self.estado = "AGUARDANDO_VERMELHO"

        # Contador de frames válidos.
        self.contador = 0

        # Referências espaciais das lâmpadas.
        self.vermelho = None
        self.amarelo = None
        self.verde = None

        # Região selecionada no frame atual.
        self.regiao_atual = None

        # Autorização de largada.
        self.largada_autorizada = False

        # Instante em que o verde foi confirmado.
        self.inicio_verde = None

        # Controle de timeout e mensagens.
        self.ultimo_instante = time.monotonic()
        self.ultimo_diagnostico = 0.0

        print("[INFO] Detector reiniciado.")
        print("[INFO] Aguardando novo ciclo do semaforo.")

    def diagnostico(self, mensagem):
        '''
        Exibe mensagens de diagnóstico com um
        intervalo mínimo de um segundo.

        Evita imprimir informações a cada frame.
        '''

        agora = time.monotonic()

        if agora - self.ultimo_diagnostico >= 1.0:

            print("[DEBUG]", mensagem)

            self.ultimo_diagnostico = agora

    def atualizar(self, deteccoes):
        '''
        Atualiza a máquina de estados a cada frame.

        As regiões detectadas são analisadas
        considerando a sequência do semáforo.

        A presença de outras regiões coloridas
        fora da posição esperada não impede
        automaticamente a transição.
        '''

        if self.largada_autorizada:
            return

        agora = time.monotonic()
        self.regiao_atual = None

        vermelhos = deteccoes["VERMELHO"]
        amarelos = deteccoes["AMARELO"]
        verdes = deteccoes["VERDE"]

        # ----------------------------------------------------
        # Controle do tempo máximo entre transições
        # ----------------------------------------------------

        # O timeout não é aplicado enquanto o sistema
        # está procurando o primeiro vermelho.
        if self.estado != "AGUARDANDO_VERMELHO":

            intervalo = agora - self.ultimo_instante

            if intervalo > TEMPO_MAX_TRANSICAO:

                print("[AVISO] Tempo maximo excedido.")
                self.resetar()
                return

        # ----------------------------------------------------
        # ESTADO 1: AGUARDANDO VERMELHO
        # ----------------------------------------------------

        if self.estado == "AGUARDANDO_VERMELHO":

            # Se ainda não existe uma referência espacial,
            # seleciona o maior candidato vermelho.
            if self.vermelho is None:

                candidato = (
                    vermelhos[0]
                    if vermelhos else None
                )

            else:

                # Verifica se a região permanece
                # aproximadamente na mesma posição.
                candidato = encontrar_regiao_proxima(
                    vermelhos,
                    self.vermelho
                )

            if candidato is not None:

                self.vermelho = candidato
                self.regiao_atual = candidato
                self.contador += 1

            else:

                # A detecção precisa ser consecutiva.
                self.contador = 0
                self.vermelho = None

            if self.contador >= FRAMES_VERMELHO:

                print("[INFO] VERMELHO CONFIRMADO")
                print("[INFO] Aguardando amarelo...")

                self.estado = "AGUARDANDO_AMARELO"
                self.contador = 0
                self.ultimo_instante = agora

        # ----------------------------------------------------
        # ESTADO 2: AGUARDANDO AMARELO
        # ----------------------------------------------------

        elif self.estado == "AGUARDANDO_AMARELO":

            # Procura uma região amarela abaixo
            # da referência vermelha.
            candidato = candidato_abaixo(
                amarelos,
                self.vermelho
            )

            if candidato is not None:

                self.amarelo = candidato
                self.regiao_atual = candidato
                self.contador += 1

            else:

                self.contador = 0

                # Mensagem de diagnóstico caso o amarelo
                # exista na imagem, mas seja rejeitado.
                if amarelos:

                    self.diagnostico(
                        "Amarelo encontrado, mas fora "
                        "da geometria esperada."
                    )

            if self.contador >= FRAMES_AMARELO:

                print("[INFO] AMARELO CONFIRMADO")
                print("[INFO] Aguardando verde...")

                self.estado = "AGUARDANDO_VERDE"
                self.contador = 0
                self.ultimo_instante = agora

        # ----------------------------------------------------
        # ESTADO 3: AGUARDANDO VERDE
        # ----------------------------------------------------

        elif self.estado == "AGUARDANDO_VERDE":

            # Calcula o espaçamento vertical entre
            # as posições vermelha e amarela.
            distancia = (
                self.amarelo["centro"][1]
                - self.vermelho["centro"][1]
            )

            # Procura o verde abaixo da posição
            # anteriormente ocupada pelo amarelo.
            candidato = candidato_abaixo(
                verdes,
                self.amarelo,
                distancia_esperada=distancia
            )

            if candidato is not None:

                # Verifica se o verde permanece
                # aproximadamente na mesma posição
                # durante os frames consecutivos.
                if self.verde is not None:

                    estavel = encontrar_regiao_proxima(
                        [candidato],
                        self.verde
                    )

                    if estavel is None:

                        # Reinicia a confirmação temporal
                        # quando a posição muda muito.
                        self.contador = 0

                self.verde = candidato
                self.regiao_atual = candidato
                self.contador += 1

            else:

                self.contador = 0
                self.verde = None

                if verdes:

                    self.diagnostico(
                        "Verde encontrado, mas fora "
                        "da geometria esperada."
                    )

            if self.contador >= FRAMES_VERDE:

                self.largada_autorizada = True
                self.estado = "LARGADA_AUTORIZADA"

                # Registra o instante de confirmação.
                self.inicio_verde = time.monotonic()

                print("=" * 45)
                print("[INFO] VERDE CONFIRMADO!")
                print("[INFO] LARGADA AUTORIZADA!")
                print("=" * 45)

        # ----------------------------------------------------
        # Diagnóstico periódico da máquina de estados
        # ----------------------------------------------------

        # Mostra a situação atual aproximadamente
        # uma vez por segundo.
        self.diagnostico(
            f"Estado: {self.estado} | "
            f"Vermelhos: {len(vermelhos)} | "
            f"Amarelos: {len(amarelos)} | "
            f"Verdes: {len(verdes)} | "
            f"Contador: {self.contador}"
        )


# ============================================================
# Programa principal
# ============================================================

def main():

    # Define os argumentos de execução.
    parser = argparse.ArgumentParser(
        description="Detector de semaforo - RoboCar Race 2026"
    )

    parser.add_argument(
        "--camera-index",
        type=int,
        default=0,
        help="Indice da webcam USB"
    )

    parser.add_argument(
        "--area-minima",
        type=int,
        default=AREA_MINIMA,
        help="Area minima dos contornos em pixels quadrados"
    )

    args = parser.parse_args()

    if args.area_minima <= 0:
        parser.error("--area-minima deve ser maior que zero.")

    # Inicializa a webcam USB.
    cap = cv2.VideoCapture(args.camera_index)

    if not cap.isOpened():

        print("[ERRO] Nao foi possivel abrir a webcam.")
        return

    # Configura a resolução desejada.
    # A resolução real depende da webcam.
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    # Instancia a máquina de estados.
    controle = ControleLargada()

    # Variáveis para calcular o FPS.
    instante_anterior = time.monotonic()
    fps_filtrado = 0.0

    print("[INFO] Webcam iniciada.")
    print("[INFO] Pressione R para reiniciar.")
    print("[INFO] Pressione Q para sair.")

    while True:

        # Captura um frame da webcam.
        ret, frame = cap.read()

        if not ret:

            print("[ERRO] Falha ao capturar imagem.")
            break

        # ----------------------------------------------------
        # Estimativa do FPS
        # ----------------------------------------------------

        instante_atual = time.monotonic()

        intervalo = instante_atual - instante_anterior

        instante_anterior = instante_atual

        if intervalo > 0:

            fps_instantaneo = 1.0 / intervalo

            # Suavização exponencial do FPS.
            if fps_filtrado == 0:

                fps_filtrado = fps_instantaneo

            else:

                fps_filtrado = (
                    0.9 * fps_filtrado
                    + 0.1 * fps_instantaneo
                )

        # ----------------------------------------------------
        # Conversão para HSV
        # ----------------------------------------------------

        # Converte as cores para HSV.
        hsv = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2HSV
        )

        # ----------------------------------------------------
        # Detecção das regiões coloridas
        # ----------------------------------------------------

        deteccoes = {}

        for cor in FAIXAS_HSV:

            regioes = detectar_regioes(
                hsv,
                cor,
                area_minima=args.area_minima
            )

            deteccoes[cor] = regioes

        # Atualiza a máquina de estados.
        controle.atualizar(deteccoes)

        # ----------------------------------------------------
        # Visualização das regiões
        # ----------------------------------------------------

        # Desenha as bounding boxes dos candidatos
        # encontrados após os filtros HSV e geométricos.
        for cor, regioes in deteccoes.items():

            for regiao in regioes:

                x, y, w, h = regiao["bbox"]

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    CORES_BGR[cor],
                    1
                )

        # Destaca em branco a região selecionada
        # pela máquina de estados.
        if controle.regiao_atual is not None:

            x, y, w, h = controle.regiao_atual["bbox"]

            cv2.rectangle(
                frame,
                (x, y),
                (x + w, y + h),
                (255, 255, 255),
                3
            )

        # ----------------------------------------------------
        # Barra de status
        # ----------------------------------------------------

        cv2.rectangle(
            frame,
            (0, 0),
            (frame.shape[1], 100),
            (30, 30, 30),
            -1
        )

        cv2.putText(
            frame,
            controle.estado,
            (12, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (255, 255, 255),
            2
        )

        # Define o número de frames necessário
        # para o estado atual.
        if controle.estado == "AGUARDANDO_VERMELHO":

            frames_necessarios = FRAMES_VERMELHO

        elif controle.estado == "AGUARDANDO_AMARELO":

            frames_necessarios = FRAMES_AMARELO

        elif controle.estado == "AGUARDANDO_VERDE":

            frames_necessarios = FRAMES_VERDE

        else:

            frames_necessarios = 0

        # Exibe o contador temporal.
        texto_contador = (
            f"Confirmacao: {controle.contador}/"
            f"{frames_necessarios}"
        )

        cv2.putText(
            frame,
            texto_contador,
            (12, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (200, 200, 200),
            1
        )

        # Exibe o FPS estimado.
        cv2.putText(
            frame,
            f"FPS: {fps_filtrado:.1f}",
            (frame.shape[1] - 120, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (200, 200, 200),
            1
        )

        # Mensagem de autorização.
        if controle.largada_autorizada:

            mensagem = "LARGADA AUTORIZADA!"
            cor_mensagem = (0, 255, 0)

        else:

            mensagem = "MOTORES BLOQUEADOS"
            cor_mensagem = (0, 0, 255)

        cv2.putText(
            frame,
            mensagem,
            (12, 76),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            cor_mensagem,
            2
        )

        # Exibe a imagem.
        cv2.imshow(
            "RoboCar - Detector de Semaforo",
            frame
        )

        # ----------------------------------------------------
        # Comandos do teclado
        # ----------------------------------------------------

        tecla = cv2.waitKey(1) & 0xFF

        if tecla == ord("q"):
            break

        elif tecla == ord("r"):

            controle.resetar()

    # Libera a webcam.
    cap.release()

    # Fecha todas as janelas.
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
