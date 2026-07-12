import logging
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

MODELO = "llama-3.3-70b-versatile"
TIMEOUT_SEGUNDOS = 30.0

# Mensaje que se muestra al usuario cuando la IA no está disponible.
# La recomendación base (basada en reglas) se muestra igual, así que el
# flujo nunca se rompe por un fallo de la IA.
_MENSAJE_NO_DISPONIBLE = (
    "El plan con IA no está disponible en este momento. "
    "Se muestra la recomendación basada en las reglas expertas."
)

# Cliente creado de forma perezosa: no se instancia al importar el módulo,
# así el proyecto (y los tests / CI) funcionan aunque no haya GROQ_API_KEY.
_client = None


def _get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            logger.warning("GROQ_API_KEY no configurada; se omite la generación con IA.")
            return None
        from groq import Groq
        _client = Groq(api_key=api_key, timeout=TIMEOUT_SEGUNDOS, max_retries=1)
    return _client


def _construir_prompt(paciente, clasificacion, nombres_alimentos, imc_valor):
    alergias = ", ".join([a.descripcion for a in paciente.alergias.all()]) or "ninguna"
    return f"""
    Eres un asistente nutricional especializado en nutrición infantil en zonas vulnerables de Colombia.

    Genera un plan alimentario personalizado para el siguiente paciente:

    - Nombre: {paciente.nombre_completo}
    - Sexo: {paciente.get_sexo_display() or "No especificado"}
    - Edad: {paciente.edad} años
    - IMC: {imc_valor}
    - Estado nutricional: {clasificacion}
    - Nivel socioeconómico: {paciente.get_nivel_socioeconomico_display()}
    - Nivel de actividad física: {paciente.get_nivel_actividad_display()}
    - Alergias: {alergias}
    - Alimentos PAE disponibles: {nombres_alimentos}

    El plan debe:
    1. Usar solo los alimentos PAE disponibles
    2. Incluir recomendaciones para desayuno, almuerzo y cena
    3. Considerar las alergias del paciente
    4. Ser comprensible para padres o cuidadores
    5. Incluir una meta nutricional para el próximo mes

    Responde en español, de forma clara y empática. Máximo 300 palabras.
    """


def generar_plan_alimentario(paciente, clasificacion, alimentos, imc=None):
    """Genera un plan alimentario con IA.

    Nunca lanza excepción: si la IA no está configurada o falla, devuelve
    un mensaje amigable y el flujo de valoración continúa con la
    recomendación basada en reglas.
    """
    client = _get_client()
    if client is None:
        return _MENSAJE_NO_DISPONIBLE

    nombres_alimentos = ", ".join([a.nombre for a in alimentos]) if alimentos else "alimentos básicos del PAE"
    imc_valor = imc if imc is not None else paciente.imc
    prompt = _construir_prompt(paciente, clasificacion, nombres_alimentos, imc_valor)

    try:
        response = client.chat.completions.create(
            model=MODELO,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
        )
        return response.choices[0].message.content
    except Exception:
        logger.exception("Fallo al generar el plan alimentario con Groq")
        return _MENSAJE_NO_DISPONIBLE
