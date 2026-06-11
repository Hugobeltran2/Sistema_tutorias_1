import os
from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from model.database import db
from model.usuario import Usuario, Division
from model.tutoria import Tutoria, SolicitudBaja, Cita

app = Flask(__name__)
app.secret_key = 'super_secret_key'

# DATABASE CONFIGURATION - Usando tutorias.sqlite de la raíz
db_path = os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), 'tutorias.sqlite')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    "connect_args": {
        "timeout": 30,
        "check_same_thread": False
    }
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

@app.teardown_appcontext
def shutdown_session(exception=None):
    db.session.remove()

# Login route
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id_input = request.form.get('usuario')
        password = request.form.get('contraseña')

        user = Usuario.query.filter_by(ID=user_id_input, contraseña=password).first()

        if user:
            session['user_id'] = user.ID
            session['user_name'] = user.nombre
            session['user_type'] = user.tipo
            
            tipo_normalizado = user.tipo.capitalize()
            
            if tipo_normalizado == 'Admin':
                return redirect(url_for('admin_dashboard'))
            elif tipo_normalizado == 'Tutor':
                return redirect(url_for('tutor_dashboard'))
            elif tipo_normalizado == 'Tutorado':
                return redirect(url_for('tutorado_dashboard'))
        else:
            flash('Usuario o contraseña incorrectos.')
            
    return render_template('login.html')

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Admin':
        return redirect(url_for('login'))
    
    tutores = Usuario.query.filter_by(tipo='Tutor').all()
    tutorados = Usuario.query.filter_by(tipo='Tutorado').all()
    divisions = Division.query.all()
    # Obtener todas las solicitudes para mostrar historial, ordenadas por fecha descendente
    solicitudes = SolicitudBaja.query.order_by(SolicitudBaja.fecha_solicitud.desc()).all()
    
    tutorias_activas = Tutoria.query.all()
    # Diccionario para mapeo rápido de tutorado_id -> tutor_id
    mapa_tutorias = {t.clave_tutorado: t.clave_tutor for t in tutorias_activas}
    asignados_ids = list(mapa_tutorias.keys())

    # Obtener todas las citas para que el admin vea reportes
    todas_las_citas = Cita.query.order_by(Cita.fecha_cita.desc()).all()
    
    return render_template('admin.html', 
                         tutores=tutores, 
                         tutorados=tutorados, 
                         solicitudes=solicitudes,
                         asignados_ids=asignados_ids,
                         mapa_tutorias=mapa_tutorias,
                         divisions=divisions,
                         todas_las_citas=todas_las_citas)

@app.route('/admin/registrar_usuario', methods=['POST'])
def registrar_usuario():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Admin':
        return redirect(url_for('login'))
    
    user_id = request.form.get('id')
    nombre = request.form.get('nombre')
    apellidos = request.form.get('apellidos')
    correo = request.form.get('correo')
    password = request.form.get('contraseña')
    tipo = request.form.get('tipo')
    clave_division = request.form.get('clave_division')
    
    if not all([user_id, nombre, apellidos, correo, password, tipo, clave_division]):
        flash('Todos los campos son obligatorios.', 'warning')
        return redirect(url_for('admin_dashboard'))
    
    # Verificar si ya existe
    if Usuario.query.get(user_id):
        flash(f'El usuario con ID {user_id} ya existe.', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    nuevo_usuario = Usuario(
        ID=user_id,
        nombre=nombre,
        apellidos=apellidos,
        correo=correo,
        contraseña=password,
        tipo=tipo,
        clave_division=clave_division
    )
    
    try:
        db.session.add(nuevo_usuario)
        db.session.commit()
        flash(f'{tipo} registrado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al registrar usuario: {str(e)}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/asignar_tutor', methods=['POST'])
def asignar_tutor():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Admin':
        return redirect(url_for('login'))
    
    tutorado_id = request.form.get('tutorado_id')
    tutor_id = request.form.get('tutor_id')
    
    if not tutorado_id or not tutor_id:
        flash('Debe seleccionar tutorado y tutor.', 'warning')
        return redirect(url_for('admin_dashboard'))
    
    # Validar que pertenezcan a la misma división
    tutorado = Usuario.query.get(tutorado_id)
    tutor = Usuario.query.get(tutor_id)

    if not tutorado or not tutor:
        flash('Usuario no encontrado.', 'danger')
        return redirect(url_for('admin_dashboard'))

    if tutorado.clave_division != tutor.clave_division:
        flash(f'Error: El tutor {tutor.nombre} ({tutor.clave_division}) y el tutorado {tutorado.nombre} ({tutorado.clave_division}) deben pertenecer a la misma división.', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    try:
        # Actualizar o Crear relación
        existente = Tutoria.query.filter_by(clave_tutorado=tutorado_id).first()
        if existente:
            existente.clave_tutor = tutor_id
            existente.fecha = datetime.now().strftime('%Y-%m-%d')
        else:
            nueva_tutoria = Tutoria(
                clave_tutor=tutor_id,
                clave_tutorado=tutorado_id,
                fecha=datetime.now().strftime('%Y-%m-%d')
            )
            db.session.add(nueva_tutoria)
        
        # Si había una solicitud pendiente para este tutorado, la marcamos como aprobada automáticamente
        solicitudes_pendientes = SolicitudBaja.query.filter_by(clave_tutorado=tutorado_id, estatus='Pendiente').all()
        for sol in solicitudes_pendientes:
            sol.estatus = 'Aprobada'

        db.session.commit()
        flash('Asignación realizada correctamente y solicitudes relacionadas cerradas.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al guardar en base: {str(e)}', 'danger')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/solicitar_baja', methods=['POST'])
def solicitar_baja():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_type = session.get('user_type', '').capitalize()
    user_id = session.get('user_id')
    
    tutorado_id = request.form.get('tutorado_id')
    motivo = request.form.get('motivo')
    
    if not tutorado_id or not motivo:
        flash('Datos incompletos para la solicitud.', 'warning')
        return redirect(url_for('tutor_dashboard' if user_type == 'Tutor' else 'tutorado_dashboard'))
    
    # Buscar tutoría actual para obtener el tutor_id si el solicitante es el tutorado
    tutoria = Tutoria.query.filter_by(clave_tutorado=tutorado_id).first()
    if not tutoria:
        flash('No existe una tutoría activa para este tutorado.', 'danger')
        return redirect(url_for('tutor_dashboard' if user_type == 'Tutor' else 'tutorado_dashboard'))
    
    tutor_id = tutoria.clave_tutor
    
    # Crear la solicitud
    nueva_solicitud = SolicitudBaja(
        clave_tutor=tutor_id,
        clave_tutorado=tutorado_id,
        motivo=motivo,
        solicitante=user_type,
        estatus='Pendiente'
    )
    
    try:
        db.session.add(nueva_solicitud)
        db.session.commit()
        flash('Solicitud de cambio enviada al Administrador.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al enviar solicitud: {str(e)}', 'danger')
        
    return redirect(url_for('tutor_dashboard' if user_type == 'Tutor' else 'tutorado_dashboard'))

@app.route('/admin/autorizar_baja/<int:solicitud_id>/<string:accion>')
def autorizar_baja(solicitud_id, accion):
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Admin':
        return redirect(url_for('login'))
    
    solicitud = SolicitudBaja.query.get_or_404(solicitud_id)
    
    try:
        if accion == 'aprobar':
            solicitud.estatus = 'Aprobada'
            # Eliminar la tutoría actual para que el tutorado quede libre para una nueva asignación
            tutoria = Tutoria.query.filter_by(clave_tutorado=solicitud.clave_tutorado).first()
            if tutoria:
                db.session.delete(tutoria)
            flash('Solicitud aprobada. El tutorado ahora no tiene tutor asignado.', 'success')
        elif accion == 'rechazar':
            solicitud.estatus = 'Rechazada'
            flash('Solicitud rechazada.', 'info')
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'Error al procesar solicitud: {str(e)}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/tutor')
def tutor_dashboard():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutor':
        return redirect(url_for('login'))
    
    tutor_id = session.get('user_id')
    # BUSCAMOS TODAS LAS TUTORÍAS PARA ESTE TUTOR
    tutorias = Tutoria.query.filter_by(clave_tutor=tutor_id).all()
    solicitudes = SolicitudBaja.query.filter_by(clave_tutor=tutor_id).order_by(SolicitudBaja.fecha_solicitud.desc()).all()
    
    return render_template('tutor.html', tutorias=tutorias, solicitudes=solicitudes)

@app.route('/tutorado')
def tutorado_dashboard():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutorado':
        return redirect(url_for('login'))
    
    student_id = session.get('user_id')
    # BUSCAMOS LA TUTORÍA PARA ESTE ESTUDIANTE
    tutoria = Tutoria.query.filter_by(clave_tutorado=student_id).first()
    solicitudes = SolicitudBaja.query.filter_by(clave_tutorado=student_id).order_by(SolicitudBaja.fecha_solicitud.desc()).all()
    
    # BUSCAMOS LAS CITAS PARA ESTE ESTUDIANTE
    citas = Cita.query.filter_by(clave_tutorado=student_id).order_by(Cita.fecha_cita.desc()).all()
    
    return render_template('tutorado.html', tutoria=tutoria, solicitudes=solicitudes, citas=citas)

@app.route('/tutor/gestionar_sesiones')
def gestionar_sesiones():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutor':
        return redirect(url_for('login'))
    
    tutor_id = session.get('user_id')
    tutorias = Tutoria.query.filter_by(clave_tutor=tutor_id).all()
    citas = Cita.query.filter_by(clave_tutor=tutor_id).all()
    
    # Contar citas por estado
    resumen = {
        'total': len(citas),
        'programadas': len([c for c in citas if c.estado == 'Programada']),
        'completadas': len([c for c in citas if c.estado == 'Completada']),
        'canceladas': len([c for c in citas if c.estado == 'Cancelada']),
        'no_asistio': len([c for c in citas if c.estado == 'No asistió'])
    }
    
    return render_template('tutor_sesiones.html', tutorias=tutorias, citas=citas, resumen=resumen)

@app.route('/tutor/agendar_sesion', methods=['POST'])
def agendar_sesion():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutor':
        return redirect(url_for('login'))
    
    tutor_id = session.get('user_id')
    tutorado_id = request.form.get('tutorado_id')
    fecha = request.form.get('fecha')
    ubicacion = request.form.get('ubicacion')
    motivo = request.form.get('motivo')
    
    if not all([tutorado_id, fecha, ubicacion, motivo]):
        flash('Todos los campos son obligatorios para agendar la sesión.', 'warning')
        return redirect(url_for('gestionar_sesiones'))
    
    nueva_cita = Cita(
        clave_tutor=tutor_id,
        clave_tutorado=tutorado_id,
        fecha_cita=fecha,
        estado='Programada',
        ubicacion=ubicacion,
        motivo_cita=motivo
    )
    
    try:
        db.session.add(nueva_cita)
        db.session.commit()
        flash('Sesión agendada correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al agendar sesión: {str(e)}', 'danger')
        
    return redirect(url_for('gestionar_sesiones'))

@app.route('/tutor/actualizar_cita_estado', methods=['POST'])
def actualizar_cita_estado():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutor':
        return redirect(url_for('login'))
    
    cita_id = request.form.get('cita_id')
    nuevo_estado = request.form.get('estado')
    
    cita = Cita.query.get(cita_id)
    if cita and cita.clave_tutor == session.get('user_id'):
        cita.estado = nuevo_estado
        try:
            db.session.commit()
            flash(f'Estado de la cita actualizado a {nuevo_estado}.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar estado: {str(e)}', 'danger')
    
    return redirect(url_for('gestionar_sesiones'))

@app.route('/tutor/reagendar_cita', methods=['POST'])
def reagendar_cita():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutor':
        return redirect(url_for('login'))
    
    cita_id = request.form.get('cita_id')
    nueva_fecha = request.form.get('fecha')
    nueva_ubicacion = request.form.get('ubicacion')
    
    cita = Cita.query.get(cita_id)
    if cita and cita.clave_tutor == session.get('user_id'):
        cita.fecha_cita = nueva_fecha
        cita.ubicacion = nueva_ubicacion
        cita.estado = 'Programada' # Al reagendar vuelve a estar programada
        try:
            db.session.commit()
            flash('Cita reagendada correctamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al reagendar cita: {str(e)}', 'danger')
            
    return redirect(url_for('gestionar_sesiones'))

@app.route('/admin/eliminar_usuario/<string:user_id>', methods=['POST'])
def eliminar_usuario(user_id):
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Admin':
        return redirect(url_for('login'))
    
    usuario = Usuario.query.get_or_404(user_id)
    
    try:
        # Eliminar registros relacionados antes de eliminar al usuario
        # 1. Tutorías
        Tutoria.query.filter((Tutoria.clave_tutor == user_id) | (Tutoria.clave_tutorado == user_id)).delete()
        # 2. Solicitudes de baja
        SolicitudBaja.query.filter((SolicitudBaja.clave_tutor == user_id) | (SolicitudBaja.clave_tutorado == user_id)).delete()
        # 3. Citas
        Cita.query.filter((Cita.clave_tutor == user_id) | (Cita.clave_tutorado == user_id)).delete()
        
        db.session.delete(usuario)
        db.session.commit()
        flash(f'Usuario {user_id} eliminado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar usuario: {str(e)}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/tutorado/confirmar_cita', methods=['POST'])
def confirmar_cita():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutorado':
        return redirect(url_for('login'))
    
    cita_id = request.form.get('cita_id')
    accion = request.form.get('accion') # 'confirmar' o 'rechazar'
    motivo = request.form.get('motivo_rechazo', '')
    
    cita = Cita.query.get(cita_id)
    if cita and cita.clave_tutorado == session.get('user_id'):
        if accion == 'confirmar':
            cita.confirmacion_tutorado = True
            cita.estado = 'Confirmada'
            flash('Cita confirmada correctamente.', 'success')
        elif accion == 'rechazar':
            cita.confirmacion_tutorado = False
            cita.estado = 'Cancelada'
            cita.motivo_rechazo = motivo
            flash('Cita cancelada con éxito.', 'info')
            
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'Error al procesar confirmación: {str(e)}', 'danger')
            
    return redirect(url_for('tutorado_dashboard'))

@app.route('/tutor/guardar_resumen', methods=['POST'])
def guardar_resumen():
    if 'user_id' not in session or session.get('user_type', '').capitalize() != 'Tutor':
        return redirect(url_for('login'))
    
    cita_id = request.form.get('cita_id')
    resumen = request.form.get('resumen_sesion')
    
    cita = Cita.query.get(cita_id)
    if cita and cita.clave_tutor == session.get('user_id'):
        cita.resumen_sesion = resumen
        try:
            db.session.commit()
            flash('Resumen de sesión guardado correctamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al guardar resumen: {str(e)}', 'danger')
            
    return redirect(url_for('gestionar_sesiones'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
