from .database import db
from .usuario import Usuario # Import the Usuario model for foreign key relationship

class Tutoria(db.Model):
    __tablename__ = 'tutoria'
    clave = db.Column(db.Integer, primary_key=True, autoincrement=True)
    clave_tutor = db.Column(db.String, db.ForeignKey('usuario.ID'), nullable=False)
    # Un tutorado solo puede tener una tutoría activa a la vez
    clave_tutorado = db.Column(db.String, db.ForeignKey('usuario.ID'), nullable=False, unique=True)
    fecha = db.Column(db.String, nullable=False)

    # Define relationships to the Usuario model
    tutor = db.relationship('Usuario', foreign_keys=[clave_tutor], backref='tutorias_impartidas')
    tutorado = db.relationship('Usuario', foreign_keys=[clave_tutorado], backref='tutorias_recibidas')

    def __repr__(self):
        return f'<Tutoria {self.clave} - {self.fecha}>'

class SolicitudBaja(db.Model):
    __tablename__ = 'solicitud_baja'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    clave_tutor = db.Column(db.String, db.ForeignKey('usuario.ID'), nullable=False)
    clave_tutorado = db.Column(db.String, db.ForeignKey('usuario.ID'), nullable=False)
    motivo = db.Column(db.Text, nullable=False)
    estatus = db.Column(db.String, default='Pendiente') # Pendiente, Aprobada, Rechazada
    solicitante = db.Column(db.String, nullable=False) # 'Tutor' o 'Tutorado'
    fecha_solicitud = db.Column(db.DateTime, default=db.func.now())

    # Define relationships
    tutor = db.relationship('Usuario', foreign_keys=[clave_tutor], backref='solicitudes_relacionadas_tutor')
    tutorado = db.relationship('Usuario', foreign_keys=[clave_tutorado], backref='solicitudes_relacionadas_tutorado')

    def __repr__(self):
        return f'<SolicitudBaja {self.id} - {self.estatus} by {self.solicitante}>'

class Cita(db.Model):
    __tablename__ = 'gestion_citas'
    Id_cita = db.Column(db.Integer, primary_key=True, autoincrement=True)
    clave_tutor = db.Column(db.String, db.ForeignKey('usuario.ID'), nullable=False)
    clave_tutorado = db.Column(db.String, db.ForeignKey('usuario.ID'), nullable=False)
    fecha_cita = db.Column(db.String, nullable=False)
    estado = db.Column(db.String, nullable=False) # Programada, Cancelada, Completada, No asistió, Confirmada
    ubicacion = db.Column(db.String, nullable=False)
    motivo_cita = db.Column(db.Text, nullable=False)
    confirmacion_tutorado = db.Column(db.Boolean, default=False)
    motivo_rechazo = db.Column(db.Text) # Razón si no puede asistir
    resumen_sesion = db.Column(db.Text) # Lo que se vio en la cita

    # Relaciones
    tutor = db.relationship('Usuario', foreign_keys=[clave_tutor], backref='citas_tutor')
    tutorado = db.relationship('Usuario', foreign_keys=[clave_tutorado], backref='citas_tutorado')

    def __repr__(self):
        return f'<Cita {self.Id_cita} - {self.fecha_cita} - {self.estado}>'
