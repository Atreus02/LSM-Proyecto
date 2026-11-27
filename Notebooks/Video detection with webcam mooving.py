import cv2
import time
import joblib
import serial
import numpy as np
import mediapipe as mp

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ==========================================================
# CONFIGURACION
# ==========================================================

MODEL_PATH = (
    r"C:\Proyectos\LSM_Proyecto"
    r"\modelos\hand_landmarker.task"
)

CLASSIFIER_PATH = (
    r"C:\Proyectos\LSM_Proyecto"
    r"\modelos\mejor_modelo_lsm.joblib"
)

CONFIG_PATH = (
    r"C:\Proyectos\LSM_Proyecto"
    r"\modelos\configuracion_modelo.joblib"
)

# ==========================================================
# CAMARA
# ==========================================================

# 0 = camara integrada
# 1 = primera webcam USB externa
CAMERA_INDEX = 0

ANCHO_CAMARA = 1280
ALTO_CAMARA = 720
FPS_CAMARA = 30

# ==========================================================
# CONFIGURACION DEL MODELO
# ==========================================================

FRAMES_POR_MUESTRA = 20
LANDMARKS_POR_FRAME = 21
COORDENADAS_POR_LANDMARK = 3

INTERVALO_FRAME = 0.05

UMBRAL_CONFIANZA = 0.90

CONFIRMACIONES_NECESARIAS = 2

TIEMPO_LIBERACION = 0.40

# ==========================================================
# CONFIANZAS DE MEDIAPIPE
# ==========================================================

CONFIANZA_DETECCION = 0.20
CONFIANZA_PRESENCIA = 0.20
CONFIANZA_TRACKING = 0.20

# ==========================================================
# CONFIGURACION ESP32 / SERVO
# ==========================================================

# CAMBIAR POR EL PUERTO REAL DEL ESP32
PUERTO_ESP32 = "COM5"

BAUDIOS_ESP32 = 115200

# ==========================================================
# ZONA MUERTA DEL SEGUIMIENTO
# ==========================================================

# Coordenadas normalizadas de MediaPipe:
#
# 0.0 ----------------------------- 1.0
#
# El 30 % central de la imagen no mueve la camara.

LIMITE_IZQUIERDO = 0.35
LIMITE_DERECHO = 0.65

# Maximo una correccion cada 0.25 segundos.
#
# 0.25 s = maximo 4 correcciones por segundo.
INTERVALO_SERVO = 0.25

# ==========================================================
# LANDMARKS UTILIZADOS PARA CALCULAR EL CENTRO DE LA PALMA
# ==========================================================

# 0  = muneca
# 5  = base indice
# 9  = base medio
# 13 = base anular
# 17 = base menique
#
# Utilizar estos puntos es mas estable que utilizar
# solamente la muneca.

LANDMARKS_PALMA = [
    0,
    5,
    9,
    13,
    17
]

# ==========================================================
# NORMALIZACION HIBRIDA
# DEBE SER IDENTICA AL ENTRENAMIENTO
# ==========================================================

def normalizar_secuencia(secuencia_plana):

    secuencia = np.asarray(
        secuencia_plana,
        dtype=np.float32
    ).reshape(
        FRAMES_POR_MUESTRA,
        LANDMARKS_POR_FRAME,
        COORDENADAS_POR_LANDMARK
    )

    # Landmark 0 = muneca
    munecas = secuencia[:, 0, :]

    # Landmark 9 = base del dedo medio
    base_dedo_medio = secuencia[:, 9, :]

    escalas_por_frame = np.linalg.norm(
        base_dedo_medio - munecas,
        axis=1
    )

    escala = np.median(
        escalas_por_frame
    )

    if escala < 1e-6:
        escala = 1.0

    muneca_inicial = munecas[0].copy()

    secuencia_normalizada = []

    for frame_index in range(
        FRAMES_POR_MUESTRA
    ):

        frame = secuencia[
            frame_index
        ]

        muneca_actual = frame[0]

        # --------------------------------------------------
        # TRAYECTORIA GLOBAL DE LA MUNECA
        # --------------------------------------------------

        trayectoria_muneca = (
            muneca_actual
            - muneca_inicial
        ) / escala

        datos_frame = [
            trayectoria_muneca[0],
            trayectoria_muneca[1],
            trayectoria_muneca[2]
        ]

        # --------------------------------------------------
        # LANDMARKS RELATIVOS A LA MUNECA
        # --------------------------------------------------

        for landmark_index in range(
            1,
            LANDMARKS_POR_FRAME
        ):

            landmark_relativo = (
                frame[landmark_index]
                - muneca_actual
            ) / escala

            datos_frame.extend([
                landmark_relativo[0],
                landmark_relativo[1],
                landmark_relativo[2]
            ])

        secuencia_normalizada.extend(
            datos_frame
        )

    return np.asarray(
        secuencia_normalizada,
        dtype=np.float32
    )


# ==========================================================
# FUNCION PARA ENVIAR COMANDOS AL ESP32
# ==========================================================

def enviar_esp32(comando):

    try:

        mensaje = (
            comando + "\n"
        )

        esp32.write(
            mensaje.encode(
                "utf-8"
            )
        )

        esp32.flush()

        print(
            f"ESP32 <- {comando}"
        )

    except Exception as error:

        print(
            f"Error enviando comando "
            f"al ESP32: {error}"
        )


# ==========================================================
# CALCULAR CENTRO DE LA PALMA
# ==========================================================

def obtener_centro_palma(hand_landmarks):

    coordenadas_x = [
        hand_landmarks[
            indice
        ].x
        for indice
        in LANDMARKS_PALMA
    ]

    coordenadas_y = [
        hand_landmarks[
            indice
        ].y
        for indice
        in LANDMARKS_PALMA
    ]

    centro_x = float(
        np.mean(
            coordenadas_x
        )
    )

    centro_y = float(
        np.mean(
            coordenadas_y
        )
    )

    return (
        centro_x,
        centro_y
    )


# ==========================================================
# CARGAR MODELO ENTRENADO
# ==========================================================

print("=" * 70)

print(
    "CARGANDO MODELO LSM"
)

print("=" * 70)

modelo = joblib.load(
    CLASSIFIER_PATH
)

configuracion = joblib.load(
    CONFIG_PATH
)

print(
    f"Modelo cargado desde:\n"
    f"{CLASSIFIER_PATH}"
)

print(
    f"Letras disponibles: "
    f"{configuracion['letras']}"
)

print(
    f"Frames por muestra: "
    f"{configuracion['frames_por_muestra']}"
)

print(
    f"Variables por muestra: "
    f"{configuracion['variables_por_muestra']}"
)

if not hasattr(
    modelo,
    "predict_proba"
):

    raise AttributeError(
        "El modelo cargado no tiene "
        "predict_proba."
    )

print(
    f"Clases del modelo: "
    f"{list(modelo.classes_)}"
)


# ==========================================================
# CONECTAR ESP32
# ==========================================================

print()

print(
    f"Conectando ESP32 en "
    f"{PUERTO_ESP32}..."
)

esp32 = serial.Serial(
    port=PUERTO_ESP32,
    baudrate=BAUDIOS_ESP32,
    timeout=0.5,
    write_timeout=1
)

# El ESP32 normalmente se reinicia
# al abrir el puerto.
time.sleep(2)

esp32.reset_input_buffer()
esp32.reset_output_buffer()

print(
    "ESP32 conectado."
)


# ==========================================================
# CONFIGURAR MEDIAPIPE EN MODO VIDEO
# ==========================================================

base_options = python.BaseOptions(
    model_asset_path=MODEL_PATH
)

options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=(
        CONFIANZA_DETECCION
    ),
    min_hand_presence_confidence=(
        CONFIANZA_PRESENCIA
    ),
    min_tracking_confidence=(
        CONFIANZA_TRACKING
    )
)

detector = (
    vision.HandLandmarker.create_from_options(
        options
    )
)


# ==========================================================
# CONFIGURAR CAMARA
# ==========================================================

cap = cv2.VideoCapture(
    CAMERA_INDEX
)

if not cap.isOpened():

    detector.close()
    esp32.close()

    raise RuntimeError(
        "No se pudo abrir la camara."
    )

cap.set(
    cv2.CAP_PROP_FRAME_WIDTH,
    ANCHO_CAMARA
)

cap.set(
    cv2.CAP_PROP_FRAME_HEIGHT,
    ALTO_CAMARA
)

cap.set(
    cv2.CAP_PROP_FPS,
    FPS_CAMARA
)


# ==========================================================
# VARIABLES DE CONTROL
# ==========================================================

programa_activo = False

secuencia_actual = []

contador_frames = 0

ultimo_tiempo_captura = 0.0

inicio_video = (
    time.perf_counter()
)

ultimo_timestamp_ms = -1

texto_detectado = ""

prediccion_actual = ""

confianza_actual = 0.0

estado_prediccion = (
    "PAUSADO"
)

candidato_anterior = None

contador_confirmaciones = 0

letra_bloqueada = None

inicio_sin_mano = None


# ==========================================================
# VARIABLES DEL SEGUIMIENTO DE CAMARA
# ==========================================================

ultimo_movimiento_servo = 0.0

estado_camara = "ESPERANDO"

centro_mano_x = None
centro_mano_y = None


# ==========================================================
# CONTROLES
# ==========================================================

print()

print(
    "Controles:"
)

print(
    "ESPACIO = iniciar o pausar"
)

print(
    "R = borrar letras detectadas"
)

print(
    "C = centrar manualmente la camara"
)

print(
    "ESC = cerrar"
)

print()


# ==========================================================
# BUCLE PRINCIPAL
# ==========================================================

while True:

    success, frame = (
        cap.read()
    )

    if not success:

        print(
            "No se pudo obtener imagen "
            "de la camara."
        )

        break

    # Vista espejo igual al dataset.
    frame = cv2.flip(
        frame,
        1
    )

    tiempo_actual = (
        time.perf_counter()
    )

    # ======================================================
    # TIMESTAMP MEDIAPIPE
    # ======================================================

    timestamp_ms = int(
        (
            tiempo_actual
            - inicio_video
        ) * 1000
    )

    if (
        timestamp_ms
        <= ultimo_timestamp_ms
    ):

        timestamp_ms = (
            ultimo_timestamp_ms + 1
        )

    ultimo_timestamp_ms = (
        timestamp_ms
    )

    # ======================================================
    # TECLADO
    # ======================================================

    key = (
        cv2.waitKey(1)
        & 0xFF
    )

    # ======================================================
    # ESPACIO
    # ======================================================

    if key == 32:

        programa_activo = (
            not programa_activo
        )

        secuencia_actual = []

        contador_frames = 0

        candidato_anterior = None

        contador_confirmaciones = 0

        prediccion_actual = ""

        confianza_actual = 0.0

        inicio_sin_mano = None

        if programa_activo:

            estado_prediccion = (
                "BUSCANDO MANO"
            )

            ultimo_tiempo_captura = (
                tiempo_actual
                - INTERVALO_FRAME
            )

            enviar_esp32(
                "STATE:ACTIVO"
            )

            print(
                "Reconocimiento iniciado."
            )

        else:

            estado_prediccion = (
                "PAUSADO"
            )

            estado_camara = (
                "PAUSADA"
            )

            enviar_esp32(
                "STATE:PAUSADO"
            )

            print(
                "Reconocimiento pausado."
            )

    # ======================================================
    # R = BORRAR TEXTO
    # ======================================================

    if key in (
        ord("r"),
        ord("R")
    ):

        texto_detectado = ""

        letra_bloqueada = None

        candidato_anterior = None

        contador_confirmaciones = 0

        secuencia_actual = []

        contador_frames = 0

        prediccion_actual = ""

        confianza_actual = 0.0

        enviar_esp32(
            "CLR:"
        )

        print(
            "Texto detectado reiniciado."
        )

    # ======================================================
    # C = CENTRAR FISICAMENTE EL SERVO
    # ======================================================

    if key in (
        ord("c"),
        ord("C")
    ):

        enviar_esp32(
            "CAM:CENTER"
        )

        estado_camara = (
            "CENTRADA MANUALMENTE"
        )

        print(
            "Camara centrada manualmente."
        )

    # ======================================================
    # ESC
    # ======================================================

    if key == 27:

        print(
            "Programa cerrado manualmente."
        )

        break


    # ======================================================
    # MEDIAPIPE
    # ======================================================

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    result = (
        detector.detect_for_video(
            mp_image,
            timestamp_ms
        )
    )

    mano_detectada = False

    hand_landmarks = None

    centro_mano_x = None
    centro_mano_y = None


    # ======================================================
    # MANO DETECTADA
    # ======================================================

    if result.hand_landmarks:

        mano_detectada = True

        hand_landmarks = (
            result.hand_landmarks[0]
        )

        alto, ancho, _ = (
            frame.shape
        )

        # ==================================================
        # DIBUJAR LANDMARKS
        # ==================================================

        for landmark in hand_landmarks:

            x = int(
                landmark.x
                * ancho
            )

            y = int(
                landmark.y
                * alto
            )

            cv2.circle(
                frame,
                (x, y),
                4,
                (255, 0, 255),
                -1
            )

        # ==================================================
        # CALCULAR CENTRO DE LA PALMA
        # ==================================================

        (
            centro_mano_x,
            centro_mano_y
        ) = obtener_centro_palma(
            hand_landmarks
        )

        centro_pixel_x = int(
            centro_mano_x
            * ancho
        )

        centro_pixel_y = int(
            centro_mano_y
            * alto
        )

        # Punto amarillo = centro utilizado
        # para mover la camara.
        cv2.circle(
            frame,
            (
                centro_pixel_x,
                centro_pixel_y
            ),
            9,
            (0, 255, 255),
            -1
        )

        inicio_sin_mano = None


        # ==================================================
        # SEGUIMIENTO HORIZONTAL DE CAMARA
        # ==================================================

        if programa_activo:

            tiempo_desde_servo = (
                tiempo_actual
                - ultimo_movimiento_servo
            )

            # ----------------------------------------------
            # MANO DEMASIADO A LA IZQUIERDA
            # ----------------------------------------------

            if (
                centro_mano_x
                < LIMITE_IZQUIERDO
            ):

                estado_camara = (
                    "SIGUIENDO IZQUIERDA"
                )

                if (
                    tiempo_desde_servo
                    >= INTERVALO_SERVO
                ):

                    enviar_esp32(
                        "CAM:LEFT"
                    )

                    ultimo_movimiento_servo = (
                        tiempo_actual
                    )

            # ----------------------------------------------
            # MANO DEMASIADO A LA DERECHA
            # ----------------------------------------------

            elif (
                centro_mano_x
                > LIMITE_DERECHO
            ):

                estado_camara = (
                    "SIGUIENDO DERECHA"
                )

                if (
                    tiempo_desde_servo
                    >= INTERVALO_SERVO
                ):

                    enviar_esp32(
                        "CAM:RIGHT"
                    )

                    ultimo_movimiento_servo = (
                        tiempo_actual
                    )

            # ----------------------------------------------
            # MANO DENTRO DE LA ZONA MUERTA
            # ----------------------------------------------

            else:

                # IMPORTANTE:
                #
                # Aqui NO enviamos CAM:CENTER.
                #
                # Simplemente dejamos quieto el servo
                # en el angulo actual.

                estado_camara = (
                    "MANO CENTRADA"
                )

    # ======================================================
    # SIN MANO
    # ======================================================

    else:

        estado_camara = (
            "SIN MANO"
        )

        if inicio_sin_mano is None:

            inicio_sin_mano = (
                tiempo_actual
            )

        tiempo_sin_mano = (
            tiempo_actual
            - inicio_sin_mano
        )

        if (
            tiempo_sin_mano
            >= TIEMPO_LIBERACION
        ):

            letra_bloqueada = None

            candidato_anterior = None

            contador_confirmaciones = 0


    # ======================================================
    # CAPTURAR SECUENCIA DE 20 FRAMES
    # ======================================================

    if programa_activo:

        if not mano_detectada:

            estado_prediccion = (
                "MANO NO DETECTADA"
            )

            prediccion_actual = ""

            confianza_actual = 0.0

            secuencia_actual = []

            contador_frames = 0

            candidato_anterior = None

            contador_confirmaciones = 0

        elif (
            tiempo_actual
            - ultimo_tiempo_captura
            >= INTERVALO_FRAME
        ):

            datos_frame = []

            for landmark in hand_landmarks:

                datos_frame.extend([
                    landmark.x,
                    landmark.y,
                    landmark.z
                ])

            secuencia_actual.extend(
                datos_frame
            )

            contador_frames += 1

            ultimo_tiempo_captura = (
                tiempo_actual
            )

            estado_prediccion = (
                "CAPTURANDO SECUENCIA"
            )


            # ==================================================
            # PREDECIR CON 20 FRAMES
            # ==================================================

            if (
                contador_frames
                == FRAMES_POR_MUESTRA
            ):

                muestra_normalizada = (
                    normalizar_secuencia(
                        secuencia_actual
                    )
                )

                entrada_modelo = (
                    muestra_normalizada.reshape(
                        1,
                        -1
                    )
                )

                probabilidades = (
                    modelo.predict_proba(
                        entrada_modelo
                    )[0]
                )

                indice_mejor = int(
                    np.argmax(
                        probabilidades
                    )
                )

                letra_predicha = (
                    modelo.classes_[
                        indice_mejor
                    ]
                )

                confianza = float(
                    probabilidades[
                        indice_mejor
                    ]
                )

                # ==================================================
                # PREDICCION CONFIABLE
                # ==================================================

                if (
                    confianza
                    >= UMBRAL_CONFIANZA
                ):

                    prediccion_actual = (
                        letra_predicha
                    )

                    confianza_actual = (
                        confianza
                    )

                    estado_prediccion = (
                        "PREDICCION CONFIABLE"
                    )

                    if (
                        candidato_anterior
                        == letra_predicha
                    ):

                        contador_confirmaciones += 1

                    else:

                        candidato_anterior = (
                            letra_predicha
                        )

                        contador_confirmaciones = 1

                    if (
                        contador_confirmaciones
                        >= CONFIRMACIONES_NECESARIAS
                    ):

                        if (
                            letra_predicha
                            != letra_bloqueada
                        ):

                            texto_detectado += (
                                letra_predicha
                            )

                            letra_bloqueada = (
                                letra_predicha
                            )

                            print(
                                f"Letra aceptada: "
                                f"{letra_predicha} | "
                                f"Confianza: "
                                f"{confianza * 100:.1f}%"
                            )

                        candidato_anterior = None

                        contador_confirmaciones = 0

                # ==================================================
                # PREDICCION NO CONFIABLE
                # ==================================================

                else:

                    prediccion_actual = ""

                    confianza_actual = 0.0

                    estado_prediccion = (
                        "PREDICCION NO CONFIABLE"
                    )

                    candidato_anterior = None

                    contador_confirmaciones = 0

                # Nueva secuencia
                secuencia_actual = []

                contador_frames = 0


    # ======================================================
    # DIBUJAR ZONA MUERTA
    # ======================================================

    alto_frame = frame.shape[0]
    ancho_frame = frame.shape[1]

    linea_izquierda = int(
        LIMITE_IZQUIERDO
        * ancho_frame
    )

    linea_derecha = int(
        LIMITE_DERECHO
        * ancho_frame
    )

    # Limite izquierdo
    cv2.line(
        frame,
        (
            linea_izquierda,
            190
        ),
        (
            linea_izquierda,
            alto_frame
        ),
        (0, 255, 255),
        2
    )

    # Limite derecho
    cv2.line(
        frame,
        (
            linea_derecha,
            190
        ),
        (
            linea_derecha,
            alto_frame
        ),
        (0, 255, 255),
        2
    )


    # ======================================================
    # INTERFAZ EN PANTALLA
    # ======================================================

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (0, 0),
        (
            frame.shape[1],
            225
        ),
        (0, 0, 0),
        -1
    )

    frame = cv2.addWeighted(
        overlay,
        0.55,
        frame,
        0.45,
        0
    )

    if programa_activo:

        color_estado = (
            0,
            255,
            0
        )

        texto_estado = (
            "ACTIVO"
        )

    else:

        color_estado = (
            0,
            255,
            255
        )

        texto_estado = (
            "PAUSADO"
        )

    # ======================================================
    # ESTADO
    # ======================================================

    cv2.putText(
        frame,
        f"Estado: {texto_estado}",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        color_estado,
        2
    )

    # ======================================================
    # PROCESO
    # ======================================================

    cv2.putText(
        frame,
        f"Proceso: {estado_prediccion}",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    # ======================================================
    # FRAMES
    # ======================================================

    cv2.putText(
        frame,
        (
            f"Frames: "
            f"{contador_frames}/"
            f"{FRAMES_POR_MUESTRA}"
        ),
        (20, 105),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    # ======================================================
    # PREDICCION
    # ======================================================

    if prediccion_actual:

        cv2.putText(
            frame,
            (
                f"Prediccion: "
                f"{prediccion_actual} "
                f"({confianza_actual * 100:.1f}%)"
            ),
            (20, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (0, 255, 0),
            2
        )

    else:

        cv2.putText(
            frame,
            "Prediccion: --",
            (20, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (150, 150, 150),
            2
        )

    # ======================================================
    # TEXTO
    # ======================================================

    texto_visible = (
        texto_detectado
        if texto_detectado
        else "--"
    )

    cv2.putText(
        frame,
        f"Texto: {texto_visible}",
        (20, 175),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.85,
        (255, 255, 0),
        2
    )

    # ======================================================
    # ESTADO DE CAMARA
    # ======================================================

    cv2.putText(
        frame,
        f"Camara: {estado_camara}",
        (20, 210),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.60,
        (0, 255, 255),
        2
    )

    # ======================================================
    # CONTROLES
    # ======================================================

    cv2.putText(
        frame,
        (
            "ESPACIO: iniciar/pausar | "
            "R: borrar | "
            "C: centrar camara | "
            "ESC: salir"
        ),
        (
            20,
            frame.shape[0] - 20
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.50,
        (255, 255, 255),
        1
    )

    # ======================================================
    # MOSTRAR
    # ======================================================

    cv2.imshow(
        "Reconocimiento LSM en vivo",
        frame
    )


# ==========================================================
# CERRAR RECURSOS
# ==========================================================

cap.release()

detector.close()

cv2.destroyAllWindows()

if esp32.is_open:

    esp32.close()

print(
    "\nReconocimiento finalizado."
)

print(
    f"Texto final: "
    f"{texto_detectado}"
)
