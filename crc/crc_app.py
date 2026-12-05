"""
SIMULADOR 1 — Control de errores CRC en señales (simulador interactivo).

Este módulo crea el panel del CRC dentro de la ventana principal
(ver aplicacion.py). Para abrirlo directamente:
    python -m crc.crc_app
"""

import os
import sys
import textwrap

# Permite ejecutar el archivo directamente (python crc/crc_app.py)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from matplotlib.patches import Rectangle

from comun import tema
from comun.navegacion import NavegacionEje
from comun.rapido import refrescar
from comun.ventana_paginas import VentanaPaginada
from crc import crc_logica as L
from crc.crc_teoria import PAGINAS_CRC

COLOR_DATOS = tema.CELESTE      # fondo de los bits del mensaje
COLOR_CRC = tema.DURAZNO        # fondo de los bits del CRC
COLOR_ERROR = "#F7A8A0"         # bits recibidos con error


class PanelCRC:
    def __init__(self, fig):
        self.fig = fig
        self.rng = np.random.default_rng()
        self.mensaje_entrada = "1101011011"
        self.nombre_polinomio = list(L.POLINOMIOS)[1]   # CRC-4
        self.polinomio_personalizado = "1101"
        self.sigma = 0.0
        self.bits_invertidos = set()
        self.ruido_base = self.rng.standard_normal(200 * L.MUESTRAS_POR_BIT)
        self._temporales = []          # textos y franjas que cambian en cada dibujo
        self._n_marcas = None
        self._rango = ((0, 14), (0, 14))

        self._construir_interfaz()

    # ==================================================================
    # Interfaz
    # ==================================================================
    def _construir_interfaz(self):
        f = self.fig

        # --- Panel de controles (columna izquierda) -------------------
        tema.panel(f, (0.008, 0.012, 0.262, 0.913), "#FFFFFF", radio=0.008)
        f.text(0.02, 0.9, "Mensaje (bits o texto):", fontsize=10, weight="bold")
        self.txt_mensaje = tema.caja_texto(f, [0.02, 0.858, 0.238, 0.034],
                                           self.mensaje_entrada, self._cambio_mensaje)
        f.text(0.02, 0.84, "Escribe y presiona Enter", fontsize=8, color=tema.TEXTO_SUAVE, va="top")

        f.text(0.02, 0.805, "Polinomio generador G(x):", fontsize=10, weight="bold")
        nombres = list(L.POLINOMIOS)
        self.radio_poli = tema.opciones(f, [0.02, 0.625, 0.238, 0.172], nombres,
                                        nombres.index(self.nombre_polinomio),
                                        self._cambio_polinomio, tema.LAVANDA, tema.MORADO_OSCURO, tam=9.5)

        f.text(0.02, 0.6, "Polinomio personalizado (bits):", fontsize=9.5)
        self.txt_pers = tema.caja_texto(f, [0.02, 0.558, 0.238, 0.034],
                                        self.polinomio_personalizado, self._cambio_personalizado)

        self.programar = tema.Programador(f, self.actualizar)
        self.sld_sigma = tema.deslizador(f, [0.08, 0.51, 0.14, 0.03], "Ruido σ", 0.0, 1.5,
                                         self.sigma, 0.05, tema.NARANJA, self._cambio_sigma)

        self.btn_ruido = tema.boton(f, [0.02, 0.452, 0.238, 0.042],
                                    "Nuevo ruido (otra muestra del canal)", self._nuevo_ruido)
        self.btn_limpiar = tema.boton(f, [0.02, 0.405, 0.238, 0.042],
                                      "Quitar errores forzados", self._limpiar)
        self.btn_division = tema.boton(f, [0.02, 0.358, 0.238, 0.042],
                                       "Ver división paso a paso", self._ver_division,
                                       tema.LILA, tema.LILA_HOVER)
        self.btn_teoria = tema.boton(f, [0.02, 0.305, 0.238, 0.046], "TEORÍA (explicación del tema)",
                                     self._ver_teoria, tema.AMARILLO, tema.AMARILLO_HOVER, tam=10.5)

        # Cuadro de información
        self.ax_info = tema.caja_info(f, [0.02, 0.022, 0.238, 0.272], tema.CELESTE)
        self.ax_info.text(0.04, 0.965, "Resultados", va="top", fontsize=10.5, weight="bold",
                          transform=self.ax_info.transAxes)
        self.txt_info = self.ax_info.text(0.04, 0.88, "", va="top", family="monospace",
                                          fontsize=8.4, transform=self.ax_info.transAxes)

        # --- Gráficas (derecha) ---------------------------------------
        self.ax_tx = f.add_axes([0.32, 0.525, 0.665, 0.295])
        self.ax_rx = f.add_axes([0.32, 0.12, 0.665, 0.295])
        self.banner = f.text(0.652, 0.885, "", ha="center", va="center", fontsize=14.5,
                             weight="bold", color=tema.TEXTO,
                             bbox=dict(boxstyle="round,pad=0.55", fc=tema.OK, ec="none"))

        # Elementos fijos de las dos gráficas (solo se actualizan sus datos)
        self.fondos = {}
        for ax, titulo in ((self.ax_tx, "Señal TRANSMITIDA (NRZ polar):  mensaje + CRC"),
                           (self.ax_rx, "Señal RECIBIDA (después del canal con ruido)")):
            ax.grid(False)
            ax.set_ylim(-2.6, 2.6)
            ax.set_title(titulo, fontsize=11.5, weight="bold", loc="left")
            ax.set_ylabel("Voltaje (V)")
            ax.tick_params(length=0)
            ax.axhline(0, color=tema.GRIS, lw=0.8, ls="--")
            datos = Rectangle((0, 0), 1, 1, transform=ax.get_xaxis_transform(),
                              color=COLOR_DATOS, zorder=0)
            crc = Rectangle((0, 0), 1, 1, transform=ax.get_xaxis_transform(),
                            color=COLOR_CRC, zorder=0)
            ax.add_patch(datos)
            ax.add_patch(crc)
            separadores, = ax.plot([], [], color="white", lw=0.8, zorder=0.5,
                                   transform=ax.get_xaxis_transform())
            self.fondos[ax] = (datos, crc, separadores)

        self.ln_tx, = self.ax_tx.plot([], [], color=tema.AZUL_OSCURO, lw=2.2)
        self.lbl_msg = self.ax_tx.text(0, -2.15, "MENSAJE", ha="center", fontsize=9,
                                       color=tema.AZUL_OSCURO, clip_on=True)
        self.lbl_crc = self.ax_tx.text(0, -2.15, "CRC", ha="center", fontsize=9,
                                       color=tema.NARANJA_OSCURO, clip_on=True)
        self.ln_rx_ruido, = self.ax_rx.plot([], [], color=tema.GRIS, lw=0.7, alpha=0.8,
                                            label="señal con ruido")
        self.ln_rx, = self.ax_rx.plot([], [], color=tema.VERDE_OSCURO, lw=2.2,
                                      label="bits decididos (muestra a la mitad del bit)")
        self.leg_rx = self.ax_rx.legend(loc="lower right", fontsize=8.5, framealpha=0.95)
        self.ax_rx.set_xlabel("Tiempo (en duración de bit)  —  número de bit")

        # Navegación: zoom, mover, atrás / adelante.  Un clic sin arrastrar
        # sobre la señal recibida invierte el bit.
        self.nav = NavegacionEje(f, [self.ax_tx, self.ax_rx], lambda: self._rango,
                                 al_clic=self._clic)
        self.nav.barra(0.32, 0.012, 0.43, alto=0.032)
        f.text(0.985, 0.028, "CLIC en un bit de abajo: invertirlo (error)\n"
               "Rueda: zoom  ·  Arrastrar: mover", ha="right", va="center", fontsize=8.5,
               style="italic", color=tema.TEXTO_SUAVE, linespacing=1.3)

    # ==================================================================
    # Eventos
    # ==================================================================
    def _cambio_mensaje(self, texto):
        self.mensaje_entrada = texto
        self.bits_invertidos.clear()
        self.nav.vista = None
        self.actualizar()

    def _cambio_polinomio(self, nombre):
        self.nombre_polinomio = nombre
        self.bits_invertidos.clear()
        self.actualizar()

    def _cambio_personalizado(self, texto):
        self.polinomio_personalizado = texto.strip()
        if self.nombre_polinomio == "Personalizado":
            self.bits_invertidos.clear()
            self.actualizar()

    def _cambio_sigma(self, valor):
        self.sigma = valor
        self.programar()

    def _nuevo_ruido(self, _evento=None):
        self.ruido_base = self.rng.standard_normal(len(self.ruido_base))
        self.actualizar()

    def _limpiar(self, _evento=None):
        self.bits_invertidos.clear()
        self.actualizar()

    def _clic(self, evento):
        """Clic sobre la gráfica de recepción: invierte el bit seleccionado."""
        if evento.inaxes is not self.ax_rx or evento.xdata is None:
            return
        i = int(np.floor(evento.xdata))
        if 0 <= i < len(self.trama_tx):
            self.bits_invertidos ^= {i}
            self.actualizar()

    def _ver_division(self, _evento=None):
        bloques = L.bloques_division(self.mensaje, self.generador)
        poli = L.polinomio_a_texto(self.generador)
        if len(poli) > 30:
            poli = f"grado {len(self.generador) - 1}"
        titulo = f"División módulo 2 — G(x) = {poli}"

        # Letra lo más grande posible sin salirse a lo ancho (fuente monoespaciada:
        # cada carácter mide ~0.6 veces el tamaño de la letra)
        ancho_disponible = 570          # puntos útiles dentro de la ventana
        mas_larga = max(len(linea) for b in bloques for linea in b) + 3
        letra = max(8.0, min(16.0, ancho_disponible / (0.61 * mas_larga)))

        # Cuántos renglones caben por página con esa letra
        alto_disponible = 330           # puntos útiles a lo alto
        cabe = max(8, int(alto_disponible / (1.45 * letra)))
        paginas, actual = [], []
        for bloque in bloques:
            if actual and len(actual) + len(bloque) + 1 > cabe:
                paginas.append(actual)
                actual = []
            actual += ["`" + linea for linea in bloque] + [""]
        if actual:
            paginas.append(actual)
        paginas = [(titulo, p) for p in paginas]
        VentanaPaginada("División paso a paso", paginas, tam_fuente=letra + 1,
                        interlineado=1.45 * letra / 410, color_cabecera=tema.LILA,
                        fraccion=0.8).mostrar()

    def _ver_teoria(self, _evento=None):
        VentanaPaginada("Teoría — CRC", PAGINAS_CRC).mostrar()

    # ==================================================================
    # Cálculo y dibujo
    # ==================================================================
    def _obtener_generador(self):
        if self.nombre_polinomio == "Personalizado":
            ok, msg = L.validar_polinomio(self.polinomio_personalizado)
            if not ok:
                return "1011", f"Polinomio inválido ({msg}); se usa 1011"
            return self.polinomio_personalizado, ""
        return L.POLINOMIOS[self.nombre_polinomio], ""

    def actualizar(self):
        # 1) Emisor
        self.mensaje, aviso_msg = L.interpretar_mensaje(self.mensaje_entrada)
        self.generador, aviso_gen = self._obtener_generador()
        self.crc, self.trama_tx, _ = L.calcular_crc(self.mensaje, self.generador)
        n = len(self.trama_tx)
        k = len(self.mensaje)
        self.bits_invertidos = {i for i in self.bits_invertidos if i < n}

        # 2) Canal + receptor
        tx = L.senal_nrz(self.trama_tx)
        rx, self.trama_rx = L.transmitir(self.trama_tx, self.sigma, self.ruido_base,
                                         self.bits_invertidos)
        residuo_rx, sin_error = L.verificar_trama(self.trama_rx, self.generador)
        errores = [i for i in range(n) if self.trama_rx[i] != self.trama_tx[i]]

        # 3) Gráficas (solo se actualizan los datos)
        t = np.arange(n * L.MUESTRAS_POR_BIT) / L.MUESTRAS_POR_BIT
        tam = max(5.5, min(12, 420 / n))
        for artista in self._temporales:
            artista.remove()
        self._temporales = []

        for ax in (self.ax_tx, self.ax_rx):
            datos, crc, separadores = self.fondos[ax]
            datos.set_x(0)
            datos.set_width(k)
            crc.set_x(k)
            crc.set_width(n - k)
            xs = np.repeat(np.arange(1, n, dtype=float), 3)
            ys = np.tile([0.0, 1.0, np.nan], n - 1)
            xs[2::3] = np.nan
            separadores.set_data(xs, ys)
            if self._n_marcas != n:                    # las marcas solo cambian con n
                ax.set_xticks(np.arange(n) + 0.5)
                ax.set_xticklabels([str(i) for i in range(n)], fontsize=tam * 0.75)
        self._n_marcas = n

        self.ln_tx.set_data(t, tx)
        for i, b in enumerate(self.trama_tx):
            self._temporales.append(self.ax_tx.text(
                i + 0.5, 1.85, b, ha="center", va="center", fontsize=tam, weight="bold",
                clip_on=True, color=tema.AZUL_OSCURO if i < k else tema.NARANJA_OSCURO))
        self.lbl_msg.set_x(k / 2)
        self.lbl_crc.set_x((k + n) / 2)

        for i in errores:
            self._temporales.append(self.ax_rx.axvspan(i, i + 1, color=COLOR_ERROR,
                                                       alpha=0.75, zorder=0.6))
        self.ln_rx_ruido.set_visible(self.sigma > 0)
        self.ln_rx_ruido.set_data(t, rx)
        self.ln_rx.set_data(t, L.senal_nrz(self.trama_rx))
        for i, b in enumerate(self.trama_rx):
            marca = " ✎" if i in self.bits_invertidos else ""
            self._temporales.append(self.ax_rx.text(
                i + 0.5, 1.85, b + marca, ha="center", va="center", fontsize=tam,
                weight="bold", clip_on=True,
                color=tema.CORAL_OSCURO if i in errores else tema.VERDE_OSCURO))

        self._rango = ((0, n), (0, n))
        self.nav.aplicar()

        # 4) Resultado
        if not errores and sin_error:
            texto, color = "✔  TRAMA CORRECTA — residuo 0, no hay errores", tema.OK
        elif errores and not sin_error:
            res_txt = residuo_rx if len(residuo_rx) <= 12 else residuo_rx[:8] + "…"
            texto, color = (f"✘  ERROR DETECTADO — residuo {res_txt} ≠ 0  "
                            f"({len(errores)} bit(s) erróneo(s))"), tema.ERROR
        else:
            texto, color = (f"⚠  ERROR NO DETECTADO — {len(errores)} bits erróneos "
                            "pero el residuo es 0"), tema.AVISO
        self.banner.set_text(texto)
        self.banner.get_bbox_patch().set_facecolor(color)

        # 5) Información
        def envolver(etiqueta, valor, ancho=30):
            partes = textwrap.wrap(valor, ancho) or [""]
            return textwrap.wrap(etiqueta, ancho + 4) + ["  " + p for p in partes]

        # Resumen corto (los bits completos ya se ven en las gráficas
        # y en «Ver división paso a paso»)
        r = len(self.generador) - 1
        info = []
        for aviso in (aviso_msg, aviso_gen):
            if aviso:
                info += textwrap.wrap("⚠ " + aviso, 34)
        def corto(bits):
            """Con muchos bits se muestra en hexadecimal (más corto de leer)."""
            if len(bits) <= 12:
                return bits
            return f"0x{int(bits, 2):0{(len(bits) + 3) // 4}X} (hex)"

        poli = L.polinomio_a_texto(self.generador)
        info += [f"Mensaje: k = {k} bits"]
        info += [f"G(x) = {poli}"] if len(poli) <= 30 else [f"G(x) de grado {r}"]
        info += [f"  en bits: {corto(self.generador)}"]
        info += [f"CRC ({r} bits): {corto(self.crc)}"]
        info += [f"Trama: {k} + {r} = {n} bits"]
        info += ["Residuo en el receptor:", f"  {corto(residuo_rx)}"]
        info += [f"Bits erróneos: {len(errores)} de {n}",
                 f"BER = {len(errores) / n:.2%}"]
        tam_info = 9.0 if len(info) <= 12 else max(6.5, 9.0 * 12 / len(info))
        self.txt_info.set_text("\n".join(info))
        self.txt_info.set_fontsize(tam_info)

        refrescar(self.fig)

    def artistas_dinamicos(self):
        """Partes que cambian seguido (se pintan con el dibujo rápido)."""
        fondos = [a for trio in self.fondos.values() for a in trio]
        return [*fondos, *self._temporales, self.ln_tx, self.lbl_msg, self.lbl_crc,
                self.ln_rx_ruido, self.ln_rx, self.leg_rx, self.banner, self.txt_info,
                self.sld_sigma.ax]

    def ejes_vigilados(self):
        """Si cambia la escala de estos ejes hace falta un dibujo completo."""
        return [self.ax_tx, self.ax_rx]


def main():
    from aplicacion import Aplicacion
    Aplicacion("crc").ejecutar()


if __name__ == "__main__":
    main()
