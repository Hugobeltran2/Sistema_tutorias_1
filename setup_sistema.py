import os
from flask import Flask
from model.database import db
from model.usuario import Usuario
from model.tutoria import Tutoria, SolicitudBaja

app = Flask(__name__)
db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'sistema.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

def init_db():
    with app.app_context():
        # Borrar y crear de nuevo para asegurar limpieza
        if os.path.exists(db_path):
            os.remove(db_path)
        
        db.create_all()
        
        # Crear Usuarios de Prueba
        usuarios = [
            Usuario(ID='admin01', contraseña='123', nombre='Hugo', apellidos='Admin', correo='admin@ujat.mx', tipo='Admin'),
            Usuario(ID='tutor01', contraseña='123', nombre='Dr. Juan', apellidos='Pérez', correo='juan@tutor.mx', tipo='Tutor'),
            Usuario(ID='est01', contraseña='123', nombre='Maria', apellidos='García', correo='maria@est.mx', tipo='Tutorado'),
            Usuario(ID='est02', contraseña='123', nombre='Luis', apellidos='Rodríguez', correo='luis@est.mx', tipo='Tutorado')
        ]
        
        for u in usuarios:
            db.session.add(u)
        
        # Crear una tutoría inicial (Maria tiene a Juan como tutor)
        tutoria_inicial = Tutoria(clave_tutor='tutor01', clave_tutorado='est01', fecha='2026-04-14')
        db.session.add(tutoria_inicial)
        
        db.session.commit()
        print(f"Base de datos creada en: {db_path}")
        print("Cuentas creadas (Contraseña: 123): admin01, tutor01, est01, est02")

if __name__ == '__main__':
    init_db()
