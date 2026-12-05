"""
Ajusta el tamaño de la ventana a la pantalla de la computadora.

En Windows con escala de pantalla (125 %, 150 %...) una ventana de
matplotlib puede quedar más grande que la pantalla. Esta función calcula
un tamaño que ocupe solo una parte de la pantalla, escala todo por igual
(letras, botones y gráficas, para que nada se encime) y centra la ventana.
La ventana se puede maximizar o cambiar de tamaño después.
"""


def _escala_de_pantalla(ventana):
    """Escala de Windows (1.0 = 100 %, 1.25 = 125 %...) leída de la pantalla real."""
    try:
        return max(ventana.winfo_fpixels("1i") / 96.0, 1.0)
    except Exception:
        return 1.0


def ajustar_a_pantalla(fig, fraccion=0.75):
    """
    fraccion: parte de la pantalla que ocupa la ventana (0.75 = 75 %).
    """
    try:
        ventana = fig.canvas.manager.window
        pantalla_ancho = ventana.winfo_screenwidth()
        pantalla_alto = ventana.winfo_screenheight()
    except Exception:
        return          # sin ventana (por ejemplo en las pruebas automáticas)

    try:
        ancho_in, alto_in = fig.get_size_inches()
        # Puntos por pulgada para que la ventana mida esa fracción de la pantalla.
        # El alto se reduce un poco más por la barra de tareas y el título.
        ppp = min(pantalla_ancho * fraccion / ancho_in,
                  pantalla_alto * (fraccion - 0.08) / alto_in)

        # La escala de Windows se lee directo de la pantalla, porque matplotlib
        # la aplica un instante DESPUÉS de crear la ventana (si no, la ventana
        # termina más grande de lo calculado).
        escala = _escala_de_pantalla(ventana)
        base = min(max(ppp / escala, 45), 100)
        fig._original_dpi = base                         # matplotlib multiplica esto por la escala
        actual = getattr(fig.canvas, "device_pixel_ratio", 1) or 1
        fig.set_dpi(base * actual)

        # Centrar la ventana usando el tamaño final (ya con la escala de Windows)
        ancho_px = int(ancho_in * base * escala)
        alto_px = int(alto_in * base * escala)
        x = max(0, (pantalla_ancho - ancho_px) // 2)
        y = max(0, (pantalla_alto - alto_px) // 2 - 40)
        ventana.geometry(f"+{x}+{y}")
    except Exception:
        pass            # si algo falla, se queda con el tamaño normal
