# 🤖 AI Bug Monitoring Agent — Diagnóstico de Incidentes de Pagos

Plataforma de monitoreo y diagnóstico de incidentes en producción para **PagosMX**,
una empresa de pagos **ficticia**. Combina un **dashboard analítico** (Streamlit) con
un **agente de IA** (Google Gemini) que detecta el patrón de un bug recurrente,
calcula su impacto financiero y operativo, y propone un plan de acción.

> ⚠️ **Datos 100% sintéticos.** "PagosMX" es una marca ficticia y toda la
> información de este proyecto es **generada artificialmente** con
> [Faker](https://faker.readthedocs.io/). No corresponde a ninguna persona,
> empresa ni base de datos real, ni está afiliada a ninguna marca existente.

---

## ✨ Características

- **Dashboard interactivo** con KPIs financieros y visualizaciones de series de tiempo.
- **Agente de diagnóstico con IA** que identifica la causa raíz (expiración cíclica de certificado SSL).
- **Seguridad por diseño:**
  - Anonimización de PII en capas (correos, teléfonos, tarjetas, RFC, CURP, CLABE, IP, **nombres y direcciones**) **antes** de enviar datos al LLM, robusta ante evasión por separadores (puntos, guiones, slash) y unicode invisible.
  - Capa NER **opcional** (Microsoft Presidio) para reforzar nombres en texto libre: `pip install -r requirements-nlp.txt`.
  - Defensa contra **inyección de prompts** en texto libre de usuarios.
  - Control de acceso por contraseña y *rate limiting* anti abuso de API (denial-of-wallet).
  - Conexiones a base de datos en modo **solo lectura**.
  - Gestión de secretos vía variables de entorno (`.env`) y `pre-commit` con `gitleaks`.

---

## 🏗️ Arquitectura

```
┌──────────────┐     métricas agregadas      ┌──────────────┐
│  SQLite (RO) │ ──► anonimización + saneo ──►│ Agente Gemini│
└──────────────┘     (src/security.py)        └──────────────┘
        ▲                                             │
        │ lectura                                     ▼ diagnóstico
┌──────────────────────────────────────────────────────────────┐
│                  Dashboard Streamlit (auth)                    │
└──────────────────────────────────────────────────────────────┘
```

---

## 🚀 Puesta en marcha

```bash
# 1. Crear entorno virtual e instalar dependencias
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Configurar variables de entorno
cp .env.example .env
#    edita .env y coloca tu GEMINI_API_KEY y un APP_PASSWORD

# 3. Generar la base de datos sintética (no se versiona)
python scripts/build_database.py

# 4. Ejecutar el dashboard
streamlit run dashboard.py
```

Para ejecutar solo el agente por consola:

```bash
python -m src.agent
```

---

## 🔒 Buenas prácticas de seguridad incluidas

| Riesgo                            | Mitigación implementada                                        |
|-----------------------------------|---------------------------------------------------------------|
| Fuga de secretos en Git           | `.gitignore` + `.env.example` + `pre-commit` con `gitleaks`    |
| PII enviada a un LLM externo      | `src/security.py` → `anonimizar_texto()`                       |
| Inyección de prompts              | Saneo + delimitadores `<<<DATOS_NO_CONFIABLES>>>`             |
| Acceso público no autorizado      | Gate de contraseña (`APP_PASSWORD`)                           |
| Abuso de la API (denial-of-wallet)| *Rate limiting* por sesión                                     |
| Escritura accidental en la BD     | Conexiones SQLite en modo solo lectura                         |

---

## 📁 Estructura

```
.
├── dashboard.py              # App Streamlit (con autenticación)
├── src/
│   ├── agent.py              # Agente de IA (anonimiza antes de enviar al LLM)
│   └── security.py           # Anonimización de PII + defensa anti prompt-injection
├── scripts/
│   ├── create_tables.py      # Esquema de la base de datos
│   ├── generate_*.py         # Generadores de datos sintéticos
│   └── build_database.py     # Orquestador (crea y puebla la BD)
├── sql/                      # Consultas de exploración
├── requirements.txt
├── .env.example
├── .gitignore
└── .pre-commit-config.yaml
```

---

## 📄 Licencia

MIT — ver [LICENSE](LICENSE).
