<div align="center">

# 🌿 NutriGuajira

### Sistema experto de valoración nutricional infantil con IA

*Combinando un motor de reglas expertas con inteligencia artificial para combatir la desnutrición infantil en La Guajira, Colombia.*

[![CI](https://github.com/KER04/NutriGuajira/actions/workflows/ci.yml/badge.svg)](https://github.com/KER04/NutriGuajira/actions/workflows/ci.yml)

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.0-092E20?style=for-the-badge&logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq_LLaMA_3.3-F55036?style=for-the-badge&logo=meta&logoColor=white)

</div>

---

## 📖 Sobre el proyecto

**La Guajira ocupa el primer lugar en desnutrición crónica infantil en Colombia.** Las fundaciones y colegios de la región reciben suministros mensuales del **Programa de Alimentación Escolar (PAE)**, pero carecen de herramientas para gestionar la alimentación de forma individualizada.

**NutriGuajira** es ese puente tecnológico: una aplicación web que apoya a nutricionistas en la valoración y el seguimiento nutricional de niños en zonas vulnerables. El sistema une lo mejor de dos mundos:

- 🧠 **Un motor de inferencia basado en reglas expertas** editables, que clasifica el estado nutricional del paciente de forma trazable y auditable.
- 🤖 **Inteligencia artificial (Groq · LLaMA 3.3 70B)** que genera planes alimentarios personalizados usando únicamente los insumos del PAE disponibles y respetando las alergias de cada niño.

> El resultado es una recomendación explicable (¿qué regla se activó y por qué?) enriquecida con un plan práctico y empático para los cuidadores.

---

## ✨ Funcionalidades

| Módulo | Descripción |
|--------|-------------|
| 👤 **Pacientes** | Registro clínico completo: datos antropométricos, alergias, restricciones médicas y representante legal. Cálculo automático de **IMC** y edad. |
| 🩺 **Valoración** | Motor de reglas expertas con **prioridades**; clasifica el estado nutricional y dispara la recomendación correspondiente. |
| 🍎 **Recomendaciones** | Generación de **planes alimentarios con IA** basados en el catálogo PAE, filtrando alérgenos automáticamente. |
| 📈 **Seguimiento** | Evolución mensual del IMC con **gráfica interactiva** (Chart.js). |
| 📊 **Dashboard** | Estadísticas generales y distribución nutricional de la población atendida. |
| ⚙️ **Panel de administración** | Gestión de reglas expertas y catálogo PAE sin tocar código. |
| 🔐 **Autenticación** | Vistas protegidas y sesión de usuario para el personal autorizado. |

---

## 🧠 Lo interesante a nivel técnico

Este proyecto va más allá de un CRUD. Algunos puntos que demuestran las decisiones de ingeniería:

- **Motor de inferencia propio** ([`apps/valoracion/inferencia.py`](apps/valoracion/inferencia.py)): evalúa reglas ordenadas por prioridad contra IMC, edad, nivel socioeconómico y actividad física. Las reglas viven en la base de datos y son **editables desde el admin** — el conocimiento experto está desacoplado del código.
- **Clasificación con estándar médico OMS** ([`apps/valoracion/oms.py`](apps/valoracion/oms.py)): calcula el **z-score IMC-para-edad-y-sexo** por el método LMS con los parámetros oficiales de la *WHO Growth Reference 2007 (5-19 años)*, no umbrales de adulto. Es la forma correcta de valorar el estado nutricional infantil, y está validada con tests contra los valores ancla de las tablas oficiales.
- **Sistema híbrido (reglas + LLM):** la clasificación determinista y trazable la hacen las reglas; la IA solo redacta el plan práctico. Así se obtiene lo explicable *y* lo personalizado.
- **Integración con LLM productiva** ([`apps/valoracion/groq_ia.py`](apps/valoracion/groq_ia.py)): prompt estructurado con manejo de errores para no romper el flujo si la API falla.
- **Arquitectura modular** en apps Django con responsabilidades claras y modelos relacionales normalizados.
- **Configuración por entorno** con variables sensibles fuera del repositorio (`.env`).

---

## 🛠️ Tecnologías

- **Backend:** Python 3.12+ · Django 6
- **Base de datos:** SQLite
- **Frontend:** Bootstrap 5 · Bootstrap Icons · Chart.js
- **IA:** Groq API (LLaMA 3.3 70B Versatile)
- **Config:** python-dotenv

---

## 🏗️ Arquitectura

```
NutriGuajira/
├── core/                    # Configuración del proyecto (settings, urls, dashboard)
├── apps/
│   ├── pacientes/           # Pacientes, EPS, representantes, alergias, restricciones
│   ├── valoracion/          # Motor de reglas + integración IA + consultas
│   │   ├── inferencia.py    #   → motor de inferencia basado en reglas
│   │   └── groq_ia.py       #   → generación de planes con LLaMA 3.3
│   ├── recomendaciones/     # Catálogo PAE (alimentos, categorías) y recomendaciones
│   └── seguimiento/         # Evolución del IMC en el tiempo
├── templates/               # Plantillas HTML (Bootstrap 5)
├── static/                  # CSS y recursos estáticos
└── manage.py
```

**Flujo de una valoración:**

```
Paciente → cálculo de IMC → motor de reglas (clasificación) → filtrado PAE por alergias
        → IA genera plan alimentario → recomendación explicable + seguimiento
```

---

## 🚀 Instalación

```bash
# 1. Clonar el repositorio
git clone https://github.com/KER04/NutriGuajira.git
cd NutriGuajira

# 2. Crear y activar el entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / macOS

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
#    Copia la plantilla y completa tus valores reales
cp .env.example .env         # (en Windows: copy .env.example .env)

# 5. Aplicar migraciones
python manage.py migrate

# 6. Cargar datos iniciales (catálogo PAE y reglas expertas)
python manage.py loaddata apps/recomendaciones/fixtures/datos_iniciales.json
python manage.py loaddata apps/valoracion/fixtures/reglas.json

# 7. Crear un superusuario
python manage.py createsuperuser

# 8. Levantar el servidor
python manage.py runserver
```

La app quedará disponible en **http://127.0.0.1:8000/** y el panel de administración en **/admin/**.

### 🔑 Variables de entorno (`.env`)

| Variable | Descripción |
|----------|-------------|
| `SECRET_KEY` | Clave secreta de Django. Genera una única para tu instalación. |
| `GROQ_API_KEY` | Clave de la API de Groq — obtenla en [console.groq.com/keys](https://console.groq.com/keys). |
| `DEBUG` | `True` en desarrollo, `False` en producción. |

---

## ☁️ Despliegue (demo en vivo)

El proyecto está listo para desplegarse en **Render** (plan gratuito) con Gunicorn,
WhiteNoise (estáticos) y PostgreSQL. Incluye un blueprint [`render.yaml`](render.yaml).

1. Sube el repo a GitHub.
2. En Render: **New + → Blueprint** y selecciona el repositorio.
3. Render crea la web y la base de datos automáticamente; añade tu `GROQ_API_KEY` en el panel.
4. Al terminar tendrás una URL pública `https://<tu-app>.onrender.com`.

Variables de entorno relevantes en producción: `DEBUG=False`, `ALLOWED_HOSTS`,
`CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `SECURE_SSL_REDIRECT=True` (ver [`.env.example`](.env.example)).

## 🤖 Uso de IA en el desarrollo

- **Claude (Anthropic):** apoyo en el diseño de modelos relacionales, la estructura del proyecto Django, el motor de inferencia y las vistas/plantillas.
- **Groq · LLaMA 3.3 70B:** integrado dentro de la aplicación para generar los planes alimentarios personalizados en tiempo de ejecución.

---

## 👤 Autor

**Kevin Estrada**
📧 [vinke290407@gmail.com](mailto:vinke290407@gmail.com)

> Proyecto desarrollado como sistema experto aplicado a un problema social real de La Guajira, Colombia.

---

<div align="center">
<sub>Hecho con 💚 para combatir la desnutrición infantil en La Guajira.</sub>
</div>
