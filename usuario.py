from .database import db

class Division(db.Model):
    __tablename__ = 'division'
    clave = db.Column(db.String, primary_key=True)
    nombre = db.Column(db.String, nullable=False)
    domicilio = db.Column(db.String)

    def __repr__(self):
        return f'<Division {self.nombre}>'

class Usuario(db.Model):
    __tablename__ = 'usuario'
    ID = db.Column(db.String, primary_key=True)
    contraseña = db.Column(db.String, nullable=False)
    nombre = db.Column(db.String, nullable=False)
    apellidos = db.Column(db.String, nullable=False)
    correo = db.Column(db.String, nullable=False)
    tipo = db.Column(db.String, nullable=False)
    clave_division = db.Column(db.String, db.ForeignKey('division.clave'))

    division = db.relationship('Division', backref='usuarios')

    def __repr__(self):
        return f'<Usuario {self.nombre} {self.apellidos}>'
