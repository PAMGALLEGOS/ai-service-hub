"""Valida la conexión a la base de datos con la misma ruta que usa el backend.

Lee la URI de la variable de entorno ASH_DB_CHECK (nunca de argumentos ni de archivos),
aplica la misma conversión de esquema que src/db/session.py y prueba la conexión
a través del Transaction pooler (sin prepared statements). No imprime credenciales.
"""
import os
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

raw = os.environ.get("ASH_DB_CHECK", "")
if not raw:
    print("ERROR: falta ASH_DB_CHECK")
    sys.exit(2)

url = raw
for prefix in ("postgres://", "postgresql://"):
    if url.startswith(prefix):
        url = url.replace(prefix, "postgresql+psycopg://", 1)
        break

parsed = make_url(url)
print(f"  Usuario: {parsed.username} | Host: {parsed.host} | Puerto: {parsed.port} | BD: {parsed.database}")
print(f"  Contraseña decodificada: {len(parsed.password or '')} caracteres (no se muestra)")

secret = parsed.password or ""
try:
    engine = create_engine(url, connect_args={"prepare_threshold": None, "connect_timeout": 15})
    with engine.connect() as conn:
        user = conn.execute(text("select current_user")).scalar()
        can_create = conn.execute(text("select has_schema_privilege(current_user, 'public', 'CREATE')")).scalar()
        version = conn.execute(text("show server_version")).scalar()
    print(f"  OK: conectado como '{user}', PostgreSQL {version}, puede crear tablas en public: {can_create}")
    sys.exit(0 if can_create else 3)
except Exception as exc:  # noqa: BLE001 - se informa el motivo sin credenciales
    msg = str(exc).split("\n")[0]
    if secret:
        msg = msg.replace(secret, "***")
    print(f"  ERROR de conexión: {type(exc).__name__}: {msg}")
    sys.exit(1)
