"""Contenido teórico del Simulador 1: control de errores con CRC."""

from crc.crc_logica import division_mod2


def _ejemplo_compacto(mensaje="100100", generador="1101"):
    """Arma las líneas de un ejemplo corto de división módulo 2."""
    r = len(generador) - 1
    crc, pasos = division_mod2(mensaje + "0" * r, generador)
    lineas = [f"`  {mensaje}{'0' * r}   ← mensaje + {r} ceros"]
    for paso in pasos:
        p = paso["pos"]
        lineas.append(f"`⊕ {' ' * p}{generador}")
        lineas.append(f"`  {paso['despues']}")
    lineas.append(f"`  Residuo = {crc}   →   Trama = {mensaje}{crc}")
    return lineas


PAGINAS_CRC = [
    ("1. ¿Qué es la detección de errores?", [
        "Cuando se transmiten datos por un canal (cable, fibra óptica, aire), el ruido",
        "puede cambiar algunos bits: un 1 se recibe como 0, o un 0 como 1.",
        "",
        "Para darse cuenta, el emisor agrega bits redundantes calculados a partir",
        "del mensaje. El receptor repite el cálculo y, si no coincide, sabe que hubo error.",
        "",
        "# Métodos más comunes",
        "•  Bit de paridad: 1 bit que hace par (o impar) la cantidad de unos.",
        "•  Checksum (suma de verificación): suma de bloques de datos.",
        "•  CRC (Cyclic Redundancy Check, Verificación de Redundancia Cíclica).",
        "",
        "El CRC es el más usado en la práctica: Ethernet, Wi-Fi, USB, Bluetooth,",
        "archivos ZIP y PNG, discos duros... porque es barato de calcular en hardware",
        "y detecta muchísimos tipos de errores.",
    ]),
    ("2. Bits como polinomios y aritmética módulo 2", [
        "El CRC trata cada cadena de bits como un polinomio con coeficientes 0 o 1.",
        "Cada bit es el coeficiente de una potencia de x, de izquierda a derecha:",
        "",
        r"= 1101   →   $1\cdot x^3 + 1\cdot x^2 + 0\cdot x + 1 \;=\; x^3 + x^2 + 1$",
        "",
        "El emisor y el receptor acuerdan un polinomio generador G(x).",
        "Si G(x) tiene grado r, se escribe con r + 1 bits y el CRC tendrá r bits.",
        r"     $G(x) = x^3 + x + 1$   →   1011   (r = 3, el CRC mide 3 bits)",
        "",
        "# Aritmética módulo 2",
        "Sumar y restar son lo mismo: la operación XOR (⊕). No hay acarreos.",
        "`     0 ⊕ 0 = 0     0 ⊕ 1 = 1     1 ⊕ 0 = 1     1 ⊕ 1 = 0",
        "Por eso la división se hace con XOR en lugar de restas normales.",
    ]),
    ("3. Cálculo del CRC en el emisor", [
        "# Procedimiento",
        "1.  Se toma el mensaje M(x) de k bits.",
        r"2.  Se agregan r ceros al final (equivale a multiplicar: $M(x)\cdot x^r$).",
        "3.  Se divide entre G(x) con división módulo 2: cada vez que el bit líder",
        "     es 1, se hace XOR con el generador; si es 0, se recorre un lugar.",
        "4.  El residuo R(x), de r bits, es el CRC.",
        r"5.  Se transmite la trama $T(x) = M(x)\cdot x^r + R(x)$, es decir:",
        "     el mensaje original seguido del CRC.",
        "",
        "# Propiedad clave",
        "T(x) siempre es divisible exactamente entre G(x): su residuo es 0.",
        "Eso es lo que el receptor va a comprobar.",
    ]),
    ("4. Ejemplo resuelto:  M = 100100,  G = 1101  (x³ + x² + 1)", [
        "Grado r = 3, así que se agregan 3 ceros al mensaje:",
        "",
        *_ejemplo_compacto(),
        "",
        "! Puedes ver esta división para cualquier mensaje con «Ver división paso a paso».",
    ]),
    ("5. Verificación en el receptor", [
        "El receptor divide la trama recibida T'(x) entre el mismo G(x):",
        "",
        "•  Residuo = 0    →  se asume que la trama llegó bien.",
        "•  Residuo ≠ 0    →  ERROR DETECTADO: la trama se descarta y se pide",
        "                         que se retransmita (protocolos ARQ).",
        "",
        r"Si el canal suma un patrón de error E(x):   $T'(x) = T(x) + E(x)$",
        "El error pasa SIN detectarse solo si E(x) es múltiplo exacto de G(x),",
        "algo muy poco probable con un buen generador.",
        "",
        "# Qué errores detecta un CRC de grado r",
        "•  Todos los errores de 1 bit y de 2 bits (con un G(x) bien elegido).",
        "•  Todos los errores con número impar de bits, si G(x) tiene el factor (x + 1).",
        "•  Todas las ráfagas de errores de longitud ≤ r.",
        "Importante: el CRC detecta errores, pero NO los corrige.",
    ]),
    ("6. Polinomios generadores estándar", [
        r"#  CRC-8:   $x^8 + x^2 + x + 1$",
        "     Usado en ATM, sensores y buses de comunicación pequeños.",
        "",
        r"#  CRC-16-CCITT:   $x^{16} + x^{12} + x^5 + 1$",
        "     Usado en Bluetooth, X.25, HDLC y tarjetas SD.",
        "",
        "#  CRC-32 (IEEE 802.3):",
        r"     $x^{32} + x^{26} + x^{23} + x^{22} + x^{16} + x^{12} + x^{11} + x^{10}$",
        r"           $+\, x^8 + x^7 + x^5 + x^4 + x^2 + x + 1$",
        "     Usado en Ethernet, Wi-Fi, ZIP, PNG y SATA.",
        "",
        "Mientras mayor es el grado, más bits de CRC se agregan y menor es la",
        "probabilidad de que un error pase sin detectarse (≈ 1 / 2ʳ).",
    ]),
    ("7. La señal en el canal", [
        "# La señal",
        "Los bits se envían como señal digital NRZ polar:  1 → +1 V,  0 → −1 V.",
        "El canal agrega ruido gaussiano con desviación estándar σ.",
        "El receptor muestrea la mitad de cada bit y decide: nivel > 0 → 1;  si no → 0.",
        "Con mucho ruido algunas decisiones fallan y aparecen bits erróneos.",
    ]),
]
