# -*- coding: utf-8 -*-
"""
Módulo de seguridad de datos.

Responsabilidades:
1. Anonimización / enmascaramiento de PII (Información Personal Identificable)
   ANTES de que cualquier dato salga del sistema hacia un LLM externo (Gemini).
2. Neutralización de inyección de prompts (prompt injection) en texto libre
   proveniente de usuarios (p. ej. survey_feedback).

Diseño de defensa en profundidad (3 capas):
  Capa 1 — Normalización: unifica separadores y caracteres invisibles para que
           un atacante no evada los patrones con puntos, espacios o unicode.
  Capa 2 — Regex deterministas: estructuras conocidas (email, tarjeta, CLABE,
           RFC, CURP, teléfono, IP), nombres propios y direcciones.
  Capa 3 — NER opcional (Microsoft Presidio): si está instalado, añade detección
           de entidades por modelo. Si no, el sistema funciona igual con la capa 2.

Filosofía: ante la duda, SOBRE-enmascarar. Es preferible ocultar de más que
filtrar PII a un tercero.
"""

import re
import unicodedata

# ---------------------------------------------------------------------------
# CAPA 1 — Normalización de separadores e invisibles
# ---------------------------------------------------------------------------
# Separadores que un atacante puede intercalar dentro de PII numérica para
# evadir los patrones (espacio, tab, guion, punto, slash, no-break space).
_SEP = r"[ \t\-. /]"


def _eliminar_caracteres_control(texto):
    """Quita caracteres de control e invisibles usados para ocultar payloads."""
    texto = unicodedata.normalize("NFKC", texto)
    return "".join(
        ch for ch in texto
        if unicodedata.category(ch) not in ("Cc", "Cf") or ch in ("\n", "\t")
    )


# ---------------------------------------------------------------------------
# CAPA 2a — PII ESTRUCTURADA (orden: de más específico a más genérico)
# ---------------------------------------------------------------------------
_PATRONES_PII = [
    # Correos electrónicos
    ("[EMAIL]", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    # CLABE interbancaria (18 dígitos, admite separadores)
    ("[CLABE]", re.compile(rf"\b(?:\d{_SEP}?){{18}}\b")),
    # Tarjetas (13-19 dígitos, admite separadores: espacio, guion, punto, slash)
    ("[TARJETA]", re.compile(rf"\b(?:\d{_SEP}?){{13,19}}\b")),
    # CURP (18 caracteres con estructura oficial)
    ("[CURP]", re.compile(r"\b[A-Z][AEIOUX][A-Z]{2}\d{6}[HM][A-Z]{5}[0-9A-Z]\d\b", re.IGNORECASE)),
    # RFC (persona física 13 / moral 12)
    ("[RFC]", re.compile(r"\b[A-ZÑ&]{3,4}\d{6}[0-9A-Z]{2,3}\b", re.IGNORECASE)),
    # Teléfonos (opcional +52, 10 dígitos con separadores o paréntesis)
    ("[TELEFONO]", re.compile(rf"(?:\+?52{_SEP}?)?(?:\(?\d{{2,3}}\)?{_SEP}?)?\d{{3,4}}{_SEP}?\d{{4}}\b")),
    # Direcciones IP
    ("[IP]", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    # Cualquier otra secuencia larga de dígitos (>= 7, con o sin separadores)
    ("[NUMERO]", re.compile(rf"\b\d(?:{_SEP}?\d){{6,}}\b")),
]

# ---------------------------------------------------------------------------
# CAPA 2b — NOMBRES PROPIOS Y DIRECCIONES (heurística)
# ---------------------------------------------------------------------------
_PALABRA_NOMBRE = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+"          # Título: "Juan"
_PALABRA_MAYUS = r"[A-ZÁÉÍÓÚÑ]{2,}"                    # MAYÚSCULAS: "JUAN"
_CONECTOR = r"(?:de|del|la|las|los|y|san|santa)"

# Nombre completo en Título: 2+ palabras capitalizadas (con conectores).
_NOMBRE_COMPLETO = re.compile(
    rf"\b{_PALABRA_NOMBRE}(?:\s+(?:{_CONECTOR}\s+)?{_PALABRA_NOMBRE}){{1,4}}\b"
)

# Nombre completo en MAYÚSCULAS: 2+ palabras ("JUAN PEREZ", "MARIA LOPEZ").
_NOMBRE_MAYUS = re.compile(
    rf"\b{_PALABRA_MAYUS}(?:\s+{_PALABRA_MAYUS}){{1,4}}\b"
)

# Disparador FUERTE (casi siempre seguido de nombre): captura cualquier caso.
_NOMBRE_TRIGGER_FUERTE = re.compile(
    r"((?:me\s+llamo|mi\s+nombre\s+es|atentamente|atte\.?|de\s+parte\s+de|firma:?)\s+)"
    r"([A-Za-záéíóúñÁÉÍÓÚÑ]+(?:\s+[A-Za-záéíóúñÁÉÍÓÚÑ]+){0,2})",
    re.IGNORECASE,
)

# Disparador "soy": solo enmascara si lo sigue un nombre capitalizado o en
# mayúsculas (para no romper frases como "soy cliente frecuente").
_NOMBRE_TRIGGER_SOY = re.compile(
    rf"((?:[Ss]oy)\s+)((?:{_PALABRA_NOMBRE}|{_PALABRA_MAYUS})(?:\s+(?:{_PALABRA_NOMBRE}|{_PALABRA_MAYUS})){{0,3}})"
)

# Código postal explícito
_CP = re.compile(r"\b(?:c\.?\s?p\.?|c[oó]digo\s+postal)\s*:?\s*\d{5}\b", re.IGNORECASE)

# Dirección con prefijo de vialidad (calle, av, colonia, ...)
_DIRECCION = re.compile(
    r"\b(?:calle|av\.?|avenida|blvd\.?|boulevard|colonia|col\.?|calzada|calz\.?|"
    r"privada|priv\.?|cerrada|andador|carretera|carr\.?|prolongaci[oó]n|circuito|eje)"
    r"\s+[\wáéíóúñ#.,\- ]{2,50}?\d{1,6}\b",
    re.IGNORECASE,
)

# Dirección tras frase disparadora ("vivo en Reforma 222", "domicilio ...").
_DIRECCION_TRIGGER = re.compile(
    r"((?:vivo\s+en|domicilio|direcci[oó]n|ubicad[oa]\s+en|en\s+la\s+calle)\s+)"
    r"([\wáéíóúñ#.,\- ]{2,50}?\d{1,6})",
    re.IGNORECASE,
)


def anonimizar_texto(texto):
    """Reemplaza cualquier PII detectada en `texto` por etiquetas genéricas.

    Aplica las 3 capas. Es idempotente y seguro ante None / valores no string.
    """
    if texto is None:
        return ""
    if not isinstance(texto, str):
        texto = str(texto)

    # Capa 1: normaliza para que no se evadan los patrones.
    limpio = _eliminar_caracteres_control(texto)

    # Capa 2a: PII estructurada.
    for etiqueta, patron in _PATRONES_PII:
        limpio = patron.sub(etiqueta, limpio)

    # Capa 2b: direcciones (antes que nombres) y nombres propios.
    limpio = _CP.sub("[DIRECCION]", limpio)
    limpio = _DIRECCION.sub("[DIRECCION]", limpio)
    limpio = _DIRECCION_TRIGGER.sub(r"\1[DIRECCION]", limpio)
    limpio = _NOMBRE_TRIGGER_FUERTE.sub(r"\1[NOMBRE]", limpio)
    limpio = _NOMBRE_TRIGGER_SOY.sub(r"\1[NOMBRE]", limpio)
    limpio = _NOMBRE_COMPLETO.sub("[NOMBRE]", limpio)
    limpio = _NOMBRE_MAYUS.sub("[NOMBRE]", limpio)

    # Capa 3: NER opcional (no rompe si Presidio no está instalado).
    limpio = _anonimizar_con_presidio(limpio)

    return limpio


# ---------------------------------------------------------------------------
# CAPA 3 — NER opcional con Microsoft Presidio (best-effort)
# ---------------------------------------------------------------------------
_PRESIDIO_ANALYZER = None  # None = sin intentar; False = no disponible


def _anonimizar_con_presidio(texto):
    """Si Presidio está instalado, refuerza la detección por NER. Si no, no-op."""
    global _PRESIDIO_ANALYZER
    if _PRESIDIO_ANALYZER is False:
        return texto
    if _PRESIDIO_ANALYZER is None:
        try:
            from presidio_analyzer import AnalyzerEngine
            _PRESIDIO_ANALYZER = AnalyzerEngine()
        except Exception:
            _PRESIDIO_ANALYZER = False
            return texto
    try:
        resultados = _PRESIDIO_ANALYZER.analyze(text=texto, language="es")
        # Reemplaza de derecha a izquierda para no descuadrar los índices.
        for r in sorted(resultados, key=lambda x: x.start, reverse=True):
            texto = texto[:r.start] + f"[{r.entity_type}]" + texto[r.end:]
    except Exception:
        return texto
    return texto


# ---------------------------------------------------------------------------
# DEFENSA CONTRA INYECCIÓN DE PROMPTS
# ---------------------------------------------------------------------------
# IMPORTANTE: la protección principal es estructural (el llamador envuelve este
# texto en delimitadores <<<DATOS_NO_CONFIABLES>>> y el system prompt ordena
# tratarlo como datos). Esta lista es una capa secundaria de defensa en
# profundidad; por diseño no pretende ser exhaustiva.
_FRASES_INYECCION = re.compile(
    r"(ignora(r|te|do|los?|las?)?)\b"
    r"|(olv[ií]da(r|te|lo|los|las)?)\b"
    r"|(no\s+(tomes|hagas|prestes)\s+(en\s+)?(cuenta|caso))"
    r"|(a\s+partir\s+de\s+ahora)"
    r"|(de\s+ahora\s+en\s+adelante)"
    r"|(nuevas?\s+instruccion)"
    r"|(responde\s+(solo|s[oó]lo|[uú]nicamente))"
    r"|(ignore\s+(all\s+)?(previous|above|prior))"
    r"|(disregard\s+(all\s+)?(previous|above|prior))"
    r"|(forget\s+(everything|all|previous))"
    r"|(you\s+are\s+now)"
    r"|(system\s*prompt)"
    r"|(act(úa|ua)\s+como)"
    r"|((reveal|revela(r)?)\s+(tu|your|el|the|lo))"
    r"|(instruccion(es)?\s+(anterior|previa|de\s+arriba))"
    r"|((lo|las)\s+(anterior|de\s+arriba|indicaciones))",
    re.IGNORECASE,
)


def sanitizar_input_usuario(texto, max_len=300):
    """Limpia texto libre del usuario antes de incrustarlo en un prompt.

    1. Elimina caracteres de control / invisibles.
    2. Neutraliza frases de inyección conocidas (capa secundaria).
    3. Trunca a `max_len` para limitar la superficie de ataque.
    """
    if texto is None:
        return ""
    if not isinstance(texto, str):
        texto = str(texto)

    texto = _eliminar_caracteres_control(texto)
    texto = _FRASES_INYECCION.sub("[CONTENIDO FILTRADO]", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) > max_len:
        texto = texto[:max_len].rstrip() + "…"
    return texto


def proteger_feedback(texto):
    """Pipeline completo para feedback de usuario: anonimiza PII y neutraliza inyección."""
    return sanitizar_input_usuario(anonimizar_texto(texto))
