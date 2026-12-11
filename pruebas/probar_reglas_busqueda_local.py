#!/usr/bin/env python3
"""Comprueba las reglas individuales con un oráculo controlado y sin GPU."""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch


RANURAS = ("rol", "estrategia", "formato", "estilo", "cierre")
INSTANCIAS = [{"id": i} for i in range(8)]
FUENTE = Path(__file__).resolve().parents[1] / "src" / "heuristicas_oraculo.py"


def indices(config):
    return tuple(config[ranura] for ranura in RANURAS)


class OraculoControlado:
    def __init__(self, aciertos):
        self.aciertos = aciertos
        self.evaluadas = []

    def evaluar(self, config, instancias, semilla):
        if instancias != INSTANCIAS or semilla != 1 or config["temperatura"] != 0.0:
            raise AssertionError("La evaluación debe conservar la muestra, semilla y temperatura.")
        clave = indices(config)
        self.evaluadas.append(clave)
        return SimpleNamespace(precision=self.aciertos.get(clave, 0) / len(instancias))


class PruebasReglas(unittest.TestCase):
    def preparar(self, aciertos, opciones_rol=2, presupuesto=1_000):
        modulo = ModuleType("oraculo")
        modulo.RANURAS = RANURAS
        modulo.CATALOGO = {ranura: range(2) for ranura in RANURAS}
        modulo.CATALOGO["rol"] = range(opciones_rol)
        entorno = {"oraculo": OraculoControlado({}), "busqueda": INSTANCIAS}
        with patch.dict(sys.modules, {"oraculo": modulo, "ayudas": None}):
            with redirect_stdout(io.StringIO()):
                exec(compile(FUENTE.read_text(encoding="utf-8"), str(FUENTE), "exec"), entorno)
        oraculo = OraculoControlado(aciertos)
        return entorno["busqueda_local"], entorno["Contador"](oraculo, presupuesto), oraculo

    def verificar_presupuesto(self, contador, oraculo):
        self.assertEqual(contador.usadas, len(set(oraculo.evaluadas)) * len(INSTANCIAS))
        self.assertLessEqual(contador.usadas, contador.B)

    def test_regla_1_revisa_las_cinco_ranuras_desde_el_fin_de_la_pasada(self):
        reglas, contador, oraculo = self.preparar({
            (0, 0, 0, 0, 0): 2,
            (0, 0, 0, 0, 1): 4,
            (1, 0, 0, 0, 1): 6,
            (1, 1, 0, 0, 1): 8,
        })

        ganador, estado = reglas(contador, INSTANCIAS, regla=1)

        self.assertEqual((ganador[0], indices(ganador[1]), estado), (0.75, (1, 0, 0, 0, 1), "completo"))
        for vecino in ((1, 0, 0, 0, 1), (0, 1, 0, 0, 1), (0, 0, 1, 0, 1), (0, 0, 0, 1, 1)):
            self.assertIn(vecino, oraculo.evaluadas)
        self.assertNotIn((1, 1, 0, 0, 1), oraculo.evaluadas)
        self.verificar_presupuesto(contador, oraculo)

    def test_regla_1_conserva_el_indice_ante_empate(self):
        reglas, contador, oraculo = self.preparar({})
        inicial = dict.fromkeys(RANURAS, 1)
        inicial["temperatura"] = 0.0

        ganador, estado = reglas(contador, INSTANCIAS, inicial=inicial, regla=1)

        self.assertEqual((ganador, estado), ((0.0, inicial), "completo"))
        self.verificar_presupuesto(contador, oraculo)

    def test_regla_1_conserva_la_mejora_si_se_agota_en_la_vecindad(self):
        reglas, contador, oraculo = self.preparar({
            (0, 0, 0, 0, 0): 2,
            (0, 0, 0, 0, 1): 4,
            (1, 0, 0, 0, 1): 6,
        }, presupuesto=7 * len(INSTANCIAS))

        ganador, estado = reglas(contador, INSTANCIAS, regla=1)

        self.assertEqual((ganador[0], indices(ganador[1])), (0.75, (1, 0, 0, 0, 1)))
        self.assertEqual(estado, "presupuesto_agotado")
        self.assertIn("Vecindad final", contador.detalle_terminacion)
        self.assertIn("estrategia", contador.detalle_terminacion)
        self.verificar_presupuesto(contador, oraculo)

    def test_regla_2_puede_ganar_por_el_segundo_camino(self):
        reglas, contador, oraculo = self.preparar({
            (0, 0, 0, 0, 0): 2,
            (1, 0, 0, 0, 0): 6,
            (2, 0, 0, 0, 0): 4,
            (1, 1, 0, 0, 0): 5,
            (2, 1, 0, 0, 0): 8,
        }, opciones_rol=3)

        ganador, estado = reglas(contador, INSTANCIAS, regla=2)

        self.assertEqual((ganador[0], indices(ganador[1]), estado), (1.0, (2, 1, 0, 0, 0), "completo"))
        self.assertIn((1, 1, 0, 0, 0), oraculo.evaluadas)
        self.assertIn((2, 1, 0, 0, 0), oraculo.evaluadas)
        self.verificar_presupuesto(contador, oraculo)

    def test_regla_2_conserva_indices_distintos_y_desempata_lexicograficamente(self):
        reglas, contador, oraculo = self.preparar({
            (1, 0, 0, 0, 0): 4,
            (2, 0, 0, 0, 0): 2,
            (1, 1, 0, 0, 0): 7,
            (2, 1, 0, 0, 0): 7,
            (1, 0, 1, 0, 0): 8,
            (2, 1, 1, 0, 0): 8,
        }, opciones_rol=3)

        ganador, estado = reglas(contador, INSTANCIAS, regla=2)

        self.assertEqual((ganador[0], indices(ganador[1]), estado), (1.0, (1, 0, 1, 0, 0), "completo"))
        self.assertIn((1, 1, 1, 0, 0), oraculo.evaluadas)
        self.assertNotIn((2, 1, 1, 0, 0), oraculo.evaluadas)
        self.verificar_presupuesto(contador, oraculo)

    def test_regla_3_mantiene_fijos_los_indices_iniciales_del_otro_grupo(self):
        reglas, contador, oraculo = self.preparar({
            (1, 1, 1, 1, 1): 2,
            (0, 1, 1, 1, 1): 4,
            (0, 0, 1, 1, 1): 5,
            (1, 1, 1, 0, 1): 6,
            (1, 1, 1, 0, 0): 7,
            (0, 0, 1, 0, 0): 8,
        })
        inicial = dict.fromkeys(RANURAS, 1)
        inicial["temperatura"] = 0.0

        ganador, estado = reglas(contador, INSTANCIAS, inicial=inicial, regla=3)

        self.assertEqual((ganador[0], indices(ganador[1]), estado), (0.875, (1, 1, 1, 0, 0), "convergencia"))
        self.assertIn((0, 0, 1, 1, 1), oraculo.evaluadas)
        self.assertIn((1, 1, 1, 0, 0), oraculo.evaluadas)
        for config in oraculo.evaluadas:
            self.assertTrue(config[:3] == (1, 1, 1) or config[3:] == (1, 1), config)
        self.assertEqual(indices(inicial), (1, 1, 1, 1, 1))
        self.verificar_presupuesto(contador, oraculo)

    def test_regla_3_comparte_el_presupuesto_y_devuelve_el_mejor_parcial(self):
        reglas, contador, oraculo = self.preparar({
            (1, 1, 1, 1, 1): 2,
            (1, 1, 1, 0, 1): 6,
        }, presupuesto=5 * len(INSTANCIAS))
        inicial = dict.fromkeys(RANURAS, 1)
        inicial["temperatura"] = 0.0

        ganador, estado = reglas(contador, INSTANCIAS, inicial=inicial, regla=3)

        self.assertEqual((ganador[0], indices(ganador[1]), estado), (0.75, (1, 1, 1, 0, 1), "presupuesto_agotado"))
        self.assertEqual(contador.usadas, contador.B)
        self.assertNotIn((1, 1, 1, 0, 0), oraculo.evaluadas)
        self.verificar_presupuesto(contador, oraculo)

    def test_las_tres_reglas_respetan_un_presupuesto_menor_a_dos_muestras(self):
        for regla in (1, 2, 3):
            with self.subTest(regla=regla, caso="sin ganador"):
                reglas, contador, oraculo = self.preparar({}, presupuesto=len(INSTANCIAS) - 1)
                self.assertEqual(reglas(contador, INSTANCIAS, regla=regla), (None, "sin_ganador"))
                self.assertEqual(oraculo.evaluadas, [])
                self.verificar_presupuesto(contador, oraculo)
            with self.subTest(regla=regla, caso="sin segunda muestra"):
                reglas, contador, oraculo = self.preparar({}, presupuesto=2 * len(INSTANCIAS) - 1)
                ganador, estado = reglas(contador, INSTANCIAS, regla=regla)
                self.assertEqual((ganador[0], indices(ganador[1])), (0.0, (0, 0, 0, 0, 0)))
                self.assertEqual(estado, "presupuesto_agotado")
                self.assertEqual(contador.usadas, len(INSTANCIAS))
                self.verificar_presupuesto(contador, oraculo)

    def test_rechaza_una_regla_fuera_del_contrato(self):
        reglas, contador, oraculo = self.preparar({})
        for regla in (0, 4, "1"):
            with self.subTest(regla=regla):
                with self.assertRaises(ValueError):
                    reglas(contador, INSTANCIAS, regla=regla)
        self.assertEqual(oraculo.evaluadas, [])
        self.verificar_presupuesto(contador, oraculo)


if __name__ == "__main__":
    unittest.main(verbosity=2)
