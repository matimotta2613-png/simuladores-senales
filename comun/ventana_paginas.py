"""
Ventana con páginas (Anterior / Siguiente) para mostrar la TEORÍA
o procedimientos paso a paso (división del CRC).

Formato de cada línea:
    "# Texto"   -> subtítulo en negritas
    "`Texto"    -> línea en fuente monoespaciada (para divisiones, tablas)
    "= $...$"   -> fórmula destacada (más grande)
    "! Texto"   -> nota resaltada (fondo amarillo pastel)
    ""          -> espacio en blanco
    cualquier otra cosa -> texto normal (acepta fórmulas $...$ de matplotlib)
"""

import matplotlib.pyplot as plt

from comun import tema
from comun.ventana import ajustar_a_pantalla

# Guardamos referencias a las ventanas abiertas para que Python
# no las elimine (si se pierden, los botones dejan de funcionar).
_ventanas_abiertas = []


class VentanaPaginada:
    def __init__(self, titulo, paginas, tam_fuente=12.5, interlineado=0.056,
                 color_cabecera=tema.LAVANDA, fraccion=0.7):
        """
        titulo: título de la ventana.
        paginas: lista de tuplas (subtitulo, [lineas]).
        """
        tema.aplicar_estilo()
        self.paginas = paginas
        self.indice = 0
        self.tam_fuente = tam_fuente
        self.interlineado = interlineado

        self.fig = plt.figure(figsize=(9.2, 6.4))
        try:
            self.fig.canvas.manager.set_window_title(titulo)
        except AttributeError:
            pass
        ajustar_a_pantalla(self.fig, fraccion=fraccion)

        tema.panel(self.fig, (0.02, 0.885, 0.96, 0.10), color_cabecera, radio=0.012)
        tema.panel(self.fig, (0.02, 0.10, 0.96, 0.77), "#FFFFFF", radio=0.012)
        self.ax = self.fig.add_axes([0.02, 0.10, 0.96, 0.885])
        self.ax.set_facecolor("none")

        self.btn_ant = tema.boton(self.fig, [0.22, 0.02, 0.17, 0.06], "◀  Anterior",
                                  lambda _e: self.cambiar_pagina(-1), tema.LILA, tema.LILA_HOVER)
        self.btn_sig = tema.boton(self.fig, [0.61, 0.02, 0.17, 0.06], "Siguiente  ▶",
                                  lambda _e: self.cambiar_pagina(+1), tema.LILA, tema.LILA_HOVER)
        self.lbl_pagina = self.fig.text(0.5, 0.05, "", ha="center", va="center", fontsize=11,
                                        color=tema.TEXTO_SUAVE)

        # También se puede navegar con las flechas del teclado
        self.fig.canvas.mpl_connect("key_press_event", self._tecla)
        self.fig.canvas.mpl_connect("close_event", self._al_cerrar)

        _ventanas_abiertas.append(self)
        self.dibujar()

    # ------------------------------------------------------------------
    def _tecla(self, evento):
        if evento.key in ("right", "pagedown"):
            self.cambiar_pagina(+1)
        elif evento.key in ("left", "pageup"):
            self.cambiar_pagina(-1)

    def _al_cerrar(self, _evento):
        if self in _ventanas_abiertas:
            _ventanas_abiertas.remove(self)

    def cambiar_pagina(self, delta):
        nuevo = self.indice + delta
        if 0 <= nuevo < len(self.paginas):
            self.indice = nuevo
            self.dibujar()

    # ------------------------------------------------------------------
    def dibujar(self):
        ax = self.ax
        ax.clear()
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        subtitulo, lineas = self.paginas[self.indice]
        ax.text(0.025, 0.945, subtitulo, fontsize=18, weight="bold", color=tema.TEXTO, va="center")

        y = 0.86
        for linea in lineas:
            if linea == "":
                y -= self.interlineado * 0.5
                continue
            if linea.startswith("# "):
                ax.text(0.025, y, linea[2:], fontsize=self.tam_fuente + 1.5,
                        weight="bold", color=tema.MORADO_OSCURO, va="top")
            elif linea.startswith("= "):
                y -= self.interlineado * 0.2
                ax.text(0.07, y, linea[2:], fontsize=self.tam_fuente + 4, va="top",
                        color=tema.TEXTO)
                y -= self.interlineado * 0.5
            elif linea.startswith("! "):
                ax.text(0.035, y, linea[2:], fontsize=self.tam_fuente, va="top",
                        color=tema.TEXTO,
                        bbox=dict(boxstyle="round,pad=0.35", fc=tema.AVISO, ec="none"))
            elif linea.startswith("`"):
                ax.text(0.05, y, linea[1:], fontsize=self.tam_fuente - 1,
                        family="monospace", va="top", color=tema.TEXTO)
            else:
                ax.text(0.035, y, linea, fontsize=self.tam_fuente, va="top", color=tema.TEXTO)
            y -= self.interlineado

        self.lbl_pagina.set_text(f"Página {self.indice + 1} de {len(self.paginas)}")
        self.btn_ant.ax.set_visible(self.indice > 0)
        self.btn_sig.ax.set_visible(self.indice < len(self.paginas) - 1)
        tema.sincronizar_controles(self.fig)
        self.fig.canvas.draw_idle()

    def mostrar(self):
        try:
            self.fig.show()
        except Exception:
            pass
