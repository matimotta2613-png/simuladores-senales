"""
Dibujo rápido (técnica de "blitting").

Redibujar una ventana completa de matplotlib es lento: cada vez se vuelven
a pintar todos los botones, textos, ejes, números y cuadrículas, aunque no
hayan cambiado.

La idea de este módulo:
  1. Lo que cambia seguido (líneas de las señales, puntos, textos de
     resultados, sliders) se marca como "animado". Matplotlib no lo pinta
     en el dibujo normal.
  2. Después de cada dibujo normal se guarda una "foto" del fondo: botones,
     paneles, ejes con sus números y cuadrícula.
  3. Cuando cambia un parámetro se pega la foto y encima se pintan SOLO las
     partes animadas. Es mucho más rápido.
  4. Si cambió la escala de algún eje (los números del eje ya no sirven),
     se hace un dibujo completo para tomar una foto nueva.
"""


class DibujoRapido:
    def __init__(self, fig):
        self.fig = fig
        self.canvas = fig.canvas
        self.fondo = None
        self.firma = None
        self.pantallas = {}       # nombre -> (función que da los animados, ejes vigilados)
        self.activo = None
        self.disponible = bool(getattr(self.canvas, "supports_blit", False))
        self.canvas.mpl_connect("draw_event", self._al_dibujar)
        fig._dibujo_rapido = self

    def registrar(self, nombre, animados, ejes_vigilados=()):
        """
        animados: función que regresa la lista de artistas que cambian seguido.
        ejes_vigilados: ejes cuya escala, si cambia, obliga a un dibujo completo.
        """
        self.pantallas[nombre] = (animados, list(ejes_vigilados))
        self._animados()

    def activar(self, nombre):
        """Cambia de pantalla: hace falta un dibujo completo para tomar el fondo."""
        self.activo = nombre
        self.fondo = None
        self._animados()
        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    def _animados(self):
        if self.activo not in self.pantallas:
            return []
        lista = list(self.pantallas[self.activo][0]())
        for a in lista:
            if a.get_animated() != self.disponible:
                a.set_animated(self.disponible)
        return sorted(lista, key=lambda a: a.get_zorder())

    def _firma(self):
        if self.activo not in self.pantallas:
            return None
        firma = []
        for ax in self.pantallas[self.activo][1]:
            firma.append((ax.get_visible(), tuple(ax.get_xlim()), tuple(ax.get_ylim()),
                          ax.get_xlabel(), ax.get_ylabel(), ax.get_title(loc="left")))
        return tuple(firma)

    def _pintar(self, lista):
        for a in lista:
            if not a.get_visible():
                continue
            ax = getattr(a, "axes", None)
            if ax is not None and ax is not a and not ax.get_visible():
                continue
            self.fig.draw_artist(a)

    def _al_dibujar(self, _evento):
        # Se llama al terminar cada dibujo completo: guardar el fondo y pintar lo animado
        if not self.disponible:
            return
        self.fondo = self.canvas.copy_from_bbox(self.fig.bbox)
        self.firma = self._firma()
        self._pintar(self._animados())

    def refrescar(self):
        """Actualiza la pantalla lo más rápido posible."""
        lista = self._animados()          # siempre antes de cualquier dibujo
        if not self.disponible or self.fondo is None or self._firma() != self.firma:
            self.canvas.draw_idle()
            return
        self.canvas.restore_region(self.fondo)
        self._pintar(lista)
        self.canvas.blit(self.fig.bbox)


def refrescar(fig):
    """Refresca la figura con el dibujo rápido si existe; si no, con draw_idle."""
    rapido = getattr(fig, "_dibujo_rapido", None)
    if rapido is None:
        fig.canvas.draw_idle()
    else:
        rapido.refrescar()


def techo(valor):
    """
    Redondea hacia arriba a un número "bonito" (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8 × 10^n).
    Así la escala de un eje no cambia con cada movimiento del slider y se puede
    usar el dibujo rápido.
    """
    import math
    if valor <= 0:
        return 1.0
    exp = math.floor(math.log10(valor))
    base = valor / 10 ** exp
    for paso in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if base <= paso + 1e-9:
            return paso * 10 ** exp
    return 10 ** (exp + 1)
