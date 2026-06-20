# -*- coding: utf-8 -*-
import os
import sqlite3
from pathlib import Path

# Ruta relativa al proyecto (sin rutas absolutas con el nombre de usuario)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("DB_PATH", str(PROJECT_ROOT / "data" / "bugs_prediction.db"))

# Asegura que el directorio de datos exista
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS DB_errores (
               id_error INTEGER PRIMARY KEY,
               id_usuario TEXT NOT NULL,
               id_compra INTEGER NOT NULL,
               id_sesion TEXT NOT NULL,
               fecha_hora DATETIME NOT NULL,
               plataforma TEXT NOT NULL,
               modelo_celular TEXT,
               version_app TEXT,
               codigo_error TEXT,
               tipo_pago_error TEXT,
               monto_en_error REAL,
               compra_internacional INTEGER,
               resuelto_en_sesion INTEGER,
               descripcion_error TEXT
               )
               """)

cursor.execute("""
CREATE TABLE IF NOT EXISTS DB_Contacto_CX (
               id_ticket TEXT PRIMARY KEY,
               id_usuario TEXT NOT NULL,
               id_compra INTEGER NOT NULL,
               user_type TEXT,
               premium_user INTEGER,
               region TEXT,
               fecha_contact DATE NOT NULL,
               canal_contacto TEXT,
               motivo_contacto TEXT,
               first_contact_res INTEGER,
               recontacto INTEGER,
               num_recontactos INTEGER,
               tiempo_inicio DATETIME,
               tiempo_fin DATETIME,
               costo_interacción REAL,
               id_agente TEXT,
               survey_feedback TEXT,
               csat INTEGER
               )
               """)

cursor.execute("""
CREATE TABLE IF NOT EXISTS DB_Compras (
               id_compra INTEGER PRIMARY KEY,
               id_usuario TEXT NOT NULL,
               fecha_compra DATETIME NOT NULL,
               monto_compra REAL NOT NULL,
               status_compra TEXT NOT NULL,
               plataforma TEXT NOT NULL,
               num_articulos INTEGER,
               tipo_pago TEXT,
               compra_internacional INTEGER
               )
               """)

conn.commit()
conn.close()
print(f"Tablas creadas en {DB_PATH}")
