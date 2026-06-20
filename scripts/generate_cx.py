# -*- coding: utf-8 -*-
# DATOS SINTÉTICOS: este script genera datos ARTIFICIALES con Faker.
# No corresponden a personas, empresas ni transacciones reales. "PagosMX" es una marca ficticia.
import os
import sqlite3
import random
from pathlib import Path
from faker import Faker
from datetime import datetime, timedelta

# Inicialización de Faker con localización en español mexicano
fake = Faker("es_MX")

# Ruta relativa al proyecto (sin rutas absolutas con el nombre de usuario)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("DB_PATH", str(PROJECT_ROOT / "data" / "bugs_prediction.db"))

# Conexión a SQLite
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Pool de 20 agentes fijos para dar realismo a los tickets
agentes = [f"AG_{str(i).zfill(2)}" for i in range(1, 21)]

# Costos por canal (en USD)
COSTOS_CANAL = {
    "Chat": 2.00,
    "Email": 1.50,
    "Llamada": 8.00,
    "Self-service": 0.50
}

# Comentarios predefinidos para la encuesta de satisfacción (CSAT)
FEEDBACK_POSITIVO = [
    "Excelente atención y muy rápida.",
    "Resolvieron mi duda sobre el envío.",
    "El agente fue muy amable y paciente.",
    "Todo bien, gracias por la ayuda.",
    "Atención eficiente, resolví mi problema.",
    "Satisfecho con la respuesta y el tiempo de espera.",
    "Tardó un poco en conectar pero resolvieron todo.",
    "El trámite de devolución fue muy sencillo."
]

FEEDBACK_NEGATIVO = [
    "No funciona el pago con PagosMX, da error SSL.",
    "El pago falló pero me cobraron el dinero de mi cuenta.",
    "La app se cierra sola cuando intento pagar en iOS.",
    "Error de conexión en el checkout, pésimo servicio.",
    "Intenté pagar varias veces y marca error de certificado.",
    "No me permite hacer la compra con mi tarjeta en Android 15.",
    "Llevo horas intentando pagar y el sistema está caído."
]

# Consultar los errores de la tabla DB_errores
cursor.execute("SELECT id_compra, id_usuario, fecha_hora, plataforma, monto_en_error FROM DB_errores")
errores = cursor.fetchall()

# Obtener una lista de compras completadas para el grupo de control (Población B)
cursor.execute("SELECT id_compra, id_usuario, fecha_compra FROM DB_Compras WHERE status_compra = 'Completada'")
compras_completadas = cursor.fetchall()

tickets_insertar = []

# ==========================================
# POBLACIÓN A: Tickets asociados a errores (Bugs)
# ==========================================
# Solo aquellos errores con resuelto_en_sesion = 0 (o simulando que casi todos contactan)
# Revisamos en la DB los errores que tengan resuelto_en_sesion = 0
cursor.execute("SELECT id_compra, id_usuario, fecha_hora, plataforma, monto_en_error, resuelto_en_sesion FROM DB_errores")
errores_detalle = cursor.fetchall()

for error in errores_detalle:
    id_compra, id_usuario, fecha_hora_str, plataforma, monto, resuelto_en_sesion = error
    
    # Si se resolvió en la misma sesión de la app (resuelto_en_sesion == 1),
    # hay menor probabilidad de contactar a soporte (ej. 10%). Si no se resolvió, contactan el 100%.
    probabilidad_contacto = 0.10 if resuelto_en_sesion == 1 else 1.00
    
    if random.random() <= probabilidad_contacto:
        # Fecha de contacto: de 5 minutos a 48 horas después del error
        error_dt = datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M:%S")
        fecha_contacto_dt = error_dt + timedelta(hours=random.uniform(0.1, 48.0))
        
        # Atributos comunes
        user_type = random.choices(["New", "Returning", "Churned"], weights=[20, 65, 15])[0]
        premium_user = random.choices([0, 1], weights=[70, 30])[0]
        region = random.choice(["CDMX", "Jalisco", "NL", "Puebla", "Yucatán", "Otro"])
        canal = random.choices(["Chat", "Email", "Llamada", "Self-service"], weights=[50, 20, 25, 5])[0]
        costo = COSTOS_CANAL[canal]
        agente = random.choice(agentes)
        
        # Durante el bug, el CSAT y FCR bajan
        first_contact_res = random.choices([0, 1], weights=[60, 40])[0] # 40% FCR
        recontacto = 1 - first_contact_res
        num_recontactos = random.randint(1, 3) if recontacto == 1 else 0
        
        # Tiempos de la llamada / interacción
        tiempo_inicio = fecha_contacto_dt.strftime("%Y-%m-%d %H:%M:%S")
        tiempo_fin = (fecha_contacto_dt + timedelta(minutes=random.randint(5, 45))).strftime("%Y-%m-%d %H:%M:%S")
        fecha_contact = fecha_contacto_dt.strftime("%Y-%m-%d")
        
        # CSAT y comentarios (Población A = frustrados)
        csat = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
        survey_feedback = random.choice(FEEDBACK_NEGATIVO)
        
        tickets_insertar.append((
            fake.uuid4(), id_usuario, id_compra, user_type, premium_user, region,
            fecha_contact, canal, "Error de pago", first_contact_res, recontacto,
            num_recontactos, tiempo_inicio, tiempo_fin, costo, agente, survey_feedback, csat
        ))
        
        # Si hubo recontactos, generamos las interacciones adicionales en la bitácora
        if recontacto == 1:
            for j in range(1, num_recontactos + 1):
                # Cada recontacto es más tarde (de 6 a 24 horas después del anterior)
                fecha_contacto_dt = fecha_contacto_dt + timedelta(hours=random.uniform(6, 24))
                canal_re = random.choices(["Chat", "Email", "Llamada"], weights=[60, 10, 30])[0]
                costo_re = COSTOS_CANAL[canal_re]
                agente_re = random.choice(agentes)
                
                # El último recontacto resuelve el ticket
                fcr_re = 1 if j == num_recontactos else 0
                csat_re = random.choices([1, 2, 3, 4], weights=[40, 30, 20, 10])[0] if fcr_re == 1 else random.choices([1, 2], weights=[70, 30])[0]
                feedback_re = random.choice(FEEDBACK_NEGATIVO) if fcr_re == 0 else "Al fin lo solucionaron, pero tardó mucho."
                
                tickets_insertar.append((
                    fake.uuid4(), id_usuario, id_compra, user_type, premium_user, region,
                    fecha_contacto_dt.strftime("%Y-%m-%d"), canal_re, "Error de pago", 0, 1,
                    num_recontactos, fecha_contacto_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    (fecha_contacto_dt + timedelta(minutes=random.randint(5, 45))).strftime("%Y-%m-%d %H:%M:%S"),
                    costo_re, agente_re, feedback_re, csat_re
                ))

# ==========================================
# POBLACIÓN B: Tickets generales (Grupo de Control)
# ==========================================
# Rellenar hasta tener aproximadamente 1,500 filas
total_generados = len(tickets_insertar)
tickets_faltantes = 1500 - total_generados

motivos_generales = ["Consulta de envío", "Devolución", "Problema con vendedor", "Otro"]
motivos_pesos = [40, 30, 20, 10]

for _ in range(tickets_faltantes):
    # Elegir una compra completada aleatoria
    compra = random.choice(compras_completadas)
    id_compra_comp, id_usuario_comp, fecha_compra_str = compra
    
    compra_dt = datetime.strptime(fecha_compra_str, "%Y-%m-%d %H:%M:%S")
    # El contacto ocurre entre 1 y 5 días después de la compra
    fecha_contacto_dt = compra_dt + timedelta(days=random.uniform(1.0, 5.0))
    
    user_type = random.choices(["New", "Returning", "Churned"], weights=[20, 65, 15])[0]
    premium_user = random.choices([0, 1], weights=[70, 30])[0]
    region = random.choice(["CDMX", "Jalisco", "NL", "Puebla", "Yucatán", "Otro"])
    canal = random.choices(["Chat", "Email", "Llamada", "Self-service"], weights=[50, 20, 25, 5])[0]
    costo = COSTOS_CANAL[canal]
    agente = random.choice(agentes)
    motivo = random.choices(motivos_generales, weights=motivos_pesos)[0]
    
    # CSAT y FCR normales (altos)
    first_contact_res = random.choices([0, 1], weights=[25, 75])[0] # 75% FCR
    recontacto = 1 - first_contact_res
    num_recontactos = random.randint(1, 2) if recontacto == 1 else 0
    
    tiempo_inicio = fecha_contacto_dt.strftime("%Y-%m-%d %H:%M:%S")
    tiempo_fin = (fecha_contacto_dt + timedelta(minutes=random.randint(5, 30))).strftime("%Y-%m-%d %H:%M:%S")
    fecha_contact = fecha_contacto_dt.strftime("%Y-%m-%d")
    
    # CSAT y comentarios (Población B = satisfechos o neutrales)
    csat = random.choices([1, 2, 3, 4, 5], weights=[2, 8, 20, 40, 30])[0]
    survey_feedback = random.choice(FEEDBACK_POSITIVO) if csat >= 3 else "El servicio fue lento."
    
    tickets_insertar.append((
        fake.uuid4(), id_usuario_comp, id_compra_comp, user_type, premium_user, region,
        fecha_contact, canal, motivo, first_contact_res, recontacto,
        num_recontactos, tiempo_inicio, tiempo_fin, costo, agente, survey_feedback, csat
    ))

# Insertar todos los registros en DB_Contacto_CX
cursor.executemany("""
    INSERT INTO DB_Contacto_CX (
        id_ticket, id_usuario, id_compra, user_type, premium_user, region,
        fecha_contact, canal_contacto, motivo_contacto, first_contact_res, recontacto,
        num_recontactos, tiempo_inicio, tiempo_fin, costo_interacción, id_agente, survey_feedback, csat
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""", tickets_insertar)

conn.commit()
conn.close()

print(f"Generación completa: {len(tickets_insertar)} tickets insertados en DB_Contacto_CX.")
