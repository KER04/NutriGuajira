def calcular_imc(peso_kg, talla_cm):
    """Calcula el IMC a partir del peso (kg) y la talla (cm).

    Retorna None si la talla no es válida (evita división por cero).
    """
    try:
        talla_m = float(talla_cm) / 100
        if talla_m <= 0:
            return None
        return round(float(peso_kg) / (talla_m ** 2), 2)
    except (TypeError, ValueError):
        return None
