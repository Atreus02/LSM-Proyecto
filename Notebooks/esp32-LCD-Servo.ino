#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <ESP32Servo.h>

// ==========================================================
// CONFIGURACION LCD
// ==========================================================

// Direccion I2C 0x27
// 20 columnas
// 4 filas
LiquidCrystal_I2C lcd(0x27, 20, 4);

// Pines I2C
const int PIN_SDA = 21;
const int PIN_SCL = 22;

// ==========================================================
// CONFIGURACION SERVO
// ==========================================================

// Cambia este pin si utilizas otro GPIO
const int SERVO_PIN = 18;

Servo servoCamara;

// Posicion inicial de la camara
int anguloServo = 90;

// Limites mecanicos.
//
// No recomiendo dejar 0-180 desde el principio,
// porque el soporte podria golpearse contra sus limites.
const int ANGULO_MIN = 30;
const int ANGULO_MAX = 150;

// Cantidad de grados que avanza por cada comando.
//
// 3 grados produce movimientos relativamente pequenos
// y evita movimientos bruscos.
const int PASO_SERVO = 3;

// Invertir estas dos constantes si observas
// que la camara gira hacia el lado contrario.
const int DIRECCION_IZQUIERDA = -1;
const int DIRECCION_DERECHA = 1;

// ==========================================================
// VARIABLES
// ==========================================================

String mensajeSerial = "";
String textoActual = "";

// ==========================================================
// FUNCION PARA LIMITAR EL ANGULO
// ==========================================================

int limitarAngulo(int angulo) {

  if (angulo < ANGULO_MIN) {
    angulo = ANGULO_MIN;
  }

  if (angulo > ANGULO_MAX) {
    angulo = ANGULO_MAX;
  }

  return angulo;
}

// ==========================================================
// ACTUALIZAR SERVO
// ==========================================================

void moverServo(int direccion) {

  anguloServo += direccion * PASO_SERVO;

  anguloServo = limitarAngulo(
    anguloServo
  );

  servoCamara.write(
    anguloServo
  );

  Serial.print("SERVO:");
  Serial.println(anguloServo);
}

// ==========================================================
// CENTRAR CAMARA
// ==========================================================

void centrarCamara() {

  anguloServo = 90;

  servoCamara.write(
    anguloServo
  );

  Serial.println("SERVO:CENTER");
}

// ==========================================================
// LIMPIAR FILA LCD
// ==========================================================

void limpiarFila(int fila) {

  lcd.setCursor(0, fila);

  lcd.print(
    "                    "
  );
}

// ==========================================================
// MOSTRAR TEXTO EN LCD
// ==========================================================

void mostrarTexto(String texto) {

  lcd.clear();

  lcd.setCursor(0, 0);

  lcd.print(
    "Texto LSM:"
  );

  // Tres filas disponibles:
  //
  // 3 x 20 caracteres
  //
  // = 60 caracteres

  const int capacidadTexto = 60;

  if (
    texto.length()
    > capacidadTexto
  ) {

    texto = texto.substring(
      texto.length()
      - capacidadTexto
    );
  }

  for (
    int i = 0;
    i < texto.length();
    i++
  ) {

    int fila = 1 + (i / 20);

    int columna = i % 20;

    if (fila > 3) {

      break;
    }

    lcd.setCursor(
      columna,
      fila
    );

    lcd.print(
      texto[i]
    );
  }
}

// ==========================================================
// MOSTRAR ESTADO
// ==========================================================

void mostrarEstado(
  String estado
) {

  limpiarFila(0);

  lcd.setCursor(0, 0);

  lcd.print(
    "Estado: "
  );

  if (
    estado.length() > 12
  ) {

    estado = estado.substring(
      0,
      12
    );
  }

  lcd.print(
    estado
  );
}

// ==========================================================
// SETUP
// ==========================================================

void setup() {

  // --------------------------------------------------------
  // SERIAL
  // --------------------------------------------------------

  Serial.begin(
    115200
  );

  // --------------------------------------------------------
  // I2C
  // --------------------------------------------------------

  Wire.begin(
    PIN_SDA,
    PIN_SCL
  );

  // --------------------------------------------------------
  // LCD
  // --------------------------------------------------------

  lcd.init();

  lcd.backlight();

  lcd.clear();

  lcd.setCursor(
    0,
    0
  );

  lcd.print(
    "Traductor LSM"
  );

  lcd.setCursor(
    0,
    1
  );

  lcd.print(
    "ESP32 conectado"
  );

  lcd.setCursor(
    0,
    2
  );

  lcd.print(
    "Esperando texto..."
  );

  // --------------------------------------------------------
  // SERVO
  // --------------------------------------------------------

  servoCamara.setPeriodHertz(
    50
  );

  // Rango estandar inicial para muchos servos.
  servoCamara.attach(
    SERVO_PIN,
    500,
    2400
  );

  delay(300);

  centrarCamara();

  Serial.println(
    "ESP32_LISTO"
  );
}

// ==========================================================
// LOOP
// ==========================================================

void loop() {

  if (
    Serial.available() > 0
  ) {

    mensajeSerial = (
      Serial.readStringUntil('\n')
    );

    mensajeSerial.trim();

    // ======================================================
    // TEXTO PARA LCD
    //
    // TXT:HOLA
    // ======================================================

    if (
      mensajeSerial.startsWith(
        "TXT:"
      )
    ) {

      textoActual = (
        mensajeSerial.substring(4)
      );

      mostrarTexto(
        textoActual
      );

      Serial.println(
        "OK:TXT"
      );
    }

    // ======================================================
    // LIMPIAR LCD
    //
    // CLR:
    // ======================================================

    else if (
      mensajeSerial
      == "CLR:"
    ) {

      textoActual = "";

      lcd.clear();

      lcd.setCursor(
        0,
        0
      );

      lcd.print(
        "Traductor LSM"
      );

      lcd.setCursor(
        0,
        1
      );

      lcd.print(
        "Texto borrado"
      );

      Serial.println(
        "OK:CLR"
      );
    }

    // ======================================================
    // ESTADO
    //
    // STATE:ACTIVO
    // ======================================================

    else if (
      mensajeSerial.startsWith(
        "STATE:"
      )
    ) {

      String estado = (
        mensajeSerial.substring(6)
      );

      mostrarEstado(
        estado
      );

      Serial.println(
        "OK:STATE"
      );
    }

    // ======================================================
    // MOVER CAMARA A LA IZQUIERDA
    //
    // CAM:LEFT
    // ======================================================

    else if (
      mensajeSerial
      == "CAM:LEFT"
    ) {

      moverServo(
        DIRECCION_IZQUIERDA
      );

      Serial.println(
        "OK:CAM_LEFT"
      );
    }

    // ======================================================
    // MOVER CAMARA A LA DERECHA
    //
    // CAM:RIGHT
    // ======================================================

    else if (
      mensajeSerial
      == "CAM:RIGHT"
    ) {

      moverServo(
        DIRECCION_DERECHA
      );

      Serial.println(
        "OK:CAM_RIGHT"
      );
    }

    // ======================================================
    // CENTRAR CAMARA
    //
    // CAM:CENTER
    // ======================================================

    else if (
      mensajeSerial
      == "CAM:CENTER"
    ) {

      centrarCamara();

      Serial.println(
        "OK:CAM_CENTER"
      );
    }

    // ======================================================
    // PING
    // ======================================================

    else if (
      mensajeSerial
      == "PING"
    ) {

      Serial.println(
        "PONG"
      );
    }

    // ======================================================
    // COMANDO DESCONOCIDO
    // ======================================================

    else {

      Serial.print(
        "ERROR:COMANDO_DESCONOCIDO:"
      );

      Serial.println(
        mensajeSerial
      );
    }
  }
}
