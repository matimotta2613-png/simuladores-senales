"""
Navegación propia para las gráficas: zoom, desplazamiento y vistas
anteriores / siguientes.

Se usa en lugar de la barra de herramientas de matplotlib porque los
simuladores redibujan las gráficas cada vez que cambia un parámetro,
y la barra estándar pierde el zoom en cada cambio.

Controles:
  • Rueda del mouse sobre la gráfica  -> acercar / alejar donde está el cursor
  • Arrastrar con el botón izquierdo  -> mover la gráfica a los lados
  • Doble clic                        -> regresar a la vista inicial
  • Botones: Atrás, Adelante, Acercar, Alejar, Mover y Vista inicial
"""

from comun import tema
from comun.rapido import refrescar


class NavegacionEje:
    def __init__(self, fig, ejes, rangos, al_clic=None):
        """
        fig: figura.
        ejes: lista de ejes que comparten el mismo eje X.
        rangos: función que regresa ((x0, x1) por defecto, (x0, x1) máximo).
        al_clic: función opcional que se llama con un clic sin arrastre.
        """
        self.fig = fig
        self.ejes = list(ejes)
        self.rangos = rangos
        self.al_clic = al_clic
        self.vista = None            # None = vista inicial (sigue a los parámetros)
        self.pila_atras = []
        self.pila_adelante = []
        self._arrastre = None
        self.botones = []
        # Junta varios movimientos seguidos (rueda, arrastre) en un solo dibujo
        self._refrescar = tema.Programador(fig, lambda: refrescar(self.fig), intervalo_ms=15)

        c = fig.canvas
        c.mpl_connect("scroll_event", self._rueda)
        c.mpl_connect("button_press_event", self._presionar)
        c.mpl_connect("motion_notify_event", self._mover_mouse)
        c.mpl_connect("button_release_event", self._soltar)

    # ------------------------------------------------------------------
    # Límites
    # ------------------------------------------------------------------
    def limites(self):
        (d0, d1), (m0, m1) = self.rangos()
        if self.vista is None:
            return d0, d1
        a, b = self.vista
        ancho = min(b - a, m1 - m0)
        a = min(max(a, m0), m1 - ancho)
        return a, a + ancho

    def aplicar(self):
        x0, x1 = self.limites()
        for ax in self.ejes:
            ax.set_xlim(x0, x1)

    def _fijar(self, vista, guardar=True):
        if guardar:
            self.pila_atras.append(self.vista)
            self.pila_adelante.clear()
        self.vista = vista
        self.aplicar()
        self._refrescar()

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def zoom(self, factor, centro=None):
        x0, x1 = self.limites()
        _, (m0, m1) = self.rangos()
        if centro is None:
            centro = (x0 + x1) / 2
        ancho = (x1 - x0) * factor
        ancho = min(max(ancho, (m1 - m0) * 1e-3), m1 - m0)
        rel = (centro - x0) / (x1 - x0) if x1 > x0 else 0.5
        inicio = centro - rel * ancho
        self._fijar((inicio, inicio + ancho))

    def acercar(self, _evento=None):
        self.zoom(0.5)

    def alejar(self, _evento=None):
        self.zoom(2.0)

    def desplazar(self, fraccion):
        x0, x1 = self.limites()
        d = (x1 - x0) * fraccion
        self._fijar((x0 + d, x1 + d))

    def restablecer(self, _evento=None):
        self._fijar(None)

    def atras(self, _evento=None):
        if self.pila_atras:
            self.pila_adelante.append(self.vista)
            self.vista = self.pila_atras.pop()
            self.aplicar()
            self._refrescar()

    def adelante(self, _evento=None):
        if self.pila_adelante:
            self.pila_atras.append(self.vista)
            self.vista = self.pila_adelante.pop()
            self.aplicar()
            self._refrescar()

    # ------------------------------------------------------------------
    # Mouse
    # ------------------------------------------------------------------
    def _es_mio(self, evento):
        ax = evento.inaxes
        return ax is not None and ax in self.ejes and ax.get_visible()

    def _rueda(self, evento):
        if not self._es_mio(evento) or evento.xdata is None:
            return
        self.zoom(0.8 if evento.button == "up" else 1.25, evento.xdata)

    def _presionar(self, evento):
        if not self._es_mio(evento) or evento.button != 1:
            return
        if evento.dblclick and self.al_clic is None:
            self._arrastre = None
            self.restablecer()
            return
        self._arrastre = {"x": evento.x, "lim": self.limites(), "ax": evento.inaxes,
                          "movido": False, "evento": evento}

    def _mover_mouse(self, evento):
        a = self._arrastre
        if a is None or evento.x is None:
            return
        if not a["movido"]:
            if abs(evento.x - a["x"]) < 5:
                return
            a["movido"] = True
            self.pila_atras.append(self.vista)
            self.pila_adelante.clear()
        x0, x1 = a["lim"]
        dx = (evento.x - a["x"]) / a["ax"].bbox.width * (x1 - x0)
        self.vista = (x0 - dx, x1 - dx)
        self.aplicar()
        self._refrescar()

    def _soltar(self, _evento):
        a, self._arrastre = self._arrastre, None
        if a is not None and not a["movido"] and self.al_clic is not None:
            self.al_clic(a["evento"])

    # ------------------------------------------------------------------
    # Barra de botones
    # ------------------------------------------------------------------
    def barra(self, x, y, ancho, alto=0.034):
        """Crea una fila de botones de navegación en la figura."""
        acciones = [
            ("↶ Atrás", self.atras),
            ("Adelante ↷", self.adelante),
            ("+ Acercar", self.acercar),
            ("− Alejar", self.alejar),
            ("◀ Mover", lambda _e: self.desplazar(-0.25)),
            ("Mover ▶", lambda _e: self.desplazar(0.25)),
            ("Vista inicial", self.restablecer),
        ]
        separacion = 0.004
        w = (ancho - separacion * (len(acciones) - 1)) / len(acciones)
        for i, (texto, accion) in enumerate(acciones):
            b = tema.boton(self.fig, [x + i * (w + separacion), y, w, alto], texto, accion,
                           "#F1ECFA", tema.LILA_HOVER, tam=9)
            self.botones.append(b)
        return self.botones
