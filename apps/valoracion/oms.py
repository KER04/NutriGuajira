"""Clasificación nutricional según el estándar OMS 2007 (IMC-para-edad, 5-19 años).

Usa el método LMS con los parámetros de referencia oficiales de la OMS
(Growth reference data for 5-19 years, BMI-for-age). Los datos LMS se
empaquetan en ``data/oms_bmi_lms.json`` y provienen de las tablas oficiales:
https://www.who.int/tools/growth-reference-data-for-5to19-years/indicators/bmi-for-age

A diferencia de los umbrales de IMC de adulto, el z-score IMC-para-edad-y-sexo
es el estándar médico correcto para valorar el estado nutricional infantil.
"""

import json
import math
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "data" / "oms_bmi_lms.json"

# Rango cubierto por la referencia OMS 2007 (en meses): 5 a 19 años.
MES_MIN = 61
MES_MAX = 228


@lru_cache(maxsize=1)
def _tablas():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def zscore_imc(imc, edad_meses, sexo):
    """Devuelve el z-score IMC-para-edad (OMS 2007) o None si no aplica.

    Retorna None cuando faltan datos, el sexo no es 'M'/'F', o la edad está
    fuera del rango 5-19 años (para <5 años se usa otra referencia OMS).
    """
    if imc is None or edad_meses is None or sexo not in ('M', 'F'):
        return None
    if not (MES_MIN <= edad_meses <= MES_MAX):
        return None

    fila = _tablas().get(sexo, {}).get(str(int(edad_meses)))
    if fila is None:
        return None

    L, M, S = fila['L'], fila['M'], fila['S']
    imc = float(imc)
    if L == 0:
        z = math.log(imc / M) / S
    else:
        z = (((imc / M) ** L) - 1) / (L * S)
    return round(z, 2)


def clasificar_por_zscore(z):
    """Clasificación nutricional OMS a partir del z-score IMC-para-edad."""
    if z is None:
        return None
    if z < -3:
        return 'Delgadez severa'
    if z < -2:
        return 'Delgadez'
    if z <= 1:
        return 'Normal'
    if z <= 2:
        return 'Sobrepeso'
    return 'Obesidad'


def valorar_oms(imc, edad_meses, sexo):
    """Atajo: devuelve (z_score, clasificacion) según OMS, o (None, None)."""
    z = zscore_imc(imc, edad_meses, sexo)
    return z, clasificar_por_zscore(z)
