"""
Panel de MODULACIÓN ANALÓGICA (AM, FM, PM) del Simulador 2.
Se dibuja dentro de la ventana que crea modulacion/mod_app.py.

Para que sea fluido, las líneas de las gráficas se crean una sola vez
y en cada cambio solo se actualizan sus datos (set_data).
"""

import numpy as np
from matplotlib.patches import Rectangle

from comun import tema
from comun.navegacion import NavegacionEje
from comun.rapido import refrescar, techo
from comun.ventana_paginas import VentanaPaginada
from modulacion import analogica_logica as L
from modulacion.analogica_teoria import PAGINAS_ANALOGICA

VALORES_INICIALES = {"Ac": 1.0, "fc": 100, "Am": 1.0, "fm": 5.0, "indice": 0.7, "sigma": 0.0}


class PanelAnalogico:
    def __init__(self, fig):
        self.fig = fig
        self.rng = np.random.default_rng()
        self.t = L.eje_tiempo()
        self.ruido_base = self.rng.standard_normal(len(self.t))
        self.tipo = "AM"
        self.forma = "Senoidal"
        self._actualizando = False
        self._rango_t = ((0, 0.4), (0, L.DURACION))
        self._rango_f = ((50, 150), (0, L.FS / 2))
        self.programar = tema.Programador(fig, self.actualizar)
        self._construir()

    # ==================================================================
    # Interfaz
    # ==================================================================
    def _construir(self):
        f = self.fig
        tema.panel(f, (0.008, 0.012, 0.262, 0.913), "#FFFFFF", radio=0.008)

        f.text(0.02, 0.9, "Tipo de modulación:", fontsize=10, weight="bold")
        self.radio_tipo = tema.opciones(f, [0.02, 0.79, 0.112, 0.1], L.TIPOS, 0,
                                        self._cambio_tipo, tema.LAVANDA, tema.MORADO_OSCURO, 10.5)
        f.text(0.145, 0.9, "Forma moduladora:", fontsize=10, weight="bold")
        self.radio_forma = tema.opciones(f, [0.145, 0.79, 0.113, 0.1], L.FORMAS, 0,
                                         self._cambio_forma, tema.CELESTE, tema.AZUL_OSCURO, 10)

        f.text(0.02, 0.765, "Parámetros de las señales:", fontsize=10, weight="bold")
        definicion = [
            ("Ac", "Ac portadora (V)", 0.1, 3.0, 0.1, tema.GRIS),
            ("fc", "fc portadora (Hz)", 20, 200, 1, tema.GRIS),
            ("Am", "Am moduladora (V)", 0.1, 3.0, 0.1, tema.AZUL),
            ("fm", "fm moduladora (Hz)", 1, 20, 0.5, tema.AZUL),
            ("indice", "Índice μ", 0.0, 5.0, 0.05, tema.CORAL),
            ("sigma", "Ruido σ (V)", 0.0, 2.0, 0.02, tema.NARANJA),
        ]
        self.sliders = {}
        y = 0.722
        for clave, etiqueta, vmin, vmax, paso, color in definicion:
            self.sliders[clave] = tema.deslizador(
                f, [0.13, y, 0.098, 0.028], etiqueta, vmin, vmax, VALORES_INICIALES[clave],
                paso, color, self.programar)
            y -= 0.042

        self.check = tema.casillas(f, [0.02, 0.418, 0.238, 0.07],
                                   ["Mostrar señal demodulada", "Mostrar envolvente"],
                                   [True, True], self.programar)

        self.btn_ruido = tema.boton(f, [0.02, 0.362, 0.116, 0.044], "Nuevo ruido",
                                    self._nuevo_ruido)
        self.btn_reset = tema.boton(f, [0.142, 0.362, 0.116, 0.044], "Restablecer",
                                    self._restablecer)
        self.btn_teoria = tema.boton(f, [0.02, 0.31, 0.238, 0.046], "TEORÍA (explicación del tema)",
                                     self._ver_teoria, tema.AMARILLO, tema.AMARILLO_HOVER, 10.5)

        self.ax_info = tema.caja_info(f, [0.02, 0.022, 0.238, 0.275], tema.CELESTE)
        self.ax_info.text(0.04, 0.965, "Resultados", va="top", fontsize=10.5, weight="bold",
                          transform=self.ax_info.transAxes)
        self.txt_info = self.ax_info.text(0.04, 0.86, "", va="top", fontsize=9,
                                          transform=self.ax_info.transAxes, linespacing=1.25)
        self.txt_avisos = self.ax_info.text(
            0.04, 0.025, "", va="bottom", fontsize=8.3, transform=self.ax_info.transAxes,
            linespacing=1.4, bbox=dict(boxstyle="round,pad=0.4", fc=tema.AVISO, ec="none"))

        # --- Gráficas -------------------------------------------------
        x0, ancho = 0.32, 0.665
        self.ax_mod = f.add_axes([x0, 0.718, ancho, 0.122])
        self.ax_port = f.add_axes([x0, 0.548, ancho, 0.11], sharex=self.ax_mod)
        self.ax_s = f.add_axes([x0, 0.365, ancho, 0.122], sharex=self.ax_mod)
        self.ax_fft = f.add_axes([x0, 0.075, ancho, 0.135])
        t = self.t

        ax = self.ax_mod
        self.tit_mod = tema.titulo(ax)
        self.ln_m, = ax.plot(t, t * 0, color=tema.AZUL_OSCURO, lw=2.2, label="m(t) original")
        self.ln_d, = ax.plot(t, t * 0, color=tema.VERDE_OSCURO, lw=1.8, ls="--",
                             label="m(t) demodulada")
        self.leg_mod = ax.legend(loc="upper right", fontsize=8.5, ncol=2)
        ax.set_ylabel("V")
        ax.tick_params(labelbottom=False)

        ax = self.ax_port
        self.tit_port = tema.titulo(ax)
        self.ln_c, = ax.plot(t, t * 0, color=tema.GRIS, lw=1.1)
        ax.set_ylabel("V")
        ax.tick_params(labelbottom=False)

        ax = self.ax_s
        self.tit_s = tema.titulo(ax)
        self.ln_s, = ax.plot(t, t * 0, color=tema.CORAL, lw=1.0, label="s(t)")
        self.ln_env1, = ax.plot(t, t * 0, color=tema.NARANJA, lw=2.2, label="envolvente")
        self.ln_env2, = ax.plot(t, t * 0, color=tema.NARANJA, lw=2.2)
        self.leg_s = ax.legend(loc="upper right", fontsize=8.5, ncol=2)
        ax.set_ylabel("V")
        ax.set_xlabel("Tiempo (s)")

        ax = self.ax_fft
        self.rect_bw = Rectangle((0, 0), 1, 1, transform=ax.get_xaxis_transform(),
                                 color=tema.DURAZNO, alpha=0.9, label="ancho de banda")
        ax.add_patch(self.rect_bw)
        self.ln_fc = ax.axvline(0, color=tema.GRIS, ls=":", lw=1)
        self.ln_S, = ax.plot([0, 1], [0, 0], color=tema.MORADO_OSCURO, lw=1.3)
        self.leg_fft = ax.legend(handles=[self.rect_bw], loc="upper right", fontsize=8.5)
        ax.set_title("ESPECTRO de frecuencias de la señal modulada (FFT)",
                     fontsize=11, weight="bold", loc="left")
        ax.set_xlabel("Frecuencia (Hz)")
        ax.set_ylabel("|S(f)|")

        # --- Navegación (zoom, mover, atrás/adelante) ----------------
        self.nav_t = NavegacionEje(f, [self.ax_mod, self.ax_port, self.ax_s],
                                   lambda: self._rango_t)
        self.nav_t.barra(0.32, 0.888, 0.665)
        self.nav_f = NavegacionEje(f, [self.ax_fft], lambda: self._rango_f)
        f.text(0.985, 0.228, "Rueda: zoom  ·  Arrastrar: mover  ·  Doble clic: vista inicial",
               ha="right", fontsize=8, color=tema.TEXTO_SUAVE, style="italic")

    # ==================================================================
    # Eventos
    # ==================================================================
    def _cambio_tipo(self, tipo):
        self.tipo = tipo
        self.sliders["indice"].label.set_text("Índice μ" if tipo == "AM" else "Índice β")
        self.programar()

    def _cambio_forma(self, forma):
        self.forma = forma
        self.programar()

    def _nuevo_ruido(self, _evento=None):
        self.ruido_base = self.rng.standard_normal(len(self.t))
        self.actualizar()

    def _restablecer(self, _evento=None):
        self._actualizando = True          # evita redibujar 6 veces
        for clave, s in self.sliders.items():
            s.set_val(VALORES_INICIALES[clave])
        self._actualizando = False
        self.nav_t.vista = None
        self.nav_f.vista = None
        self.actualizar()

    def _ver_teoria(self, _evento=None):
        VentanaPaginada("Teoría — Modulación analógica", PAGINAS_ANALOGICA).mostrar()

    # ==================================================================
    # Cálculo y dibujo
    # ==================================================================
    def actualizar(self):
        if self._actualizando:
            return
        v = {k: s.val for k, s in self.sliders.items()}
        Ac, fc, Am, fm, indice, sigma = v["Ac"], v["fc"], v["Am"], v["fm"], v["indice"], v["sigma"]
        tipo, t = self.tipo, self.t
        ver_demod, ver_env = self.check.get_status()

        x = L.forma_normalizada(t, fm, self.forma)
        m = Am * x
        c = L.portadora(t, Ac, fc)
        s_limpia = L.modular(t, x, tipo, Ac, fc, fm, indice)
        s = L.agregar_ruido(s_limpia, sigma, self.ruido_base)
        snr = L.snr_db(s_limpia, s - s_limpia)
        bw = L.ancho_de_banda(tipo, fm, indice)
        k, k_nombre = L.constante_modulador(tipo, Am, fm, indice)
        nombre_indice = "μ" if tipo == "AM" else "β"

        # 1) Moduladora (+ demodulada)
        self.ln_m.set_ydata(m)
        self.ln_d.set_visible(ver_demod)
        if ver_demod:
            self.ln_d.set_ydata(Am * L.demodular(s, t, tipo, Ac, fc, fm, indice))
        self.tit_mod.set_text(f"Señal MODULADORA (información) — {self.forma.lower()},  "
                              f"Am = {Am:.1f} V,  fm = {fm:g} Hz")
        lim = techo(max(Am * 1.6, 0.5))
        self.ax_mod.set_ylim(-lim, lim)

        # 2) Portadora
        self.ln_c.set_ydata(c)
        self.tit_port.set_text(f"Señal PORTADORA — Ac = {Ac:.1f} V,  fc = {fc:g} Hz")
        self.ax_port.set_ylim(-techo(Ac * 1.3), techo(Ac * 1.3))

        # 3) Modulada
        self.ln_s.set_ydata(s)
        self.leg_s.get_texts()[0].set_text("s(t) + ruido" if sigma > 0 else "s(t)")
        env = Ac * (1 + indice * x) if tipo == "AM" else np.full_like(t, Ac)
        for ln, signo in ((self.ln_env1, 1), (self.ln_env2, -1)):
            ln.set_visible(ver_env)
            ln.set_ydata(signo * env)
        self.leg_s.get_texts()[1].set_alpha(1 if ver_env else 0.35)
        self.tit_s.set_text(f"Señal MODULADA en {tipo} — {nombre_indice} = {indice:.2f}")
        tope = techo(np.max(np.abs(s)) * 1.15) if np.any(s) else 1
        self.ax_s.set_ylim(-tope, tope)

        # 4) Espectro
        frec, S = L.espectro(s)
        self.ln_S.set_data(frec, S)
        self.rect_bw.set_x(fc - bw / 2)
        self.rect_bw.set_width(bw)
        self.leg_fft.get_texts()[0].set_text(f"ancho de banda ≈ {bw:.1f} Hz")
        self.ln_fc.set_xdata([fc, fc])
        self.ax_fft.set_ylim(0, techo(max(S.max() * 1.15, 0.05)))

        # Rangos para la navegación (vista inicial y máxima)
        self._rango_t = ((0, min(L.DURACION, 2.0 / fm)), (0, L.DURACION))
        margen = techo(bw / 2 * 1.4 + 4 * fm)
        self._rango_f = ((max(0, fc - margen), fc + margen), (0, L.FS / 2))
        self.nav_t.aplicar()
        self.nav_f.aplicar()

        # Información y avisos
        info = [f"Modulación: {tipo}   ({self.forma})",
                f"Índice {nombre_indice} = {indice:.2f}"]
        if tipo == "AM":
            info.append(f"Potencia: Pt = Pc(1 + μ²/2) = {1 + indice ** 2 / 2:.2f}·Pc")
        else:
            info.append(f"Desviación: Δf = β·fm = {indice * fm:.1f} Hz")
        info.append(f"{k_nombre} = {k:.3f}")
        info.append(("BW = 2·fm = " if tipo == "AM" else "BW Carson = 2(β+1)·fm = ")
                    + f"{bw:.1f} Hz")
        info.append("SNR = sin ruido" if np.isinf(snr) else f"SNR = {snr:.1f} dB")
        self.txt_info.set_text("\n".join(info))

        avisos = []
        if tipo == "AM" and indice > 1:
            avisos.append("⚠ SOBREMODULACIÓN (μ > 1):\n    la envolvente se distorsiona")
        if fc < 5 * fm:
            avisos.append("⚠ fc debería ser mucho mayor que fm")
        if tipo != "AM" and fc - bw / 2 < 0:
            avisos.append("⚠ El ancho de banda pasa de 0 Hz: sube fc")
        if tipo == "PM" and self.forma == "Cuadrada" and 2 * indice > np.pi:
            avisos.append("⚠ Saltos de fase > π: el detector falla")
        if indice == 0:
            avisos.append("Índice 0: no hay modulación")
        self.txt_avisos.set_text("\n".join(avisos))
        self.txt_avisos.set_visible(bool(avisos))

        refrescar(self.fig)

    def artistas_dinamicos(self):
        """Partes que cambian seguido (se pintan con el dibujo rápido)."""
        return [self.ln_m, self.ln_d, self.leg_mod, self.tit_mod,
                self.ln_c, self.tit_port,
                self.ln_s, self.ln_env1, self.ln_env2, self.leg_s, self.tit_s,
                self.rect_bw, self.ln_fc, self.ln_S, self.leg_fft,
                self.txt_info, self.txt_avisos,
                *[s.ax for s in self.sliders.values()]]

    def ejes_vigilados(self):
        """Si cambia la escala de estos ejes hace falta un dibujo completo."""
        return [self.ax_mod, self.ax_port, self.ax_s, self.ax_fft]
