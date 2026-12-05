"""
Lógica del Simulador 2: modulación de señales analógicas (AM, FM y PM).
Sin interfaz gráfica, para poder probarla por separado.
"""

import numpy as np

FS = 4000          # frecuencia de muestreo (muestras por segundo)
DURACION = 2.0     # segundos simulados (frecuencias enteras -> periodos completos)

TIPOS = ("AM", "FM", "PM")
FORMAS = ("Senoidal", "Cuadrada", "Triangular")


def eje_tiempo(fs=FS, duracion=DURACION):
    return np.arange(int(fs * duracion)) / fs


def forma_normalizada(t, fm, forma):
    """Señal moduladora con amplitud 1 (valores entre -1 y 1)."""
    fase = 2 * np.pi * fm * t
    if forma == "Senoidal":
        return np.sin(fase)
    if forma == "Cuadrada":
        return np.where(np.sin(fase) >= 0, 1.0, -1.0)
    if forma == "Triangular":
        return (2 / np.pi) * np.arcsin(np.sin(fase))
    raise ValueError(f"Forma desconocida: {forma}")


def portadora(t, Ac, fc):
    """c(t) = Ac · cos(2π fc t)"""
    return Ac * np.cos(2 * np.pi * fc * t)


def modular(t, x, tipo, Ac, fc, fm, indice, fs=FS):
    """
    x: moduladora normalizada (entre -1 y 1).
    indice: μ para AM, β para FM y PM.

      AM:  s(t) = Ac [1 + μ x(t)] cos(2π fc t)
      FM:  s(t) = Ac cos(2π fc t + 2π Δf ∫x dt),   Δf = β · fm
      PM:  s(t) = Ac cos(2π fc t + β x(t))
    """
    w = 2 * np.pi * fc * t
    if tipo == "AM":
        return Ac * (1 + indice * x) * np.cos(w)
    if tipo == "FM":
        delta_f = indice * fm
        integral = np.cumsum(x) / fs
        return Ac * np.cos(w + 2 * np.pi * delta_f * integral)
    if tipo == "PM":
        return Ac * np.cos(w + indice * x)
    raise ValueError(f"Tipo desconocido: {tipo}")


def agregar_ruido(s, sigma, ruido_base):
    """Ruido blanco gaussiano aditivo (AWGN) de desviación estándar sigma."""
    return s + sigma * ruido_base[: len(s)]


def snr_db(senal, ruido):
    p_ruido = np.mean(ruido ** 2)
    if p_ruido == 0:
        return np.inf
    return 10 * np.log10(np.mean(senal ** 2) / p_ruido)


def ancho_de_banda(tipo, fm, indice):
    """AM: 2·fm.   FM y PM: regla de Carson 2(β + 1)·fm."""
    if tipo == "AM":
        return 2 * fm
    return 2 * (indice + 1) * fm


def constante_modulador(tipo, Am, fm, indice):
    """Sensibilidad del modulador que produce ese índice con esa amplitud Am."""
    if Am == 0:
        return float("nan"), ""
    if tipo == "AM":
        return indice / Am, "kₐ = μ / Aₘ"               # 1/V
    if tipo == "FM":
        return indice * fm / Am, "k_f = Δf / Aₘ (Hz/V)"
    return indice / Am, "k_p = β / Aₘ (rad/V)"


def espectro(s, fs=FS):
    """Espectro de amplitud de un solo lado (FFT)."""
    n = len(s)
    S = np.abs(np.fft.rfft(s)) / n
    S[1:] *= 2
    f = np.fft.rfftfreq(n, 1 / fs)
    return f, S


# ----------------------------------------------------------------------
# Demodulación
# ----------------------------------------------------------------------
def senal_analitica(s):
    """Transformada de Hilbert por FFT: s + j·H{s}."""
    n = len(s)
    S = np.fft.fft(s)
    h = np.zeros(n)
    h[0] = 1
    if n % 2 == 0:
        h[n // 2] = 1
        h[1:n // 2] = 2
    else:
        h[1:(n + 1) // 2] = 2
    return np.fft.ifft(S * h)


def pasa_bajas(x, fc_corte, fs=FS):
    """Filtro pasa bajas ideal (en frecuencia)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / fs)
    X[f > fc_corte] = 0
    return np.fft.irfft(X, n=len(x))


def demodular(s, t, tipo, Ac, fc, fm, indice, fs=FS):
    """
    Recupera la moduladora normalizada (entre -1 y 1):
      AM -> detector de envolvente
      FM -> discriminador: derivada de la fase instantánea
      PM -> detector de fase
    """
    if indice <= 0:
        return np.zeros_like(s)
    z = senal_analitica(s)
    corte = fc / 2
    if tipo == "AM":
        envolvente = pasa_bajas(np.abs(z), corte, fs)
        return (envolvente / Ac - 1) / indice
    fase = np.unwrap(np.angle(z)) - 2 * np.pi * fc * t
    if tipo == "FM":
        f_inst = np.gradient(fase) * fs / (2 * np.pi)      # desviación de frecuencia (Hz)
        return pasa_bajas(f_inst, corte, fs) / (indice * fm)
    fase = pasa_bajas(fase - np.mean(fase), corte, fs)
    return fase / indice
