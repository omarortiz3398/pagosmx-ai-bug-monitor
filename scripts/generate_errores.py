# DATOS SINTÉTICOS: este script genera datos ARTIFICIALES con Faker.
# No corresponden a personas, empresas ni transacciones reales. "PagosMX" es una marca ficticia.
import os
import sqlite3
import random
from pathlib import Path
from faker import Faker
from datetime import timedelta

fake = Faker("es_MX")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("DB_PATH", str(PROJECT_ROOT / "data" / "bugs_prediction.db"))
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
    SELECT id_compra, id_usuario, fecha_compra, plataforma, monto_compra
        FROM DB_Compras
        WHERE status_compra = "Fallida"
               """)
compras_fallidas = cursor.fetchall()

codigos_error = ["ERR_CERT_001", "ERR_CERT_002", "ERR_PAY_SSL", "ERR_TOKEN_EXP"]
descripciones = [
    "Certificado de pago expirado",
    "Error de validación SSL",
    "Token de sesión inválido",
    "Fallo en autenticación de pago"
]

errores = []
for compra in compras_fallidas:
    id_compra = compra[0]
    id_usuario = compra[1]
    fecha_compra = compra[2]
    plataforma = compra[3]
    monto = compra[4]
    codigo = random.choice(codigos_error)
    descripcion = random.choice(descripciones)
    id_session = fake.uuid4()
    resuelto_en_sesion = random.choices([0,1], weights=[90, 10])[0]
    if plataforma == "iOS":
        modelo_celular = random.choice(["iPhone 12", "iPhone 13", "iPhone 14", "iPhone 15", "iPhone 16", "iPhone 17"])
    else:
        modelo_celular = random.choice(["Samsung Galaxy S21", "Google Pixel 6", "OnePlus 9", "Xiaomi Mi 11", "Huawei P40", "Motorola Edge"])
    if plataforma == "iOS":
        version_app = random.choice(["14", "14.1", "14.2", "15"])
    else:
        version_app = "15.0"
    tipo_pago_error = random.choice(["PagosMX", "VISA", "Mastercard", "OXXO"])
    compra_internacional = random.choices([0,1], weights=[80, 20])[0]

    errores.append((
        id_usuario, id_compra, id_session, fecha_compra, plataforma, modelo_celular, version_app, codigo, tipo_pago_error, monto, compra_internacional, resuelto_en_sesion, descripcion
    ))

cursor.executemany("""
    INSERT INTO DB_Errores (id_usuario, id_compra, id_sesion, fecha_hora, plataforma, modelo_celular, version_app, codigo_error, tipo_pago_error, monto_en_error, compra_internacional, resuelto_en_sesion, descripcion_error)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   """, errores)
conn.commit()
conn.close()
print(f"{len(errores)} errores insertados!")