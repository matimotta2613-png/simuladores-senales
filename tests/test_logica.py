"""
Pruebas automáticas de la lógica de los simuladores.

    python -m unittest discover tests
"""

import unittest

import numpy as np

from crc import crc_logica as C
from modulacion import analogica_logica as M
from modulacion import digital_logica as D


class PruebasCRC(unittest.TestCase):
    def test_ejemplo_clasico(self):
        # Ejemplo del libro de Tanenbaum: M = 1101011011, G = 10011
        crc, trama, _ = C.calcular_crc("1101011011", "10011")
        self.assertEqual(crc, "1110")
        self.assertEqual(trama, "11010110111110")

    def test_trama_correcta_tiene_residuo_cero(self):
        for g in [g for g in C.POLINOMIOS.values() if g]:
            _, trama, _ = C.calcular_crc("1011001110", g)
            residuo, ok = C.verificar_trama(trama, g)
            self.assertTrue(ok, g)

    def test_detecta_error_de_un_bit(self):
        _, trama, _ = C.calcular_crc("1101011011", "10011")
        for i in range(len(trama)):
            danada = trama[:i] + ("0" if trama[i] == "1" else "1") + trama[i + 1:]
            self.assertFalse(C.verificar_trama(danada, "10011")[1])

    def test_texto_a_bits(self):
        self.assertEqual(C.texto_a_bits("A"), "01000001")

    def test_canal_sin_ruido(self):
        _, trama, _ = C.calcular_crc("1100", "1011")
        ruido = np.random.default_rng(0).standard_normal(len(trama) * C.MUESTRAS_POR_BIT)
        _, rx = C.transmitir(trama, 0.0, ruido)
        self.assertEqual(rx, trama)


class PruebasModulacion(unittest.TestCase):
    def setUp(self):
        self.t = M.eje_tiempo()

    def test_bandas_laterales_am(self):
        x = M.forma_normalizada(self.t, 5, "Senoidal")
        f, S = M.espectro(M.modular(self.t, x, "AM", 1, 100, 5, 0.8))
        picos = sorted(f[S > 0.05])
        self.assertEqual(picos, [95, 100, 105])
        self.assertAlmostEqual(S[f == 105][0], 0.4, places=3)   # μ·Ac/2

    def test_demodulacion_recupera_senal(self):
        x = M.forma_normalizada(self.t, 5, "Senoidal")
        for tipo, indice in (("AM", 0.8), ("FM", 3), ("PM", 1.5)):
            s = M.modular(self.t, x, tipo, 1, 100, 5, indice)
            d = M.demodular(s, self.t, tipo, 1, 100, 5, indice)
            error = np.sqrt(np.mean((d[400:-400] - x[400:-400]) ** 2))
            self.assertLess(error, 0.05, tipo)

    def test_carson(self):
        self.assertEqual(M.ancho_de_banda("FM", 5, 3), 40)
        self.assertEqual(M.ancho_de_banda("AM", 5, 0.5), 10)


class PruebasModulacionDigital(unittest.TestCase):
    def test_sin_ruido_recupera_todos_los_bits(self):
        rng = np.random.default_rng(0)
        for tipo in D.TIPOS:
            bits, _ = D.rellenar(D.bits_aleatorios(40, rng), D.BITS_POR_SIMBOLO[tipo])
            simbolos = D.mapear(bits, tipo, 1.0)
            _, s, _ = D.modular(simbolos, tipo, 40, 5, df=5)
            rx = D.decidir(D.demodular(s, tipo, 40, 5, df=5), tipo, 1.0)
            self.assertEqual(rx, bits, tipo)

    def test_ber_cercana_a_la_teorica(self):
        rng = np.random.default_rng(1)
        bits = D.bits_aleatorios(4000, rng)
        simbolos = D.mapear(bits, "BPSK", 1.0)
        _, s, sps = D.modular(simbolos, "BPSK", 40, 5)
        r = s + D.sigma_ruido("BPSK", 1.0, 4, sps) * rng.standard_normal(len(s))
        rx = D.decidir(D.demodular(r, "BPSK", 40, 5), "BPSK", 1.0)
        ber = np.mean([a != b for a, b in zip(bits, rx)])
        self.assertAlmostEqual(ber, D.ber_teorica("BPSK", 4), delta=0.005)

    def test_qpsk_codigo_gray(self):
        puntos = dict(D.constelacion_ideal("QPSK", 1.0))
        self.assertGreater(puntos["00"].real, 0)
        self.assertGreater(puntos["00"].imag, 0)
        self.assertLess(puntos["11"].real, 0)
        self.assertLess(puntos["11"].imag, 0)

    def test_ancho_de_banda(self):
        self.assertEqual(D.ancho_de_banda("BPSK", 10), 20)
        self.assertEqual(D.ancho_de_banda("QPSK", 10), 10)
        self.assertEqual(D.ancho_de_banda("16-QAM", 10), 5)


if __name__ == "__main__":
    unittest.main()
