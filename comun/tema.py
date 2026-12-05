"""
Tema visual en colores pastel, compartido por todos los simuladores.

Aquí están la paleta de colores y unas funciones de ayuda para crear
botones y paneles con esquinas redondeadas.
"""

import matplotlib as mpl
from matplotlib.backend_bases import TimerBase
from matplotlib.patches import FancyBboxPatch
from matplotlib.widgets import Button, CheckButtons, RadioButtons, Slider, TextBox

# ----------------------------------------------------------------------
# Paleta
# ----------------------------------------------------------------------
FONDO = "#FFF8F0"          # crema
FONDO_GRAFICA = "#FFFDF9"  # blanco hueso
TEXTO = "#3A3A55"          # azul marino grisáceo (nunca negro puro)
TEXTO_SUAVE = "#6B6B85"
BORDE = "#CFC6E6"

LAVANDA = "#E6E0F8"
MENTA = "#D8F3E6"
DURAZNO = "#FFE5D4"
CELESTE = "#DCEEFB"

ROSA = "#F8D7E3"
ROSA_HOVER = "#F2B5CB"
AMARILLO = "#FFF1B8"
AMARILLO_HOVER = "#FFE27A"
LILA = "#E3D5F5"
LILA_HOVER = "#CDB6EE"

# Colores de señales (pastel, un poco más saturados para que se distingan)
AZUL = "#7FB3E0"
CORAL = "#F4978E"
VERDE = "#8FD3A8"
MORADO = "#B79CED"
NARANJA = "#F7B267"
GRIS = "#A9A6BF"

# Versiones más oscuras para texto sobre fondos claros
AZUL_OSCURO = "#3F78AE"
CORAL_OSCURO = "#C9544A"
VERDE_OSCURO = "#3E8E5E"
MORADO_OSCURO = "#7457C2"
NARANJA_OSCURO = "#C77A1F"

# Estados
OK = "#BFEBD3"        # verde menta  -> correcto
ERROR = "#F9C3BE"     # rosa coral   -> error
AVISO = "#FFEFA8"     # amarillo     -> advertencia


def aplicar_estilo():
    """Ajusta los valores por defecto de matplotlib a la paleta pastel."""
    mpl.rcParams.update({
        "figure.facecolor": FONDO,
        "axes.facecolor": FONDO_GRAFICA,
        "axes.edgecolor": BORDE,
        "axes.labelcolor": TEXTO,
        "axes.titlecolor": TEXTO,
        "axes.grid": True,
        "grid.color": "#EDE8F5",
        "grid.linewidth": 0.8,
        "text.color": TEXTO,
        "xtick.color": TEXTO_SUAVE,
        "ytick.color": TEXTO_SUAVE,
        "legend.facecolor": "#FFFFFF",
        "legend.edgecolor": BORDE,
        "legend.labelcolor": TEXTO,
        "font.size": 10,
        "mathtext.fontset": "dejavusans",
        # La barra estándar de matplotlib no sirve con gráficas que se
        # redibujan; cada simulador trae su propia barra de navegación.
        "toolbar": "None",
        "path.simplify": True,
        "path.simplify_threshold": 0.5,
        "agg.path.chunksize": 10000,
    })


class Programador:
    """
    Junta muchas peticiones seguidas de actualizar (por ejemplo al arrastrar
    un slider) en una sola, para que la interfaz se sienta fluida.
    """

    def __init__(self, fig, funcion, intervalo_ms=25):
        self.funcion = funcion
        self.pendiente = False
        self.timer = fig.canvas.new_timer(interval=intervalo_ms)
        # Sin ventana (por ejemplo en las pruebas) no hay temporizador real
        self.inmediato = type(self.timer) is TimerBase
        try:
            self.timer.single_shot = True
        except AttributeError:
            pass
        self.timer.add_callback(self._ejecutar)

    def __call__(self, *_args):
        if self.inmediato:
            self.funcion()
        elif not self.pendiente:
            self.pendiente = True
            self.timer.start()

    def _ejecutar(self):
        self.pendiente = False
        self.funcion()


# ----------------------------------------------------------------------
# Registro de controles
# ----------------------------------------------------------------------
# En matplotlib 3.11 un botón o slider ESCONDIDO sigue respondiendo al mouse.
# Como cada pantalla tiene controles en lugares parecidos, un clic podía
# activar también el control escondido de otra pantalla (y fallar con
# "Another Axes already grabs mouse input"). Por eso se guardan todos los
# controles y se apagan los que no se ven.
_CONTROLES = []


def _registrar(control):
    _CONTROLES.append(control)
    return control


def sincronizar_controles(fig):
    """Activa los controles visibles de la figura y apaga los escondidos."""
    for control in _CONTROLES:
        ax = control.ax
        if ax.get_figure(root=True) is fig:
            # Se cambia _active directamente porque en RadioButtons y CheckButtons
            # set_active() sirve para otra cosa (elegir una opción).
            control._active = bool(ax.get_visible())


# ----------------------------------------------------------------------
# Elementos con esquinas redondeadas
# ----------------------------------------------------------------------
def _relacion_aspecto(fig):
    ancho, alto = fig.get_size_inches()
    return ancho / alto


def panel(fig, rect, color, radio=0.010, borde=BORDE, zorder=-5):
    """
    Dibuja un rectángulo redondeado en coordenadas de la figura
    (x, y, ancho, alto, en fracciones de 0 a 1). Regresa el parche.
    """
    x, y, w, h = rect
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radio}",
                       transform=fig.transFigure, facecolor=color, edgecolor=borde,
                       linewidth=1.0, zorder=zorder, mutation_aspect=_relacion_aspecto(fig))
    fig.add_artist(p)
    return p


def _ejes_transparentes(ax):
    ax.set_facecolor("none")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)


def boton(fig, rect, texto, accion, color=ROSA, hover=ROSA_HOVER, tam=10):
    """
    Botón con esquinas redondeadas que cambia de tono al pasar el mouse.
    Regresa el objeto Button (guardar la referencia para que siga funcionando).
    """
    ax = fig.add_axes(rect)
    _ejes_transparentes(ax)
    ancho_in = rect[2] * fig.get_size_inches()[0]
    alto_in = rect[3] * fig.get_size_inches()[1]
    fondo = FancyBboxPatch((0.01, 0.06), 0.98, 0.88,
                           boxstyle=f"round,pad=0,rounding_size={0.09 / ancho_in}",
                           transform=ax.transAxes, facecolor=color, edgecolor=BORDE,
                           linewidth=1, mutation_aspect=ancho_in / alto_in)
    ax.add_patch(fondo)
    b = Button(ax, texto, color="none", hovercolor="none")
    b.label.set_fontsize(tam)
    b.label.set_color(TEXTO)
    b.fondo = fondo
    b.color_normal, b.color_hover = color, hover

    def al_mover(evento):
        encima = evento.inaxes is ax and b.get_active()
        nuevo = b.color_hover if encima else b.color_normal
        if fondo.get_facecolor() != mpl.colors.to_rgba(nuevo):
            fondo.set_facecolor(nuevo)
            fig.canvas.draw_idle()

    fig.canvas.mpl_connect("motion_notify_event", al_mover)
    b.on_clicked(accion)
    return _registrar(b)


def cambiar_color_boton(b, color, hover):
    b.color_normal, b.color_hover = color, hover
    b.fondo.set_facecolor(color)


def deslizador(fig, rect, etiqueta, vmin, vmax, valor, paso, color, accion):
    """Slider con colores pastel."""
    ax = fig.add_axes(rect)
    ax.set_facecolor("none")
    s = Slider(ax, etiqueta, vmin, vmax, valinit=valor, valstep=paso, color=color,
               track_color="#EEEAF6", initcolor="none",
               handle_style={"facecolor": "white", "edgecolor": color, "size": 12})
    s.label.set_fontsize(9.5)
    s.label.set_color(TEXTO)
    s.label.set_x(-0.08)          # separa el nombre de la bolita del slider
    s.valtext.set_color(TEXTO)
    s.drawon = False      # lo redibuja el dibujo rápido (comun/rapido.py)
    s.on_changed(accion)
    return _registrar(s)


def opciones(fig, rect, etiquetas, activo, accion, color_fondo=LAVANDA, color_activo=MORADO_OSCURO,
             tam=10):
    """Grupo de botones de opción (radio) sobre un panel redondeado."""
    panel(fig, rect, color_fondo)
    ax = fig.add_axes(rect)
    _ejes_transparentes(ax)
    r = RadioButtons(ax, etiquetas, active=activo, useblit=False,
                     label_props={"fontsize": [tam] * len(etiquetas), "color": [TEXTO] * len(etiquetas)},
                     radio_props={"facecolor": color_activo, "edgecolor": TEXTO_SUAVE})
    r.on_clicked(accion)
    return _registrar(r)


def casillas(fig, rect, etiquetas, estados, accion, color_fondo=MENTA, tam=10):
    """Casillas de verificación sobre un panel redondeado."""
    panel(fig, rect, color_fondo)
    ax = fig.add_axes(rect)
    _ejes_transparentes(ax)
    c = CheckButtons(ax, etiquetas, estados, useblit=False,
                     label_props={"fontsize": [tam] * len(etiquetas), "color": [TEXTO] * len(etiquetas)},
                     frame_props={"edgecolor": TEXTO_SUAVE, "facecolor": "white"},
                     check_props={"facecolor": VERDE_OSCURO})
    c.on_clicked(accion)
    return _registrar(c)


def caja_texto(fig, rect, inicial, accion):
    """Campo de texto con fondo blanco y borde lavanda."""
    ax = fig.add_axes(rect)
    for spine in ax.spines.values():
        spine.set_edgecolor(MORADO)
        spine.set_linewidth(1.2)
    t = TextBox(ax, "", initial=inicial, color="white", hovercolor="#FBF8FF")
    t.text_disp.set_color(TEXTO)
    t.on_submit(accion)
    return _registrar(t)


def caja_info(fig, rect, color=CELESTE):
    """Panel redondeado + ejes invisibles para escribir resultados."""
    panel(fig, rect, color)
    ax = fig.add_axes(rect)
    _ejes_transparentes(ax)
    return ax


def titulo(ax, tam=11):
    """Texto de título que puede cambiar seguido (se dibuja con el dibujo rápido)."""
    return ax.text(0, 1.025, "", transform=ax.transAxes, fontsize=tam, weight="bold",
                   va="bottom", ha="left", color=TEXTO, clip_on=False)


def limpiar_info(ax):
    ax.clear()
    _ejes_transparentes(ax)
