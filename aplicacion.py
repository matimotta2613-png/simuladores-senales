"""
Ventana principal de los simuladores.

Todo vive en UNA sola ventana con varias pantallas:
    menú principal · CRC · modulación analógica · modulación digital

Arriba siempre hay un botón «⌂ Menú principal» para regresar al menú,
y pestañas para brincar directo a otro simulador.
"""

import matplotlib.pyplot as plt

from comun import tema
from comun.ventana import ajustar_a_pantalla
from comun.rapido import DibujoRapido

# Las pantallas se construyen hasta que se abren por primera vez (arranque rápido)
PANTALLAS = {
    "crc": "Control de errores CRC",
    "analogica": "Modulación analógica (AM · FM · PM)",
    "digital": "Modulación digital (ASK · FSK · PSK · QAM)",
}
PESTANAS = [("crc", "CRC"), ("analogica", "Analógica"), ("digital", "Digital")]


def _crear_panel(nombre, fig):
    if nombre == "crc":
        from crc.crc_app import PanelCRC
        return PanelCRC(fig)
    if nombre == "analogica":
        from modulacion.analogica_panel import PanelAnalogico
        return PanelAnalogico(fig)
    if nombre == "digital":
        from modulacion.digital_panel import PanelDigital
        return PanelDigital(fig)
    raise ValueError(nombre)


def _elementos(fig):
    return fig.axes + fig.texts + fig.artists


def construir_y_registrar(fig, constructor):
    """Ejecuta constructor() y regresa (resultado, elementos que agregó a la figura)."""
    antes = set(map(id, _elementos(fig)))
    resultado = constructor()
    nuevos = [e for e in _elementos(fig) if id(e) not in antes]
    return resultado, nuevos


class Aplicacion:
    def __init__(self, inicial="menu"):
        tema.aplicar_estilo()
        self.fig = plt.figure(figsize=(11.8, 7.24))   # tamaño en pulgadas: más chico = letra relativamente más grande
        try:
            self.fig.canvas.manager.set_window_title("Simuladores interactivos de señales")
        except AttributeError:
            pass
        ajustar_a_pantalla(self.fig, fraccion=0.78)
        self.rapido = DibujoRapido(self.fig)
        self.paneles = {}
        self.elementos = {}
        self.actual = None

        self._construir_encabezado()
        _, self.elementos["menu"] = construir_y_registrar(self.fig, self._construir_menu)
        self.ir(inicial)

    # ==================================================================
    # Encabezado (siempre visible)
    # ==================================================================
    def _construir_encabezado(self):
        f = self.fig
        tema.panel(f, (0.008, 0.935, 0.984, 0.058), tema.LAVANDA, radio=0.008)
        self.txt_titulo = f.text(0.02, 0.964, "", fontsize=16, weight="bold", va="center")
        self.btn_menu = tema.boton(f, [0.012, 0.942, 0.12, 0.044], "⌂  Menú principal",
                                   lambda _e: self.ir("menu"), tema.AMARILLO,
                                   tema.AMARILLO_HOVER, tam=11)
        self.pestanas = {}
        x, ancho = 0.697, 0.093
        for nombre, texto in PESTANAS:
            self.pestanas[nombre] = tema.boton(
                f, [x, 0.942, ancho, 0.044], texto, lambda _e, n=nombre: self.ir(n),
                "#F5F1FC", tema.LILA, tam=11)
            x += ancho + 0.004
        self.elementos_navegacion = [self.btn_menu.ax] + [b.ax for b in self.pestanas.values()]

    # ==================================================================
    # Menú principal
    # ==================================================================
    def _construir_menu(self):
        f = self.fig
        f.text(0.5, 0.835, "Simuladores interactivos de señales", ha="center",
               fontsize=26, weight="bold")
        f.text(0.5, 0.785, "Elige un simulador. Desde cualquier pantalla puedes regresar aquí con "
               "el botón «⌂ Menú principal».", ha="center", fontsize=12, color=tema.TEXTO_SUAVE)
        tarjetas = [
            ("crc", "Control de errores CRC",
             "Calcula el CRC de un mensaje,\nmete errores con ruido o con un\n"
             "clic y comprueba si el receptor\nlos detecta.", tema.CELESTE, "#BFDDF5"),
            ("analogica", "Modulación analógica",
             "AM, FM y PM: mueve la portadora,\nla moduladora y el índice y mira\n"
             "la señal, su espectro y la señal\ndemodulada.", tema.ROSA, tema.ROSA_HOVER),
            ("digital", "Modulación digital",
             "ASK, FSK, BPSK, QPSK y 16-QAM\ncon diagrama de constelación,\n"
             "ruido y tasa de error de bit\n(BER).", tema.MENTA, "#B5E8CF"),
        ]
        self.tarjetas = []
        ancho, separacion = 0.27, 0.035
        x0 = (1 - 3 * ancho - 2 * separacion) / 2
        for i, (nombre, titulo, desc, color, hover) in enumerate(tarjetas):
            x = x0 + i * (ancho + separacion)
            b = tema.boton(f, [x, 0.25, ancho, 0.42], "", lambda _e, n=nombre: self.ir(n),
                           color, hover)
            b.ax.text(0.5, 0.78, titulo, ha="center", va="center", fontsize=17, weight="bold",
                      transform=b.ax.transAxes)
            b.ax.text(0.5, 0.45, desc, ha="center", va="center", fontsize=11.5,
                      color=tema.TEXTO_SUAVE, transform=b.ax.transAxes, linespacing=1.45)
            b.ax.text(0.5, 0.12, "Abrir  ▶", ha="center", va="center", fontsize=11.5,
                      weight="bold", color=tema.MORADO_OSCURO, transform=b.ax.transAxes)
            self.tarjetas.append(b)
        f.text(0.5, 0.12, "Cada simulador tiene un botón TEORÍA con la explicación del tema.",
               ha="center", fontsize=10.5, style="italic", color=tema.TEXTO_SUAVE)

    # ==================================================================
    # Cambiar de pantalla
    # ==================================================================
    def ir(self, nombre):
        if nombre == self.actual:
            return
        anterior = self.paneles.get(self.actual)
        if anterior is not None and hasattr(anterior, "al_ocultar"):
            anterior.al_ocultar()

        if nombre != "menu" and nombre not in self.paneles:
            panel, nuevos = construir_y_registrar(self.fig, lambda: _crear_panel(nombre, self.fig))
            self.paneles[nombre] = panel
            self.elementos[nombre] = nuevos
            self.rapido.registrar(nombre, panel.artistas_dinamicos, panel.ejes_vigilados())

        for pantalla, elementos in self.elementos.items():
            for e in elementos:
                e.set_visible(pantalla == nombre)

        es_menu = nombre == "menu"
        for ax in self.elementos_navegacion:
            ax.set_visible(not es_menu)
        self.txt_titulo.set_text("Menú principal" if es_menu else PANTALLAS[nombre])
        self.txt_titulo.set_x(0.02 if es_menu else 0.145)
        for n, b in self.pestanas.items():
            activa = n == nombre
            tema.cambiar_color_boton(b, tema.MORADO if activa else "#F5F1FC",
                                     tema.MORADO if activa else tema.LILA)
            b.label.set_weight("bold" if activa else "normal")

        tema.sincronizar_controles(self.fig)      # apagar controles escondidos
        self.actual = nombre
        self.rapido.activar(nombre)
        panel = self.paneles.get(nombre)
        if panel is not None:
            if hasattr(panel, "al_mostrar"):
                panel.al_mostrar()
            panel.actualizar()

    def ejecutar(self):
        plt.show()
