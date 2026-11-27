# Guía de uso

## 1. Requisitos

Se recomienda utilizar:

- Windows 10 u 11.
- Python 3.11.9.
- Webcam integrada o USB.
- ESP32, únicamente si se utilizará LCD o seguimiento físico de cámara.
- Pantalla LCD 20x4 I2C, opcional.
- Servomotor para el soporte de cámara, opcional.

## 2. Preparar el entorno de Python

Desde la carpeta principal del proyecto:

```bash
py -3.11 -m venv venv
```

## 3. Información general
El sistema de reconocimiento de Lengua de Señas Mexicana fue desarrollado utilizando Python 3.11.9 como versión principal del entorno de programación. Para ejecutar correctamente el proyecto se recomienda utilizar Windows 10 u 11, contar con una cámara integrada o webcam USB y tener instaladas las dependencias especificadas en el archivo `requirements.txt`. De manera opcional, el sistema puede utilizar un ESP32 conectado mediante USB, una pantalla LCD 20x4 con comunicación I2C y un servomotor para realizar el seguimiento horizontal de la mano mediante el movimiento de la cámara.

Para preparar el proyecto en una computadora nueva se debe instalar Python 3.11.9 y posteriormente abrir una terminal dentro de la carpeta principal del proyecto. Se recomienda crear un entorno virtual mediante `py -3.11 -m venv venv`. Una vez creado, el entorno puede activarse mediante `venv\Scripts\activate`. Después se deben instalar las dependencias mediante `pip install -r requirements.txt`. Para verificar que se está utilizando la versión correcta de Python puede ejecutarse `python --version`, cuyo resultado esperado debe ser `Python 3.11.9`.

Dentro de la carpeta del proyecto deben conservarse los archivos necesarios para MediaPipe y para el modelo de clasificación. En particular, dentro de la carpeta `modelos` deben encontrarse `hand_landmarker.task`, `mejor_modelo_lsm.joblib` y `configuracion_modelo.joblib`. El archivo `hand_landmarker.task` corresponde al modelo utilizado por MediaPipe Hand Landmarker para localizar los 21 puntos de referencia de la mano. El archivo `mejor_modelo_lsm.joblib` contiene el modelo de Machine Learning seleccionado durante el entrenamiento, mientras que `configuracion_modelo.joblib` almacena información relacionada con las clases, cantidad de frames y características utilizadas.

Antes de ejecutar el reconocimiento deben verificarse las rutas utilizadas dentro del programa. Las variables `MODEL_PATH`, `CLASSIFIER_PATH` y `CONFIG_PATH` deben apuntar respectivamente al archivo `hand_landmarker.task`, al clasificador entrenado y al archivo de configuración. Si el proyecto se cambia a otra computadora o carpeta, estas rutas deberán modificarse para coincidir con la ubicación actual de los archivos.

La cámara que utilizará el programa se selecciona mediante la variable `CAMERA_INDEX`. Generalmente el índice `0` corresponde a la cámara integrada de la computadora y el índice `1` corresponde a una webcam USB externa, aunque Windows puede asignar índices diferentes dependiendo de los dispositivos conectados. Si la cámara seleccionada no puede abrirse, se recomienda probar otros índices y verificar que aplicaciones como Cámara de Windows, Microsoft Teams, Zoom, OBS o algún navegador no estén utilizando la webcam simultáneamente.

Una vez iniciado el programa, OpenCV obtiene continuamente las imágenes provenientes de la cámara y MediaPipe Hand Landmarker detecta los 21 landmarks tridimensionales correspondientes a la mano. Cada landmark proporciona información en las coordenadas X, Y y Z. El sistema trabaja utilizando secuencias de 20 frames, por lo que cada frame genera 63 variables y cada muestra completa contiene 1260 características.

Antes de enviar estas características al modelo se utiliza la misma normalización híbrida empleada durante el entrenamiento. La muñeca, correspondiente al landmark 0, funciona como referencia para calcular la posición relativa de los demás puntos. La distancia entre la muñeca y el landmark 9, correspondiente a la base del dedo medio, es utilizada como referencia para normalizar el tamaño aparente de la mano. Al mismo tiempo se conserva el desplazamiento de la muñeca respecto al primer frame para mantener información sobre el movimiento global de la mano. Es importante mantener exactamente la misma normalización durante entrenamiento e inferencia, ya que el modelo fue entrenado utilizando esta representación.

Una vez acumulados los 20 frames, la secuencia normalizada es enviada al modelo entrenado. El clasificador calcula la probabilidad asociada a cada una de las clases disponibles y selecciona aquella con mayor probabilidad. Para evitar falsos positivos, una predicción solamente se considera válida cuando supera el umbral mínimo de confianza configurado. El sistema también puede exigir varias predicciones consecutivas de la misma letra antes de agregarla al texto reconocido.

El programa utiliza diferentes controles mediante el teclado. La barra espaciadora permite iniciar o pausar el reconocimiento. La tecla `R` elimina las letras almacenadas y reinicia el texto reconocido. En las versiones que incluyen la interfaz física, esta acción también puede enviar al ESP32 una instrucción para limpiar la pantalla LCD. La tecla `P` permite enviar el texto reconocido al sistema de salida, mostrando la palabra en la pantalla LCD y reproduciéndola mediante síntesis de voz. La tecla `C` puede utilizarse para regresar manualmente el servomotor y la cámara a su posición central. Finalmente, la tecla `ESC` permite cerrar correctamente el programa.

La comunicación entre la computadora y el ESP32 se realiza mediante USB utilizando comunicación serial. Para utilizar esta función se debe verificar previamente qué puerto COM fue asignado al microcontrolador. Este valor debe colocarse dentro de la variable `PUERTO_ESP32`. Por ejemplo, si Windows asigna `COM5`, el programa debe utilizar ese mismo puerto. Antes de ejecutar Python debe cerrarse el Monitor Serial de Arduino IDE, ya que dos aplicaciones no deben intentar controlar simultáneamente el mismo puerto.

La pantalla utilizada durante el desarrollo es una LCD 20x4 con interfaz I2C y dirección `0x27`. El ESP32 recibe mensajes provenientes de Python mediante un protocolo sencillo basado en texto. El comando `TXT:HOLA` permite mostrar la palabra `HOLA` en la LCD, mientras que `CLR:` permite limpiar la pantalla. También pueden enviarse comandos como `STATE:ACTIVO` para representar el estado del programa. El ESP32 se encarga de interpretar estos comandos y controlar los dispositivos físicos, mientras que todo el procesamiento de visión artificial y Machine Learning permanece en la computadora.

El sistema también dispone de síntesis de voz. Cuando el usuario presiona la tecla `P`, el texto acumulado puede enviarse a la pantalla LCD y reproducirse mediante la salida de audio de la computadora. De esta manera, una secuencia de señas reconocida puede producir simultáneamente una representación escrita y una salida auditiva.

Como funcionalidad adicional, la webcam puede montarse sobre un soporte horizontal controlado mediante un servomotor conectado al ESP32. Para determinar si la cámara necesita moverse, el programa calcula el centro aproximado de la palma utilizando los landmarks `0`, `5`, `9`, `13` y `17`. Se establece una zona central suficientemente amplia, denominada zona muerta. Mientras la mano permanezca dentro de esta región, el servomotor no realiza ninguna corrección. Cuando la mano se desplaza demasiado hacia la izquierda o hacia la derecha, Python envía al ESP32 los comandos `CAM:LEFT` o `CAM:RIGHT`. El ESP32 modifica gradualmente el ángulo del servomotor para orientar nuevamente la webcam hacia la posición de la mano. El comando `CAM:CENTER` permite regresar manualmente la cámara a su posición central.

Para obtener mejores resultados durante el reconocimiento se recomienda utilizar una iluminación uniforme, evitar contraluz fuerte y mantener completamente visible la mano. También se recomienda evitar que los dedos salgan de la imagen y conservar una distancia razonable entre la mano y la cámara. En el caso de letras o señas dinámicas, el movimiento debe realizarse de manera completa dentro de la ventana temporal utilizada por el modelo.

Si se desea volver a entrenar el sistema o incorporar nuevas clases, cada dataset debe conservar la estructura utilizada originalmente. Cada fila representa una muestra temporal compuesta por 20 frames, 21 landmarks y tres coordenadas por landmark, generando 1260 variables más una etiqueta, para un total de 1261 columnas. Después de agregar nuevos datasets es necesario actualizar la lista `LETRAS` del programa de entrenamiento y ejecutar nuevamente el proceso de entrenamiento. Al finalizar deben actualizarse `mejor_modelo_lsm.joblib` y `configuracion_modelo.joblib`. No es necesario programar manualmente cada nueva letra dentro del reconocedor, ya que las clases son obtenidas directamente desde `modelo.classes_`.

En caso de que MediaPipe indique que no encuentra `hand_landmarker.task`, debe verificarse que `MODEL_PATH` corresponda exactamente con la ubicación del archivo. También se recomienda evitar rutas que contengan caracteres especiales o acentos. Si la cámara no puede abrirse, debe comprobarse `CAMERA_INDEX` y verificar que ninguna otra aplicación tenga acceso a ella. Si el ESP32 no puede conectarse, debe comprobarse el puerto COM asignado por Windows y confirmar que Arduino IDE no tenga abierto el Monitor Serial.

Si la pantalla LCD presenta símbolos incorrectos o caracteres incompletos, primero deben revisarse las conexiones físicas de alimentación, tierra, SDA y SCL. Durante el desarrollo se comprobó que conexiones I2C flojas pueden provocar caracteres incorrectos aunque el software se encuentre funcionando correctamente.

El proyecto puede utilizarse únicamente con la computadora y la cámara para realizar el reconocimiento de señas. El ESP32, la pantalla LCD, la síntesis de voz y el servomotor funcionan como extensiones del sistema principal. Esta arquitectura mantiene separado el procesamiento de visión artificial y Machine Learning del control del hardware, permitiendo que el proyecto pueda modificarse y ampliarse de manera modular.

Para cerrar correctamente el programa se recomienda utilizar la tecla `ESC`. Esto permite liberar la webcam, cerrar MediaPipe, cerrar las ventanas de OpenCV y finalizar correctamente las conexiones utilizadas por el sistema.
