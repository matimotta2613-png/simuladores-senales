"""
Panel de MODULACIÓN DIGITAL (ASK, FSK, BPSK, QPSK, 16-QAM) del Simulador 2.
Se dibuja dentro de la ventana que crea modulacion/mod_app.py.

Para que sea fluido, las líneas y los puntos se crean una sola vez y en
cada cambio solo se actualizan sus datos.
"""

import textwrap

import numpy as np
from matplotlib.patches import Rectangle

from comun import tema
from comun.navegacion import NavegacionEje
from comun.rapido import refrescar, techo
from comun.ventana_paginas import VentanaPaginada
from modulacion import digital_logica as L
from modulacion.digital_teoria import PAGINAS_DIGITAL

VALORES_INICIALES = {"Rb": 5, "fc": 20, "A": 1.0, "df": 5.0, "ebn0": 12.0}
BITS_INICIALES = "1011001110100100"
COLOR_ERROR = "#F7A8A0"


def _verticales(xs):
    """Coordenadas para dibujar muchas líneas verticales con un solo Line2D."""
    xs = np.asarray(xs, dtype=float)
    x = np.repeat(xs, 3)
    y = np.tile([0.0, 1.0, np.nan], len(xs))
    x[2::3] = np.nan
    return x, y


class PanelDigital:
    def __init__(self, fig):
        self.fig = fig
        self.rng = np.random.default_rng()
        self.entrada_bits = BITS_INICIALES
        self.tipo = "BPSK"
        self.seleccionado = None           # símbolo resaltado con un clic
        self.ruido_base = self.rng.standard_normal(200_000)
        self.z_rx = np.zeros(1, dtype=complex)
        self._actualizando = False
        self._rango_t = ((0, 1), (0, 1))
        self._rango_f = ((0, 50), (0, L.FS / 2))
        self._temporales = []              # textos y franjas que cambian en cada dibujo
        self.programar = tema.Programador(fig, self.actualizar)
        self._construir()

    # ==================================================================
    # Interfaz
    # ==================================================================
    def _construir(self):
        f = self.fig
        tema.panel(f, (0.008, 0.012, 0.262, 0.913), "#FFFFFF", radio=0.008)

        f.text(0.02, 0.9, "Secuencia de bits:", fontsize=10, weight="bold")
        self.txt_bits = tema.caja_texto(f, [0.02, 0.858, 0.238, 0.034], self.entrada_bits,
                                        self._cambio_bits)
        f.text(0.02, 0.84, "Escribe 0 y 1 y presiona Enter (máx. 48 bits)", fontsize=8,
               color=tema.TEXTO_SUAVE, va="top")
        self.btn_azar = tema.boton(f, [0.02, 0.775, 0.238, 0.042], "Generar bits aleatorios",
                                   self._bits_azar, tema.LILA, tema.LILA_HOVER)

        f.text(0.02, 0.755, "Tipo de modulación:", fontsize=10, weight="bold")
        self.radio_tipo = tema.opciones(f, [0.02, 0.6, 0.238, 0.145], L.TIPOS,
                                        L.TIPOS.index(self.tipo), self._cambio_tipo,
                                        tema.LAVANDA, tema.MORADO_OSCURO, 10.5)

        f.text(0.02, 0.578, "Parámetros:", fontsize=10, weight="bold")
        definicion = [
            ("Rb", "Tasa Rb (bit/s)", 1, 10, 1, tema.AZUL),
            ("fc", "Portadora fc (Hz)", 5, 100, 1, tema.GRIS),
            ("A", "Amplitud A (V)", 0.2, 2.0, 0.1, tema.MORADO),
            ("df", "FSK Δf (Hz)", 1, 20, 0.5, tema.VERDE),
            ("ebn0", "Ruido Eb/N0 (dB)", -5, 30, 0.5, tema.NARANJA),
        ]
        self.sliders = {}
        y = 0.535
        for clave, etiqueta, vmin, vmax, paso, color in definicion:
            self.sliders[clave] = tema.deslizador(
                f, [0.13, y, 0.098, 0.028], etiqueta, vmin, vmax, VALORES_INICIALES[clave],
                paso, color, self.programar)
            y -= 0.042

        self.btn_ruido = tema.boton(f, [0.02, 0.32, 0.116, 0.044], "Nuevo ruido",
                                    self._nuevo_ruido)
        self.btn_reset = tema.boton(f, [0.142, 0.32, 0.116, 0.044], "Restablecer",
                                    self._restablecer)
        self.btn_teoria = tema.boton(f, [0.02, 0.268, 0.238, 0.046], "TEORÍA (explicación del tema)",
                                     self._ver_teoria, tema.AMARILLO, tema.AMARILLO_HOVER, 10.5)

        self.ax_info = tema.caja_info(f, [0.02, 0.022, 0.238, 0.235], tema.CELESTE)
        self.ax_info.text(0.04, 0.965, "Parámetros calculados", va="top", fontsize=10.5,
                          weight="bold", transform=self.ax_info.transAxes)
        self.txt_info = self.ax_info.text(0.04, 0.85, "", va="top", fontsize=9,
                                          transform=self.ax_info.transAxes, linespacing=1.45)
        self.txt_avisos = self.ax_info.text(
            0.04, 0.04, "", va="bottom", fontsize=8.3, transform=self.ax_info.transAxes,
            linespacing=1.3, bbox=dict(boxstyle="round,pad=0.35", fc=tema.AVISO, ec="none"))

        # --- Gráficas -------------------------------------------------
        self.ax_bits = f.add_axes([0.315, 0.725, 0.435, 0.135])
        self.ax_sig = f.add_axes([0.315, 0.43, 0.435, 0.235], sharex=self.ax_bits)
        self.ax_fft = f.add_axes([0.315, 0.08, 0.435, 0.205])
        self.ax_const = f.add_axes([0.81, 0.42, 0.175, 0.44])
        self.ax_res = tema.caja_info(f, [0.775, 0.022, 0.212, 0.335], tema.MENTA)

        # Bits
        ax = self.ax_bits
        ax.grid(False)
        self.tit_bits = tema.titulo(ax)
        self.ln_nivel, = ax.plot([], [], color=tema.AZUL_OSCURO, lw=2.2, drawstyle="steps-post",
                                 zorder=3)
        ax.set_ylim(-0.85, 1.75)
        ax.set_yticks([0, 1])
        ax.set_ylabel("bit")
        ax.tick_params(labelbottom=False)
        ax.text(-0.005, 1.4, "Tx ", transform=ax.get_yaxis_transform(), ha="right",
                va="center", fontsize=8.5, color=tema.AZUL_OSCURO, weight="bold")
        ax.text(-0.005, -0.5, "Rx ", transform=ax.get_yaxis_transform(), ha="right",
                va="center", fontsize=8.5, color=tema.VERDE_OSCURO, weight="bold")

        # Señal modulada
        ax = self.ax_sig
        self.tit_sig = tema.titulo(ax)
        self.ln_r, = ax.plot([], [], color=tema.CORAL, lw=0.9, alpha=0.85,
                             label="recibida (con ruido)")
        self.ln_s, = ax.plot([], [], color=tema.MORADO_OSCURO, lw=1.3, label="transmitida s(t)")
        self.ln_div, = ax.plot([], [], color=tema.BORDE, lw=0.8,
                               transform=ax.get_xaxis_transform())
        self.leg_sig = ax.legend(loc="upper right", fontsize=8.5, ncol=2)
        ax.set_ylabel("V")
        ax.set_xlabel("Tiempo (s)")

        # Símbolo seleccionado (se resalta en bits y señal)
        self.sel = []
        for a in (self.ax_bits, self.ax_sig):
            r = Rectangle((0, 0), 0, 1, transform=a.get_xaxis_transform(),
                          color=tema.LILA_HOVER, alpha=0.55, zorder=0.4, visible=False)
            a.add_patch(r)
            self.sel.append(r)

        # Espectro
        ax = self.ax_fft
        self.rect_bw = Rectangle((0, 0), 1, 1, transform=ax.get_xaxis_transform(),
                                 color=tema.DURAZNO, alpha=0.9, label="ancho de banda")
        ax.add_patch(self.rect_bw)
        self.ln_fv, = ax.plot([], [], color=tema.GRIS, ls=":", lw=1,
                              transform=ax.get_xaxis_transform())
        self.ln_S, = ax.plot([], [], color=tema.MORADO_OSCURO, lw=1.2)
        self.leg_fft = ax.legend(handles=[self.rect_bw], loc="upper right", fontsize=8.5)
        ax.set_title("ESPECTRO de la señal modulada (FFT)", fontsize=11, weight="bold", loc="left")
        ax.set_xlabel("Frecuencia (Hz)")
        ax.set_ylabel("|S(f)|")

        # Constelación
        ax = self.ax_const
        ax.set_aspect("equal", adjustable="box")
        ax.set_anchor("E")
        ax.axhline(0, color=tema.GRIS, lw=0.8)
        ax.axvline(0, color=tema.GRIS, lw=0.8)
        self.ln_fronteras, = ax.plot([], [], color=tema.NARANJA, lw=1.4, ls="--")
        self.sc_rx = ax.scatter([], [], s=22, alpha=0.85, zorder=3, edgecolors="white",
                                linewidths=0.5)
        self.sc_ideal = ax.scatter([], [], s=110, facecolors="none",
                                   edgecolors=tema.MORADO_OSCURO, linewidths=1.8, zorder=4)
        self.sc_sel = ax.scatter([0], [0], s=260, facecolors="none", edgecolors=tema.TEXTO,
                                 linewidths=2, zorder=6, visible=False)
        ax.tick_params(labelsize=8)
        ax.set_title("CONSTELACIÓN\n(clic en un punto para ubicarlo)", fontsize=10.5,
                     weight="bold")

        # Resultados
        self.txt_estado = self.ax_res.text(
            0.04, 0.965, "", va="top", fontsize=10.5, weight="bold",
            transform=self.ax_res.transAxes,
            bbox=dict(boxstyle="round,pad=0.3", fc=tema.OK, ec="none"))
        self.txt_res = self.ax_res.text(0.04, 0.85, "", va="top", family="monospace",
                                        fontsize=8.4, transform=self.ax_res.transAxes)

        # Navegación
        self.nav_t = NavegacionEje(f, [self.ax_bits, self.ax_sig], lambda: self._rango_t)
        self.nav_t.barra(0.315, 0.888, 0.435)
        self.nav_f = NavegacionEje(f, [self.ax_fft], lambda: self._rango_f)
        f.text(0.75, 0.302, "Rueda: zoom · Arrastrar: mover",
               ha="right", fontsize=8, color=tema.TEXTO_SUAVE, style="italic")

        f.canvas.mpl_connect("button_press_event", self._clic)

    # ==================================================================
    # Eventos
    # ==================================================================
    def _cambio_bits(self, texto):
        if self._actualizando:
            return
        self.entrada_bits = texto
        self.seleccionado = None
        self.nav_t.vista = None
        self.actualizar()

    def _bits_azar(self, _evento=None):
        n = max(16, len(L.limpiar_bits(self.entrada_bits)[0]))
        bits = L.bits_aleatorios(n, self.rng)
        self.entrada_bits = bits
        self._actualizando = True
        self.txt_bits.set_val(bits)
        self._actualizando = False
        self.seleccionado = None
        self.actualizar()

    def _cambio_tipo(self, tipo):
        self.tipo = tipo
        self.seleccionado = None
        self.programar()

    def _nuevo_ruido(self, _evento=None):
        self.ruido_base = self.rng.standard_normal(len(self.ruido_base))
        self.actualizar()

    def _restablecer(self, _evento=None):
        self._actualizando = True
        for clave, s in self.sliders.items():
            s.set_val(VALORES_INICIALES[clave])
        self._actualizando = False
        self.seleccionado = None
        self.nav_t.vista = None
        self.nav_f.vista = None
        self.actualizar()

    def _ver_teoria(self, _evento=None):
        VentanaPaginada("Teoría — Modulación digital", PAGINAS_DIGITAL).mostrar()

    def _clic(self, evento):
        """Clic en la constelación: resalta el símbolo recibido más cercano."""
        if evento.inaxes is not self.ax_const or evento.xdata is None:
            return
        if not self.ax_const.get_visible():
            return
        punto = complex(evento.xdata, evento.ydata)
        i = int(np.argmin(np.abs(self.z_rx - punto)))
        self.seleccionado = None if self.seleccionado == i else i
        self.actualizar()

    # ==================================================================
    # Cálculo y dibujo
    # ==================================================================
    def actualizar(self):
        if self._actualizando:
            return
        v = {k: s.val for k, s in self.sliders.items()}
        Rb, fc, A, df, ebn0 = int(v["Rb"]), v["fc"], v["A"], v["df"], v["ebn0"]
        tipo = self.tipo
        k = L.BITS_POR_SIMBOLO[tipo]

        # 1) Transmisor
        bits_usuario, aviso_bits = L.limpiar_bits(self.entrada_bits)
        bits, relleno = L.rellenar(bits_usuario, k)
        simbolos = L.mapear(bits, tipo, A)
        t, s, sps = L.modular(simbolos, tipo, fc, Rb, df)

        # 2) Canal: AWGN según Eb/N0
        sigma = L.sigma_ruido(tipo, A, ebn0, sps)
        if len(self.ruido_base) < len(s):
            self.ruido_base = self.rng.standard_normal(len(s))
        r = s + sigma * self.ruido_base[: len(s)]

        # 3) Receptor
        self.z_rx = L.demodular(r, tipo, fc, Rb, df)
        bits_rx = L.decidir(self.z_rx, tipo, A)
        errores = [i for i in range(len(bits)) if bits[i] != bits_rx[i]]
        n_sim = len(simbolos)
        sim_mal = {i // k for i in errores}
        ber = len(errores) / len(bits)
        bw = L.ancho_de_banda(tipo, Rb, df)
        Ts = k / Rb
        tb = 1 / Rb
        total = n_sim * Ts
        if self.seleccionado is not None and self.seleccionado >= n_sim:
            self.seleccionado = None
        if tipo == "FSK":
            f0, f1 = L.frecuencias_fsk(fc, df)

        # Borrar los textos y franjas del dibujo anterior
        for artista in self._temporales:
            artista.remove()
        self._temporales = []

        # ---- Bits ---------------------------------------------------
        ax = self.ax_bits
        for j in range(n_sim):
            self._temporales.append(ax.axvspan(
                j * Ts, (j + 1) * Ts, color=tema.CELESTE if j % 2 == 0 else tema.DURAZNO, zorder=0))
        for i in errores:
            self._temporales.append(ax.axvspan(i * tb, (i + 1) * tb, ymax=0.32,
                                               color=COLOR_ERROR, zorder=0.5))
        niveles = [1.0 if b == "1" else 0.0 for b in bits]
        self.ln_nivel.set_data(np.arange(len(bits) + 1) * tb, niveles + niveles[-1:])
        tam = max(6, min(11, 260 / len(bits)))
        for i, (b_tx, b_rx) in enumerate(zip(bits, bits_rx)):
            x = (i + 0.5) * tb
            color_tx = tema.GRIS if i >= len(bits_usuario) else tema.AZUL_OSCURO
            self._temporales.append(ax.text(x, 1.4, b_tx, ha="center", va="center", fontsize=tam,
                                            weight="bold", color=color_tx, clip_on=True))
            self._temporales.append(ax.text(
                x, -0.5, b_rx, ha="center", va="center", fontsize=tam, weight="bold", clip_on=True,
                color=tema.CORAL_OSCURO if i in errores else tema.VERDE_OSCURO))
        agrupado = f" — {k} bits por símbolo (franjas de color)" if k > 1 else ""
        self.tit_bits.set_text(f"Bits TRANSMITIDOS (arriba) y RECIBIDOS (abajo){agrupado}")

        # ---- Señal modulada -----------------------------------------
        if tipo == "FSK":
            f_min, f_max = max(0.0, f0 - 2 * Rb), f1 + 2 * Rb
        else:
            f_min, f_max = max(0.0, fc - bw), fc + bw
        self.ln_r.set_data(t, L.filtrar_banda(r, f_min, f_max))
        self.ln_s.set_data(t, s)
        self.ln_div.set_data(*_verticales(np.arange(1, n_sim) * Ts))
        tope = techo(max(np.max(np.abs(s)), 0.2) * 1.6)
        self.ax_sig.set_ylim(-tope, tope)
        self.tit_sig.set_text(f"Señal MODULADA en {tipo}")
        for rect in self.sel:
            rect.set_visible(self.seleccionado is not None)
            if self.seleccionado is not None:
                rect.set_x(self.seleccionado * Ts)
                rect.set_width(Ts)

        # ---- Espectro -----------------------------------------------
        frec, S = L.espectro(s)
        self.ln_S.set_data(frec, S)
        if tipo == "FSK":
            self.rect_bw.set_x(f0 - Rb)
            self.rect_bw.set_width(f1 - f0 + 2 * Rb)
            self.ln_fv.set_data(*_verticales([f0, f1]))
        else:
            self.rect_bw.set_x(fc - bw / 2)
            self.rect_bw.set_width(bw)
            self.ln_fv.set_data(*_verticales([fc]))
        self.leg_fft.get_texts()[0].set_text(f"ancho de banda ≈ {bw:.1f} Hz")
        self.ax_fft.set_ylim(0, techo(max(S.max() * 1.15, 0.02)))

        # ---- Constelación -------------------------------------------
        self._dibujar_constelacion(tipo, A, sim_mal)

        # ---- Navegación ---------------------------------------------
        self._rango_t = ((0, total), (0, total))
        margen = techo(max(bw * 1.5, 4 * Rb))
        self._rango_f = ((max(0, fc - margen), fc + margen), (0, L.FS / 2))
        self.nav_t.aplicar()
        self.nav_f.aplicar()

        # ---- Información -------------------------------------------
        info = [f"Modulación: {tipo}",
                f"Bits por símbolo: k = {k}",
                f"Tasa de bits:   Rb = {Rb} bit/s",
                f"Tasa de símbolos: Rs = {Rb / k:g} baudios",
                f"Duración de símbolo: Ts = {Ts * 1000:g} ms",
                f"Ancho de banda ≈ {bw:.1f} Hz",
                f"Eficiencia = {Rb / bw:.2f} bit/s/Hz"]
        if tipo == "FSK":
            info.append(f"f0 = {f0:g} Hz (bit 0),  f1 = {f1:g} Hz (bit 1)")
        avisos = []
        if aviso_bits:
            avisos.append("⚠ " + aviso_bits)
        if relleno:
            avisos.append(f"⚠ Se agregaron {relleno} ceros (gris) para\n    completar el último símbolo")
        if tipo == "FSK" and f0 <= 0:
            avisos.append("⚠ f0 ≤ 0 Hz: sube fc o baja Δf")
        elif tipo != "FSK" and fc < bw:
            avisos.append("⚠ fc debería ser mayor que el ancho\n    de banda: sube fc")
        if tipo == "FSK" and 2 * df < Rb / 2:
            avisos.append("⚠ Δf muy pequeño: los tonos se confunden")
        self.txt_info.set_text("\n".join(info))
        renglones = len(info) + 2 * len(avisos)
        self.txt_info.set_fontsize(9 if renglones <= 8 else 8.4)
        self.txt_info.set_linespacing(1.3 if renglones <= 7 else 1.18)
        self.txt_avisos.set_text("\n".join(avisos))
        self.txt_avisos.set_visible(bool(avisos))

        # ---- Resultados del receptor --------------------------------
        def bloque(etiqueta, cadena):
            return [etiqueta] + ["  " + p for p in textwrap.wrap(cadena, 24)]

        res = bloque("Bits Tx:", bits) + bloque("Bits Rx:", bits_rx)
        res += [f"Bits erróneos: {len(errores)} de {len(bits)}",
                f"BER medida  = {ber:.3f}",
                f"BER teórica = {L.ber_teorica(tipo, ebn0):.2e}",
                f"Eb/N0 = {ebn0:g} dB"]
        if self.seleccionado is not None:
            p = self.z_rx[self.seleccionado]
            res.append(f"Símbolo {self.seleccionado}: ({p.real:+.2f}, {p.imag:+.2f})")
        ok = not errores
        self.txt_estado.set_text("✔ Sin errores" if ok else f"✘ {len(errores)} bit(s) con error")
        self.txt_estado.get_bbox_patch().set_facecolor(tema.OK if ok else tema.ERROR)
        self.txt_res.set_text("\n".join(res))
        self.txt_res.set_fontsize(8.4 if len(res) <= 14 else max(6.5, 8.4 * 14 / len(res)))

        refrescar(self.fig)

    def artistas_dinamicos(self):
        """Partes que cambian seguido (se pintan con el dibujo rápido)."""
        return [self.ln_nivel, self.tit_bits, *self._temporales, *self.sel,
                self.ln_r, self.ln_s, self.ln_div, self.leg_sig, self.tit_sig,
                self.rect_bw, self.ln_fv, self.ln_S, self.leg_fft,
                self.ln_fronteras, self.sc_rx, self.sc_ideal, self.sc_sel,
                self.txt_info, self.txt_avisos, self.txt_estado, self.txt_res,
                *[s.ax for s in self.sliders.values()]]

    def ejes_vigilados(self):
        """Si cambia la escala de estos ejes hace falta un dibujo completo."""
        return [self.ax_bits, self.ax_sig, self.ax_fft, self.ax_const]

    # ------------------------------------------------------------------
    def _dibujar_constelacion(self, tipo, A, sim_mal):
        ax = self.ax_const
        lim = A * 1.6
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)

        # Fronteras de decisión (todas en un solo Line2D separado por NaN)
        g = 2 * lim
        segmentos = []
        if tipo == "ASK":
            segmentos = [((A / 2, -g), (A / 2, g))]
        elif tipo == "BPSK":
            segmentos = [((0, -g), (0, g))]
        elif tipo == "QPSK":
            segmentos = [((0, -g), (0, g)), ((-g, 0), (g, 0))]
        elif tipo == "16-QAM":
            d = A / (3 * np.sqrt(2))
            for c in (-2 * d, 0, 2 * d):
                segmentos += [((c, -g), (c, g)), ((-g, c), (g, c))]
        elif tipo == "FSK":
            segmentos = [((-g, -g), (g, g))]
        xs, ys = [], []
        for (x0, y0), (x1, y1) in segmentos:
            xs += [x0, x1, np.nan]
            ys += [y0, y1, np.nan]
        self.ln_fronteras.set_data(xs, ys)

        # Puntos recibidos
        z = self.z_rx
        self.sc_rx.set_offsets(np.column_stack([z.real, z.imag]))
        self.sc_rx.set_facecolor([tema.CORAL_OSCURO if j in sim_mal else tema.VERDE_OSCURO
                                  for j in range(len(z))])

        # Puntos ideales y su etiqueta de bits
        ideal = L.constelacion_ideal(tipo, A)
        self.sc_ideal.set_offsets([(p.real, p.imag) for _, p in ideal])
        for grupo, p in ideal:
            self._temporales.append(ax.text(
                p.real, p.imag + lim * 0.09, grupo, ha="center", va="bottom",
                fontsize=8 if len(ideal) <= 4 else 6.8,
                color=tema.MORADO_OSCURO, weight="bold", zorder=5,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8)))

        self.sc_sel.set_visible(self.seleccionado is not None)
        if self.seleccionado is not None:
            p = z[self.seleccionado]
            self.sc_sel.set_offsets([(p.real, p.imag)])

        if tipo == "FSK":
            ax.set_xlabel("correlador f0", fontsize=9)
            ax.set_ylabel("correlador f1", fontsize=9)
        else:
            ax.set_xlabel("I (en fase)", fontsize=9)
            ax.set_ylabel("Q (cuadratura)", fontsize=9)
