
import sqlite3
import os

db_path = "data/piratas.db"

def migrate():
    if not os.path.exists(db_path):
        print(f"Base de datos no encontrada en {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Columnas a añadir a la tabla 'users'
    new_columns = [
        ("nick", "TEXT DEFAULT '¿?'"),
        ("rank", "TEXT DEFAULT 'user'"),
        ("membership", "TEXT DEFAULT 'free user'"),
        ("antispam_limit", "INTEGER DEFAULT 60"),
        ("referral_count", "INTEGER DEFAULT 0")
    ]

    for col_name, col_def in new_columns:
        try:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
            print(f"Columna '{col_name}' añadida con éxito.")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e).lower():
                print(f"La columna '{col_name}' ya existe.")
            else:
                print(f"Error al añadir '{col_name}': {e}")

    conn.commit()
    conn.close()
    print("Migración completada.")

if __name__ == "__main__":
    migrate()
