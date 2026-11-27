Traductor de Lengua de Señas Mexicana mediante Visión Computacional
Este proyecto presenta un prototipo funcional para el reconocimiento de dactilología de la Lengua de Señas Mexicana (LSM) mediante visión computacional y aprendizaje automático.

El sistema utiliza una cámara RGB convencional para detectar la mano del usuario en tiempo real. A partir de cada imagen, MediaPipe Hand Landmarker obtiene 21 landmarks tridimensionales de la mano, representados mediante sus coordenadas X, Y y Z.

En lugar de clasificar únicamente una imagen estática, el sistema trabaja con secuencias de 20 frames. Esto permite representar tanto configuraciones estáticas de la mano como letras que contienen movimiento.

Arquitectura
El flujo principal del sistema es:

Cámara ↓ OpenCV ↓ MediaPipe Hand Landmarker ↓ 21 landmarks tridimensionales ↓ Secuencia de 20 frames ↓ Normalización de landmarks ↓ Modelo Random Forest ↓ Predicción ↓ Texto reconocido ↓ ESP32 + LCD / Síntesis de voz

Procesamiento de los datos
Cada frame contiene:

21 landmarks.
Coordenada X.
Coordenada Y.
Coordenada Z.
Por lo tanto:

21 landmarks × 3 coordenadas = 63 características por frame.

Cada muestra contiene 20 frames:

20 frames × 63 características = 1260 variables por muestra.

Antes de ingresar los datos al modelo se aplica una normalización híbrida.

La muñeca, correspondiente al landmark 0, se utiliza como referencia para representar la posición relativa de los demás landmarks.

El tamaño de la mano se normaliza utilizando como referencia la distancia entre:

Landmark 0: muñeca.
Landmark 9: base del dedo medio.
La trayectoria de la muñeca respecto al primer frame se conserva para evitar perder información temporal importante en señas que requieren movimiento.

De esta forma, el modelo depende menos de la posición absoluta de la mano, su distancia a la cámara y su tamaño aparente, pero conserva información relacionada con la forma y el movimiento de la seña.

Machine Learning
Durante el desarrollo se compararon dos modelos:

Random Forest.
Multi-Layer Perceptron (MLP).
En las pruebas iniciales realizadas con las primeras letras del dataset, Random Forest presentó el mejor desempeño y fue utilizado como modelo principal para la inferencia en tiempo real.

El modelo utiliza predict_proba() para obtener la probabilidad asignada a cada clase.

Además, el sistema aplica:

Umbral mínimo de confianza.
Confirmación mediante predicciones consecutivas.
Bloqueo temporal de letras repetidas.
Reinicio de la secuencia cuando se pierde la mano.
Estas condiciones ayudan a disminuir falsos positivos durante el reconocimiento en tiempo real.

Hardware
El prototipo integra:

Computadora con Python.
Webcam RGB.
ESP32.
Pantalla LCD 20x4 mediante I2C.
Comunicación USB Serial.
Soporte móvil para webcam mediante servomotor.
Síntesis de voz desde la computadora.
También se realizaron pruebas y calibraciones con:

Sensores flexibles.
MPU6050.
Estos sensores forman parte de una posible evolución multimodal del proyecto.

Pantalla LCD
El ESP32 recibe información desde Python mediante comunicación serial.

El protocolo utiliza comandos como:

TXT:HOLA

para mostrar una cadena en la pantalla LCD y:

CLR:

para borrar el texto.

También pueden enviarse comandos relacionados con el estado del sistema.

Seguimiento de la mano
La webcam puede instalarse sobre un soporte móvil controlado mediante un servomotor.

MediaPipe calcula la posición horizontal aproximada del centro de la palma. Cuando la mano se encuentra fuera de una zona central establecida, Python envía una orden al ESP32 para corregir gradualmente el ángulo de la cámara.

Se utiliza una zona muerta para evitar que pequeños movimientos naturales de la mano provoquen oscilaciones constantes del servomotor.

Salida de voz
El texto reconocido puede reproducirse mediante síntesis de voz desde la computadora.

Al activar la salida, el mismo texto puede:

Mostrarse en la pantalla LCD.
Reproducirse mediante audio.
Esto transforma la salida del modelo en una interfaz de comunicación visual y auditiva.

Objetivo
El objetivo del proyecto es explorar el uso de visión computacional, aprendizaje automático y sistemas embebidos como base tecnológica para disminuir barreras de comunicación entre personas que utilizan Lengua de Señas Mexicana y personas que no conocen este sistema de comunicación.

Este repositorio representa una primera versión funcional y experimental.

No pretende sustituir intérpretes profesionales ni representar la totalidad lingüística de la Lengua de Señas Mexicana.

Tecnologías
Python 3.11.9
MediaPipe Tasks
OpenCV
NumPy
Pandas
Scikit-learn
Random Forest
MLPClassifier
Joblib
PySerial
ESP32
LCD 20x4 I2C
Servomotor
Text-to-Speech
Próximas mejoras
Algunas extensiones consideradas para futuras versiones son:

Reconocimiento simultáneo de dos manos.
Reconocimiento de vocabulario y señas completas.
Ventana temporal deslizante para reducir latencia.
Clase neutral para reducir falsos positivos.
Entrenamiento con múltiples usuarios.
Integración completa de sensores flexibles.
Integración del MPU6050.
Fusión entre información visual y sensores físicos.
Reconocimiento de secuencias de duración variable.
Comparación con modelos temporales como GRU o TCN.
Generación controlada de datos sintéticos.
Mejora de la interfaz física y sistema de audio.
Estado del proyecto
El proyecto académico original se encuentra finalizado.

Este repositorio conserva la versión funcional desarrollada durante el proyecto y servirá como base para futuras mejoras orientadas a experimentación, investigación y portafolio.
