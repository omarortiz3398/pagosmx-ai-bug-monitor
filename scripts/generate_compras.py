# DATOS SINTÉTICOS: este script genera datos ARTIFICIALES con Faker.
# No corresponden a personas, empresas ni transacciones reales. "PagosMX" es una marca ficticia.
import os
import sqlite3
import random
from pathlib import Path
from faker import Faker
from datetime import datetime, timedelta

fake= Faker("es_MX")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("DB_PATH", str(PROJECT_ROOT / "data" / "bugs_prediction.db"))
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

usuarios = [fake.uuid4() for _ in range (5000)]

plataformas=["iOS", "Android", "Web"]
pesos = [40, 35, 25]

versiones_ios = ["17.0", "17.1", "17.2", "17.3", "17.4"]
versiones_android = ["13.0", "13.1", "14.0", "14.1", "15.0"]
version_buggy_android = "15.0"

bug_periodos = [
    (datetime(2025, 1, 1), datetime(2025, 1, 2)),
    (datetime(2025, 4, 1), datetime(2025, 4, 2)),
    (datetime(2025, 7, 1), datetime(2025, 7, 2)),
    (datetime(2025, 10, 1), datetime(2025, 10, 2)),
]

def tiene_bug (fecha, plataforma, version, monto):
    en_periodo = any(inicio <= fecha <= fin for inicio, fin in bug_periodos)

    if not en_periodo:
        return False
    if plataforma == "Web":
        return False
    if not (500 <= monto <= 1500):
        return False
    if plataforma == "Android" and version != version_buggy_android:
        return False
    return True

compras = []

fecha_inicio = datetime(2025, 1, 1)
fecha_fin = datetime(2025, 12, 31)

for i in range(50000):
    usuario = random.choice(usuarios)
    plataforma = random.choices(plataformas, weights=pesos)[0]
    monto = round(random.uniform(100, 5000),2)

    if plataforma == "iOS":
        version = random.choice(versiones_ios)
    elif plataforma == "Android":
        version = random.choice(versiones_android)
    else:
        version = None
    
    fecha = fecha_inicio + timedelta(days=random.randint(0,364))

    bug = tiene_bug(fecha, plataforma, version, monto)
    status = "Fallida" if bug else "Completada"

    compras.append((
        usuario, fecha.strftime("%Y-%m-%d %H:%M:%S"),
        monto, status, plataforma,
        random.randint(1,10),
        random.choice(["PagosMX", "Tarjeta Externa", "Efectivo"]),
        random.choice ([0,1])
    ))

cursor.executemany('''
    INSERT INTO DB_Compras (
        id_usuario, fecha_compra, monto_compra, status_compra, plataforma, num_articulos,
        tipo_pago, compra_internacional)
    VALUES( ?, ?, ?, ?, ?, ?, ?, ?)''', compras)
conn.commit()
conn.close()
print(f"{len(compras)} compras insertadas!")