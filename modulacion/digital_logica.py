"""
Lógica de la modulación DIGITAL: ASK, FSK, BPSK, QPSK y 16-QAM.
Sin interfaz gráfica, para poder probarla por separado.

Idea general:
  1. Los bits se agrupan en símbolos (k bits por símbolo).
  2. Cada símbolo se convierte en un punto (I, Q) de la constelación.
  3. s(t) = I·cos(2π fc t) − Q·sin(2π fc t)  durante cada símbolo.
  4. El canal suma ruido gaussiano (AWGN) según Eb/N0.
  5. El receptor correlaciona con cos y sin para recuperar (I, Q) y decide.
"""

import math

import numpy as np

FS = 2000          # muestras por segundo
MAX_BITS = 48

TIPOS = ("ASK", "FSK", "BPSK", "QPSK", "16-QAM")
BITS_POR_SIMBOLO = {"ASK": 1, "FSK": 1, "BPSK": 1, "QPSK": 2, "16-QAM": 4}

# Código Gray para 2 bits -> nivel (16-QAM usa uno por eje)
_GRAY_NIVEL = {"00": -3, "01": -1, "11": 1, "10": 3}
_NIVEL_GRAY = {v: k for k, v in _GRAY_NIVEL.items()}


# ----------------------------------------------------------------------
# Bits
# ----------------------------------------------------------------------
def bits_aleatorios(n, rng=None):
    rng = rng or np.random.default_rng()
    return "".join(rng.choice(["0", "1"], size=n))


def limpiar_bits(entrada):
    """Deja solo 0 y 1. Regresa (bits, aviso)."""
    bits = "".join(c for c in entrada if c in "01")
    aviso = ""
    if len(bits) != len(entrada.replace(" ", "")):
        aviso = "Se ignoraron caracteres que no son 0 o 1"
    if not bits:
        return "10110010", "Secuencia vacía: se usa 10110010"
    if len(bits) > MAX_BITS:
        bits, aviso = bits[:MAX_BITS], f"Se recortó a {MAX_BITS} bits"
    return bits, aviso


def rellenar(bits, k):
    """Agrega ceros al final para completar el último símbolo."""
    faltan = (-len(bits)) % k
    return bits + "0" * faltan, faltan


# ----------------------------------------------------------------------
# Constelaciones
# ----------------------------------------------------------------------
def _punto(grupo, tipo, A):
    """Grupo de bits -> número complejo I + jQ."""
    if tipo == "ASK":
        return complex(A if grupo == "1" else 0.0, 0)
    if tipo == "BPSK":
        return complex(A if grupo == "1" else -A, 0)
    if tipo == "QPSK":
        a = A / math.sqrt(2)
        return complex(a if grupo[0] == "0" else -a, a if grupo[1] == "0" else -a)
    if tipo == "16-QAM":
        d = A / (3 * math.sqrt(2))     # el punto de la esquina mide A
        return complex(_GRAY_NIVEL[grupo[:2]] * d, _GRAY_NIVEL[grupo[2:]] * d)
    if tipo == "FSK":
        # Ejes = salida del correlador de f0 y de f1
        return complex(A, 0) if grupo == "0" else complex(0, A)
    raise ValueError(tipo)


def mapear(bits, tipo, A):
    k = BITS_POR_SIMBOLO[tipo]
    return np.array([_punto(bits[i:i + k], tipo, A) for i in range(0, len(bits), k)])


def constelacion_ideal(tipo, A):
    """Lista de (grupo_de_bits, punto) con todos los símbolos posibles."""
    k = BITS_POR_SIMBOLO[tipo]
    grupos = [format(i, f"0{k}b") for i in range(2 ** k)]
    return [(g, _punto(g, tipo, A)) for g in grupos]


def energia_por_bit(tipo, A):
    puntos = np.array([p for _, p in constelacion_ideal(tipo, A)])
    es = np.mean(np.abs(puntos) ** 2)
    return es / BITS_POR_SIMBOLO[tipo]


# ----------------------------------------------------------------------
# Modulación
# ----------------------------------------------------------------------
def muestras_por_simbolo(tipo, Rb, fs=FS):
    Rs = Rb / BITS_POR_SIMBOLO[tipo]
    return int(round(fs / Rs))


def frecuencias_fsk(fc, df):
    """f0 representa el 0 y f1 el 1."""
    return fc - df, fc + df


def modular(simbolos, tipo, fc, Rb, df=0.0, fs=FS):
    """Regresa (t, s, sps)."""
    sps = muestras_por_simbolo(tipo, Rb, fs)
    t = np.arange(len(simbolos) * sps) / fs
    if tipo == "FSK":
        f0, f1 = frecuencias_fsk(fc, df)
        es_uno = np.repeat(simbolos.imag > 0, sps)
        amp = np.repeat(np.abs(simbolos), sps)
        f = np.where(es_uno, f1, f0)
        return t, amp * np.cos(2 * np.pi * f * t), sps
    I = np.repeat(simbolos.real, sps)
    Q = np.repeat(simbolos.imag, sps)
    s = I * np.cos(2 * np.pi * fc * t) - Q * np.sin(2 * np.pi * fc * t)
    return t, s, sps


def sigma_ruido(tipo, A, ebn0_db, sps):
    """
    Desviación del ruido por muestra para lograr el Eb/N0 pedido.
    En el correlador cada eje queda con varianza N0/2.
    """
    eb = energia_por_bit(tipo, A)
    n0 = eb / (10 ** (ebn0_db / 10))
    return math.sqrt(n0 / 2 * sps / 2)


def demodular(r, tipo, fc, Rb, df=0.0, fs=FS):
    """Correlador coherente: regresa un punto (I + jQ) por símbolo recibido."""
    sps = muestras_por_simbolo(tipo, Rb, fs)
    n = len(r) // sps
    t = (np.arange(n * sps) / fs).reshape(n, sps)
    r = r[: n * sps].reshape(n, sps)
    if tipo == "FSK":
        f0, f1 = frecuencias_fsk(fc, df)
        z0 = 2 / sps * np.sum(r * np.cos(2 * np.pi * f0 * t), axis=1)
        z1 = 2 / sps * np.sum(r * np.cos(2 * np.pi * f1 * t), axis=1)
        return z0 + 1j * z1
    I = 2 / sps * np.sum(r * np.cos(2 * np.pi * fc * t), axis=1)
    Q = -2 / sps * np.sum(r * np.sin(2 * np.pi * fc * t), axis=1)
    return I + 1j * Q


def decidir(z, tipo, A):
    """Convierte los puntos recibidos en bits (decisión por regiones)."""
    bits = []
    for p in z:
        if tipo == "ASK":
            bits.append("1" if p.real > A / 2 else "0")
        elif tipo == "BPSK":
            bits.append("1" if p.real > 0 else "0")
        elif tipo == "FSK":
            bits.append("1" if p.imag > p.real else "0")
        elif tipo == "QPSK":
            bits.append(("0" if p.real > 0 else "1") + ("0" if p.imag > 0 else "1"))
        elif tipo == "16-QAM":
            d = A / (3 * math.sqrt(2))
            def nivel(v):
                return int(np.clip(2 * np.floor(v / d / 2) + 1, -3, 3))
            bits.append(_NIVEL_GRAY[nivel(p.real)] + _NIVEL_GRAY[nivel(p.imag)])
    return "".join(bits)


# ----------------------------------------------------------------------
# Medidas
# ----------------------------------------------------------------------
def _q(x):
    return 0.5 * math.erfc(x / math.sqrt(2))


def ber_teorica(tipo, ebn0_db):
    g = 10 ** (ebn0_db / 10)
    if tipo in ("BPSK", "QPSK"):
        return _q(math.sqrt(2 * g))
    if tipo in ("ASK", "FSK"):          # OOK y FSK coherentes
        return _q(math.sqrt(g))
    if tipo == "16-QAM":                # aproximación con código Gray
        return 0.75 * _q(math.sqrt(0.8 * g))
    raise ValueError(tipo)


def ancho_de_banda(tipo, Rb, df=0.0):
    """Ancho de banda (lóbulo principal, de nulo a nulo) en Hz."""
    Rs = Rb / BITS_POR_SIMBOLO[tipo]
    if tipo == "FSK":
        return 2 * df + 2 * Rb
    return 2 * Rs


def espectro(s, fs=FS):
    n = len(s)
    S = np.abs(np.fft.rfft(s)) / n
    S[1:] *= 2
    return np.fft.rfftfreq(n, 1 / fs), S


def filtrar_banda(r, f_min, f_max, fs=FS):
    """Filtro pasa banda ideal (solo para mostrar la señal recibida)."""
    R = np.fft.rfft(r)
    f = np.fft.rfftfreq(len(r), 1 / fs)
    R[(f < f_min) | (f > f_max)] = 0
    return np.fft.irfft(R, n=len(r))
