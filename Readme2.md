# Traductor de Lengua de Señas Mexicana mediante Visión Computacional

Este proyecto consiste en el desarrollo de un prototipo funcional para el reconocimiento de dactilología de la Lengua de Señas Mexicana (LSM) mediante visión computacional, procesamiento temporal de landmarks y aprendizaje automático.

El propósito principal del proyecto es establecer una base tecnológica que facilite la comunicación entre personas que utilizan Lengua de Señas Mexicana y personas que no conocen este sistema de comunicación.

## Funcionamiento general

El sistema utiliza una cámara RGB convencional para detectar la mano del usuario en tiempo real.

Las imágenes capturadas son procesadas mediante MediaPipe Hand Landmarker, que permite obtener 21 puntos de referencia o landmarks de la mano. Cada landmark contiene información tridimensional mediante sus coordenadas X, Y y Z.

El sistema no utiliza únicamente una imagen para realizar la clasificación. Cada muestra está formada por una secuencia de 20 frames consecutivos.

Por lo tanto, cada frame contiene:

21 landmarks × 3 coordenadas = 63 características

Y cada muestra contiene:

20 frames × 63 características = 1260 variables

Esta estructura permite representar tanto letras estáticas como letras que requieren movimiento.

El flujo general del sistema es:

Cámara  
↓  
OpenCV  
↓  
MediaPipe Hand Landmarker  
↓  
21 landmarks tridimensionales  
↓  
Secuencia temporal de 20 frames  
↓  
Normalización híbrida  
↓  
Modelo de Machine Learning  
↓  
Predicción de la seña  
↓  
Texto reconocido  
↓  
Pantalla LCD / Síntesis de voz  

## Normalización de los datos

Antes de enviar las secuencias al modelo se aplica un proceso de normalización.

La muñeca, correspondiente al landmark 0 de MediaPipe, se utiliza como referencia para representar la posición relativa de las articulaciones de los dedos.

También se utiliza la distancia entre:

- Landmark 0: muñeca.
- Landmark 9: base del dedo medio.

Esta distancia funciona como referencia para normalizar el tamaño aparente de la mano.

El procedimiento permite reducir la dependencia respecto a:

- Posición absoluta de la mano dentro de la imagen.
- Distancia entre la mano y la cámara.
- Tamaño aparente de la mano.

Al mismo tiempo se conserva la trayectoria de la muñeca respecto al primer frame de cada secuencia. Esto permite mantener información relacionada con el movimiento global de la mano, necesaria para diferenciar señas dinámicas de señas estáticas.

## Entrenamiento

Durante el desarrollo se compararon dos algoritmos:

- Random Forest.
- Multi-Layer Perceptron (MLP).

El modelo Random Forest presentó los mejores resultados durante las primeras evaluaciones y fue seleccionado como modelo principal para la inferencia en tiempo real.

El entrenamiento utiliza los datasets generados específicamente para el proyecto.

Cada archivo CSV corresponde a una letra y contiene múltiples secuencias de 20 frames.

El modelo almacena directamente las clases disponibles, por lo que el programa de inferencia puede obtenerlas mediante `modelo.classes_` sin necesidad de programar manualmente cada letra.

## Reconocimiento en tiempo real

Durante el reconocimiento se utiliza MediaPipe Hand Landmarker en modo VIDEO.

La cámara captura continuamente la mano y el programa construye secuencias temporales utilizando los mismos 20 frames utilizados durante el entrenamiento.

Posteriormente:

1. Se obtienen los 21 landmarks.
2. Se construye una secuencia de 20 frames.
3. Se aplica exactamente la misma normalización utilizada durante el entrenamiento.
4. Se envían las 1260 variables al modelo.
5. El modelo calcula las probabilidades de las diferentes clases.
6. Se selecciona la clase con mayor probabilidad.

Para disminuir falsos positivos se utiliza:

- Umbral mínimo de confianza.
- Confirmación mediante predicciones consecutivas.
- Bloqueo temporal de letras repetidas.
- Reinicio de la secuencia cuando se pierde la mano.

## Hardware

El prototipo integra los siguientes componentes:

- Computadora con Python 3.11.9.
- Cámara RGB integrada o webcam USB.
- ESP32.
- Pantalla LCD 20x4 I2C.
- Servomotor para movimiento horizontal de la webcam.
- Sensores flexibles.
- MPU6050.

La computadora realiza el procesamiento principal de visión computacional y Machine Learning.

El ESP32 funciona principalmente como controlador de dispositivos físicos y recibe comandos desde Python mediante comunicación serial USB.

## Pantalla LCD

El sistema utiliza una pantalla LCD 20x4 mediante interfaz I2C.

La configuración utilizada durante el desarrollo fue:

- Dirección I2C: 0x27.
- 20 columnas.
- 4 filas.

Python puede enviar comandos al ESP32 como:

TXT:HOLA

El ESP32 interpreta el comando y muestra la información recibida en la pantalla LCD.

También existen comandos como:

CLR:

para borrar el texto y:

STATE:ACTIVO

para indicar el estado del sistema.

## Síntesis de voz

El sistema cuenta con una salida auditiva mediante síntesis de voz.

El texto reconocido puede ser reproducido desde la computadora, permitiendo transformar las señas detectadas en una salida visual y auditiva.

En la versión desarrollada, una misma acción puede:

1. Enviar el texto al ESP32.
2. Mostrar el texto en la pantalla LCD.
3. Reproducir el texto mediante síntesis de voz.

## Seguimiento de la mano mediante webcam móvil

Como mejora al sistema se desarrolló un soporte para webcam controlado mediante un servomotor.

MediaPipe calcula el centro aproximado de la palma utilizando diferentes landmarks de la mano.

Se establece una zona muerta en la parte central de la imagen.

Mientras la mano permanezca dentro de esta zona, el servomotor no realiza ningún movimiento.

Cuando la mano se desplaza demasiado hacia alguno de los extremos, Python envía al ESP32 comandos como:

CAM:LEFT

o:

CAM:RIGHT

El ESP32 modifica gradualmente el ángulo del servomotor para orientar nuevamente la webcam hacia la posición de la mano.

La implementación utiliza pequeños desplazamientos y un intervalo mínimo entre comandos para evitar oscilaciones innecesarias del soporte.

## Sensores físicos

Durante el proyecto también se realizaron pruebas y calibraciones con sensores flexibles y un MPU6050.

Los sensores flexibles permiten obtener información relacionada con el grado de flexión de los dedos.

El MPU6050 proporciona información mediante:

- Acelerómetro.
- Giroscopio.

Estos sensores representan una posible segunda fuente de información para futuras versiones del proyecto.

Una evolución del sistema podría utilizar fusión multimodal:

Cámara  
+  
Sensores flexibles  
+  
MPU6050  
↓  
Modelo de reconocimiento  
↓  
Predicción final  

## Tecnologías utilizadas

- Python 3.11.9
- MediaPipe Tasks
- MediaPipe Hand Landmarker
- OpenCV
- NumPy
- Pandas
- Scikit-learn
- Random Forest
- MLPClassifier
- Joblib
- PySerial
- ESP32
- Arduino IDE
- LCD 20x4 I2C
- Servomotor
- Sensores flexibles
- MPU6050
- Text-to-Speech

## Objetivo del proyecto

El objetivo del proyecto es explorar la integración entre visión computacional, aprendizaje automático y sistemas embebidos para desarrollar una herramienta experimental de reconocimiento de Lengua de Señas Mexicana.

El sistema busca establecer una base tecnológica que pueda evolucionar hacia una herramienta capaz de disminuir barreras de comunicación entre personas que utilizan LSM y personas que no conocen esta lengua.

## Limitaciones

Este proyecto corresponde a un prototipo académico y experimental.

No pretende sustituir intérpretes profesionales de Lengua de Señas Mexicana ni representar completamente la estructura lingüística de la LSM.

Entre las principales limitaciones de la versión actual se encuentran:

- Dependencia de una cámara RGB.
- Sensibilidad a iluminación y oclusiones.
- Dataset desarrollado principalmente para el proyecto.
- Reconocimiento basado principalmente en landmarks de las manos.
- Necesidad de ampliar las pruebas con diferentes usuarios.
- Ausencia, por el momento, de información facial y corporal.
- Reconocimiento enfocado principalmente en dactilología y señas previamente entrenadas.

## Futuras mejoras

Entre las principales mejoras consideradas se encuentran:

- Reconocimiento simultáneo de dos manos.
- Reconocimiento de señas completas.
- Reconocimiento de palabras y vocabulario.
- Incorporación de una clase neutral.
- Ventana temporal deslizante para reducir la latencia.
- Entrenamiento con múltiples usuarios.
- Integración completa de sensores flexibles.
- Integración completa del MPU6050.
- Fusión multimodal entre visión y sensores físicos.
- Reconocimiento de secuencias temporales de duración variable.
- Comparación con modelos GRU, LSTM o TCN.
- Generación controlada de datos sintéticos.
- Mejora del seguimiento automático de la webcam.
- Integración de un sistema de audio completamente embebido.
- Desarrollo de una interfaz gráfica más completa.

## Estado del proyecto

El proyecto académico original se encuentra finalizado.

Este repositorio conserva la primera versión funcional desarrollada y se mantiene como base para futuras mejoras, experimentación y desarrollo de nuevas versiones enfocadas en reconocimiento multimodal y reconocimiento de señas más complejas.
