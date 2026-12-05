# Simuladores interactivos de señales

Simuladores **interactivos y gráficos** hechos en Python, con diseño en **colores pastel**:

1. **Control de errores CRC** (Cyclic Redundancy Check) en señales digitales.
2. **Modulación de señales analógicas**: AM, FM y PM.
3. **Modulación de señales digitales**: ASK, FSK, BPSK, QPSK y 16-QAM.

Todo funciona en **una sola ventana**, que se ajusta sola al tamaño de la pantalla y se puede maximizar. Se empieza en el **menú principal** y, desde cualquier simulador, el botón **«⌂ Menú principal»** regresa al menú. Las pestañas de arriba sirven para pasar directo a otro simulador.

En cada simulador se pueden **ver, modificar e interactuar** con las señales en tiempo real. Cada uno tiene un botón **TEORÍA** que explica el tema con fórmulas y ejemplos.

> Proyecto académico — Ingeniería en Sistemas Computacionales, Tecnológico Nacional de México, Campus Delicias.

![Menú principal](docs/capturas/menu.png)

---

## Cómo abrirlo en Visual Studio Code

Se necesita **Python 3.9 o más reciente** y la extensión **Python** de Microsoft. Al abrir la carpeta, VS Code te la sugiere sola.

1. **Archivo → Abrir carpeta…** y elige la carpeta `simuladores-senales`.
2. Crea el entorno e instala las librerías:
   - Presiona `Ctrl + Shift + P`, escribe **Python: Create Environment** y elige **Venv**.
   - Elige tu versión de Python.
   - Marca **requirements.txt** y dale **OK**.
3. Presiona **F5**. El proyecto ya trae la configuración para ejecutar `main.py`.

### Desde la terminal

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
python main.py
```

Para correr las pruebas automáticas de los cálculos:

```bash
python -m unittest discover tests
```

En VS Code también aparecen en la pestaña **Pruebas** (el ícono del matraz).

---

## Navegar por las gráficas

| Acción | Cómo |
|---|---|
| Acercar / alejar | Botones **+ Acercar** y **− Alejar**, o la **rueda del mouse** sobre la gráfica |
| Mover a los lados | Botones **◀ Mover** y **Mover ▶**, o **arrastrar** la gráfica con el botón izquierdo |
| Regresar a la vista anterior o siguiente | Botones **↶ Atrás** y **Adelante ↷** |
| Volver al principio | Botón **Vista inicial** o **doble clic** (en el CRC solo funciona el botón, porque el clic invierte bits) |

El zoom se conserva aunque cambies los parámetros. Así puedes acercarte a una parte de la señal y mover los sliders para ver qué le pasa.

---

## Simulador 1: Control de errores CRC

![Simulador CRC](docs/capturas/crc_2_error_forzado.png)

| Función | Controles |
|---|---|
| Mensaje en **bits** o **texto**, que se convierte a binario (UTF-8) | Campo de texto + Enter |
| Polinomio generador: **CRC-3, CRC-4, CRC-8, CRC-16-CCITT, CRC-32** o **personalizado** | Botones de opción + campo de texto |
| **División módulo 2 paso a paso** | Botón «Ver división paso a paso» |
| Señal **NRZ polar** transmitida (fondo celeste para el mensaje y durazno para el CRC) | Gráfica superior |
| Canal con **ruido gaussiano** | Slider «Ruido σ» y botón «Nuevo ruido» |
| **Errores forzados** | Clic sobre un bit de la señal recibida |
| Veredicto: **correcta / error detectado / error no detectado** | Letrero de color |

---

## Simulador 2: Modulación analógica (AM, FM, PM)

![Modulación analógica](docs/capturas/mod_2_am_sobremodulada.png)

- Tipo de modulación (**AM, FM, PM**) y forma de la moduladora (**senoidal, cuadrada, triangular**).
- Sliders para:
  - la portadora: **Ac** y **fc**;
  - la moduladora: **Am** y **fm**;
  - el **índice μ/β**;
  - el **ruido σ**.
- Gráficas:
  - la moduladora y la señal **demodulada**;
  - la portadora;
  - la señal modulada con su **envolvente**;
  - el **espectro FFT** con el ancho de banda marcado.
- Cálculos:
  - el índice y la potencia AM;
  - la desviación Δf y la constante del modulador;
  - el ancho de banda (2·fm o regla de Carson);
  - la SNR.
- Avisos de **sobremodulación** y de parámetros poco realistas.

## Simulador 2: Modulación digital (ASK, FSK, BPSK, QPSK, 16-QAM)

![Modulación digital](docs/capturas/dig_3_16qam.png)

- Secuencia de bits **escrita por el usuario** o **aleatoria** (hasta 48 bits).
- Sliders para:
  - la tasa de bits **Rb**;
  - la portadora **fc**;
  - la amplitud **A**;
  - la separación **Δf** de FSK;
  - el ruido **Eb/N0**.
- Gráficas:
  - los bits transmitidos y recibidos;
  - la señal modulada;
  - el espectro FFT;
  - el **diagrama de constelación interactivo**: con un clic en un punto se resalta ese símbolo en las demás gráficas.
- Cálculos:
  - **BER medida** y **BER teórica**;
  - bits por símbolo y baudios;
  - ancho de banda y eficiencia espectral.

---

## Estructura del proyecto

```
simuladores-senales/
├── main.py                     # Punto de entrada: abre la ventana con el menú
├── aplicacion.py               # Ventana única: menú principal y cambio de pantallas
├── requirements.txt            # Dependencias (numpy, matplotlib)
├── .vscode/                    # Configuración para ejecutar con F5 en VS Code
├── comun/
│   ├── tema.py                 # Paleta pastel, botones, sliders y paneles redondeados
│   ├── rapido.py               # Dibujo rápido: solo se repinta lo que cambia
│   ├── navegacion.py           # Zoom, mover, atrás/adelante en las gráficas
│   ├── ventana.py              # Ajusta el tamaño de la ventana a la pantalla
│   └── ventana_paginas.py      # Ventana con páginas para la Teoría
├── crc/
│   ├── crc_logica.py           # CRC, división módulo 2, señal NRZ, canal
│   ├── crc_teoria.py
│   └── crc_app.py              # Pantalla del CRC
├── modulacion/
│   ├── analogica_logica.py     # AM / FM / PM, FFT, ruido, demodulación
│   ├── analogica_teoria.py
│   ├── analogica_panel.py      # Pantalla de modulación analógica
│   ├── digital_logica.py       # ASK / FSK / PSK / QAM, constelación, BER
│   ├── digital_teoria.py
│   └── digital_panel.py        # Pantalla de modulación digital
├── tests/
│   └── test_logica.py          # Pruebas automáticas
└── docs/capturas/              # Imágenes de este README
```

La **lógica** (los cálculos) está separada de la **interfaz** (ventanas, botones y gráficas), así se puede probar y reutilizar por separado.

## ¿Por qué es fluido?

Redibujar toda la ventana en cada cambio es lento. Por eso el programa usa tres técnicas:

- **Dibujo rápido (blitting).** Lo que no cambia (botones, paneles, ejes y cuadrículas) se guarda como una imagen de fondo. En cada cambio solo se repintan las líneas, los puntos y los textos que cambiaron. Ver `comun/rapido.py`.
- **Agrupar eventos.** Al arrastrar un slider rápido, los movimientos se juntan en una sola actualización.
- **Escalas redondeadas.** Los ejes usan valores "bonitos", para que no cambien con cada movimiento y se pueda usar el dibujo rápido.

## Paleta de colores

| Uso | Colores |
|---|---|
| Fondo | crema `#FFF8F0`, blanco hueso `#FFFDF9` |
| Paneles | lavanda `#E6E0F8`, menta `#D8F3E6`, durazno `#FFE5D4`, celeste `#DCEEFB` |
| Botones | rosa `#F8D7E3`, amarillo `#FFF1B8`, lila `#E3D5F5` (más intensos al pasar el mouse) |
| Señales | azul `#7FB3E0`, coral `#F4978E`, verde `#8FD3A8`, morado `#B79CED`, naranja `#F7B267` |
| Texto | azul marino `#3A3A55` |

## Tecnologías

- **Python 3**
- **NumPy:** generación de señales, FFT, transformada de Hilbert y correladores.
- **Matplotlib:**
  - gráficas;
  - controles interactivos (`Slider`, `RadioButtons`, `CheckButtons`, `TextBox` y `Button`);
  - dibujo rápido con *blitting*.
