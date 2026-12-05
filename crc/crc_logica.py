"""
Lógica del CRC (Cyclic Redundancy Check) y del canal de transmisión.
Este módulo no tiene nada de interfaz gráfica, así se puede probar por separado.
"""

import numpy as np

# Polinomios generadores disponibles en el simulador
POLINOMIOS = {
    "CRC-3   (x³+x+1)": "1011",
    "CRC-4   (x⁴+x+1)": "10011",
    "CRC-8   (x⁸+x²+x+1)": "100000111",
    "CRC-16-CCITT": "10001000000100001",
    "CRC-32 (Ethernet)": "100000100110000010001110110110111",
    "Personalizado": None,
}

_SUPERINDICES = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

MUESTRAS_POR_BIT = 40  # resolución de la señal dibujada


# ----------------------------------------------------------------------
# Utilidades de bits
# ----------------------------------------------------------------------
def es_binario(cadena):
    """True si la cadena solo contiene 0 y 1 (y no está vacía)."""
    return len(cadena) > 0 and set(cadena) <= {"0", "1"}


def texto_a_bits(texto):
    """Convierte texto a bits (8 bits por byte, codificación UTF-8)."""
    return "".join(f"{byte:08b}" for byte in texto.encode("utf-8"))


def interpretar_mensaje(entrada, max_bits=48):
    """
    Si la entrada son solo 0/1 se toma como bits; si no, se convierte
    el texto a binario. Regresa (bits, aviso).
    """
    entrada = entrada.strip().replace(" ", "")
    if entrada == "":
        return "1", "Mensaje vacío: se usa '1'"
    if es_binario(entrada):
        bits, aviso = entrada, ""
    else:
        bits, aviso = texto_a_bits(entrada), f"Texto '{entrada}' convertido a binario (UTF-8)"
    if len(bits) > max_bits:
        bits = bits[:max_bits]
        aviso = f"Mensaje recortado a {max_bits} bits"
    return bits, aviso


def validar_polinomio(generador):
    """El generador debe ser binario, tener al menos 2 bits y empezar en 1."""
    if not es_binario(generador):
        return False, "El polinomio solo puede tener 0 y 1"
    if len(generador) < 2:
        return False, "El polinomio debe tener al menos 2 bits"
    if generador[0] != "1":
        return False, "El bit más significativo debe ser 1"
    return True, ""


def polinomio_a_texto(generador):
    """'1011' -> 'x³ + x + 1'"""
    grado = len(generador) - 1
    terminos = []
    for i, bit in enumerate(generador):
        exponente = grado - i
        if bit != "1":
            continue
        if exponente == 0:
            terminos.append("1")
        elif exponente == 1:
            terminos.append("x")
        else:
            terminos.append("x" + str(exponente).translate(_SUPERINDICES))
    return " + ".join(terminos)


# ----------------------------------------------------------------------
# División módulo 2 y CRC
# ----------------------------------------------------------------------
def division_mod2(dividendo, generador):
    """
    División polinómica módulo 2 (restas = XOR).
    Regresa (residuo, pasos). Cada paso es un dict con la posición donde
    se aplicó el XOR, la cadena antes y la cadena después.
    """
    bits = [int(b) for b in dividendo]
    gen = [int(b) for b in generador]
    n = len(gen)
    pasos = []
    for i in range(len(bits) - n + 1):
        if bits[i] == 1:  # solo se resta cuando el bit líder es 1
            antes = "".join(map(str, bits))
            for j in range(n):
                bits[i + j] ^= gen[j]
            pasos.append({"pos": i, "antes": antes, "despues": "".join(map(str, bits))})
    residuo = "".join(map(str, bits[-(n - 1):]))
    return residuo, pasos


def calcular_crc(mensaje, generador):
    """Regresa (crc, trama, pasos)."""
    r = len(generador) - 1
    dividendo = mensaje + "0" * r          # M(x) · x^r
    crc, pasos = division_mod2(dividendo, generador)
    return crc, mensaje + crc, pasos


def verificar_trama(trama, generador):
    """El receptor divide la trama entre G(x). Residuo 0 => sin errores detectados."""
    residuo, _ = division_mod2(trama, generador)
    return residuo, set(residuo) == {"0"}


def bloques_division(mensaje, generador):
    """
    La división paso a paso en bloques de líneas: el encabezado, un bloque
    por cada paso (para no partir un paso entre dos páginas) y el resultado.
    """
    r = len(generador) - 1
    dividendo = mensaje + "0" * r
    crc, pasos = division_mod2(dividendo, generador)
    bloques = [[f"Generador G = {generador}  (grado r = {r})",
                "Mensaje M:",
                "    " + mensaje,
                f"Mensaje + {r} ceros:",
                "    " + mensaje + "0" * r]]
    for k, paso in enumerate(pasos, start=1):
        p = paso["pos"]
        bloques.append([f"Paso {k}: el bit {p} vale 1 → XOR con G",
                        "    " + paso["antes"],
                        "  ⊕ " + " " * p + generador,
                        "    " + " " * p + "-" * len(generador),
                        "    " + paso["despues"]])
    bloques.append([f"Residuo (CRC) = últimos {r} bits:",
                    "    " + " " * (len(dividendo) - r) + crc,
                    "Trama a transmitir (mensaje + CRC):",
                    "    " + mensaje + crc])
    return bloques


def formatear_division(mensaje, generador):
    """Genera las líneas de texto de la división paso a paso."""
    r = len(generador) - 1
    dividendo = mensaje + "0" * r
    crc, pasos = division_mod2(dividendo, generador)
    lineas = [
        f"Mensaje M         = {mensaje}",
        f"Generador G       = {generador}   (grado r = {r})",
        f"M · x^{r} (+{r} ceros) = {mensaje} {'0' * r}",
        "",
    ]
    for k, paso in enumerate(pasos, start=1):
        p = paso["pos"]
        lineas.append(f"Paso {k}: el bit {p} vale 1 → XOR con G")
        lineas.append("    " + paso["antes"])
        lineas.append("  ⊕ " + " " * p + generador)
        lineas.append("    " + " " * p + "-" * len(generador))
        lineas.append("    " + paso["despues"])
        lineas.append("")
    lineas.append(f"Residuo (CRC) = últimos {r} bits = {crc}")
    lineas.append(f"Trama a transmitir = {mensaje} + {crc} = {mensaje}{crc}")
    return lineas


# ----------------------------------------------------------------------
# Señal y canal
# ----------------------------------------------------------------------
def senal_nrz(bits, mpb=MUESTRAS_POR_BIT):
    """Codificación NRZ polar: 1 -> +1 V, 0 -> -1 V."""
    niveles = np.array([1.0 if b == "1" else -1.0 for b in bits])
    return np.repeat(niveles, mpb)


def decidir_bits(senal, n_bits, mpb=MUESTRAS_POR_BIT):
    """
    El receptor toma una muestra a la mitad de cada bit y decide con
    umbral 0:  muestra > 0 -> '1',  si no -> '0'.
    """
    muestras = senal[: n_bits * mpb].reshape(n_bits, mpb)[:, mpb // 2]
    return "".join("1" if v > 0 else "0" for v in muestras)


def transmitir(trama, sigma, ruido_base, bits_invertidos=(), mpb=MUESTRAS_POR_BIT):
    """
    Simula el canal:
      - bits_invertidos: posiciones que el usuario invirtió a mano (error forzado)
      - sigma: desviación estándar del ruido gaussiano
      - ruido_base: realización de ruido normal estándar (se escala por sigma)
    Regresa (senal_recibida, bits_decididos).
    """
    trama_canal = list(trama)
    for i in bits_invertidos:
        if 0 <= i < len(trama_canal):
            trama_canal[i] = "0" if trama_canal[i] == "1" else "1"
    senal = senal_nrz("".join(trama_canal), mpb) + sigma * ruido_base[: len(trama) * mpb]
    return senal, decidir_bits(senal, len(trama), mpb)
