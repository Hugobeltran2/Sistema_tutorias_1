import sqlite3
import os

# Usar ruta absoluta para que funcione desde cualquier lugar
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'tutoria.sqlite')

def init_db():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Crear la tabla exactamente como la solicitaste
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS "usuario" (
        "ID" INTEGER PRIMARY KEY AUTOINCREMENT,
        "TD" TEXT NOT NULL UNIQUE,
        "contraseña" TEXT NOT NULL,
        "nombre" TEXT NOT NULL,
        "apellidos" TEXT NOT NULL,
        "correo" TEXT NOT NULL,
        "tipo" TEXT NOT NULL
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS "tutoria" (
        "clave"	INTEGER PRIMARY KEY AUTOINCREMENT,
        "clave_tutor"	TEXT NOT NULL,
        "clave_tutorado"	TEXT NOT NULL,
        "fecha"	TEXT NOT NULL,
        FOREIGN KEY("clave_tutor") REFERENCES "usuario"("TD"),
        FOREIGN KEY("clave_tutorado") REFERENCES "usuario"("TD")
    );
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS "solicitud_baja" (
        "id" INTEGER PRIMARY KEY AUTOINCREMENT,
        "clave_tutor" TEXT NOT NULL,
        "clave_tutorado" TEXT NOT NULL,
        "motivo" TEXT NOT NULL,
        "estatus" TEXT DEFAULT 'Pendiente',
        "fecha_solicitud" DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY("clave_tutor") REFERENCES "usuario"("TD"),
        FOREIGN KEY("clave_tutorado") REFERENCES "usuario"("TD")
    );
    ''')
    
    
    # Insertar usuarios de prueba si la tabla está vacía
    cursor.execute('SELECT COUNT(*) FROM usuario')
    if cursor.fetchone()[0] == 0:
        usuarios = [
            ('admin01', 'admin123', 'Hugo', 'Beltrán', 'hugo@ejemplo.com', 'Admin'),
            ('tutor01', 'tutor123', 'Juan', 'Pérez', 'juan@ejemplo.com', 'Tutor'),
            ('est01', 'est123', 'Maria', 'García', 'maria@ejemplo.com', 'Tutorado')
        ]
        cursor.executemany('''
            INSERT INTO usuario (TD, contraseña, nombre, apellidos, correo, tipo) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', usuarios)
        
        # Insertar una tutoría de prueba vinculando al tutor con el tutorado
        cursor.execute('''
            INSERT INTO tutoria (clave_tutor, clave_tutorado, fecha) 
            VALUES (?, ?, ?)
        ''', ('tutor01', 'est01', '2026-03-16'))
        
        conn.commit()
        print("Base de datos inicializada con usuarios y tutoría de prueba.")
    
    conn.close()

if __name__ == "__main__":
    init_db()
