from flask import Flask, render_template, session, redirect, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_babel import Babel
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sueños2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sueños.db'
app.config['LANGUAGES'] = ['es','en']

db = SQLAlchemy(app)

def get_locale():
    return session.get('lang','es')

babel = Babel(app, locale_selector=get_locale)

# CONFIGURACIÓN DE ROLES
ADMIN_CORREO = "irene@suenossports.com"
EDITORAS = ["ariana@suenossports.com", "veronica@suenossports.com", "maleni@suenossports.com"]

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    rol = db.Column(db.String(20), default='Usuario')
    deportes = db.Column(db.String(200), default='')

def get_locale():
    return session.get('lang','es')

babel = Babel(app, locale_selector=get_locale)

def es_admin(): return session.get('correo') == ADMIN_CORREO
def es_equipo(): return session.get('correo') in [ADMIN_CORREO] + EDITORAS

def solo_equipo(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        if 'correo' not in session: return redirect('/login')
        if not es_equipo():
            flash("Acceso denegado - Solo equipo autorizado")
            return redirect('/suenos')
        return f(*args, **kwargs)
    return decorada

def solo_admin(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        if 'correo' not in session: return redirect('/login')
        if not es_admin(): return "Solo Irene", 403
        return f(*args, **kwargs)
    return decorada

# RUTAS GENERALES
@app.route('/lang/<lang>')
def set_lang(lang):
    session['lang']=lang
    return redirect(request.referrer or '/')
@app.route('/')
def index(): return render_template('bienvenida.html')
@app.route('/suenos')
def suenos(): return render_template('suenos.html')
@app.route('/deporte/<nombre>')
def deporte(nombre): return render_template('deportes_detalle.html', nombre=nombre)
@app.route('/horarios')
def horarios(): return render_template('horarios.html')
@app.route('/eventos')
def eventos(): return render_template('eventos.html')
@app.route('/evento/<int:id>')
def evento_detalle(id): return render_template('evento_detalle.html', evento_id=id)

@app.route('/register', methods=['GET','POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        email = request.form.get('email')
        password = request.form.get('password')
        if Usuario.query.filter_by(email=email).first():
            flash("Ese correo ya está registrado")
            return redirect('/registro')
        nuevo = Usuario(nombre=nombre, email=email, password=password, rol="Usuario", deportes="Sin asignar")
        db.session.add(nuevo)
        db.session.commit()
        flash("Cuenta creada, ahora inicia sesión")
        return redirect('/login')
    return render_template('registro.html')

# LOGIN
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        correo = request.form.get('correo')
        contrasena = request.form.get('contrasena')
        user = Usuario.query.filter_by(email=correo, password=contrasena).first()
        if user:
            session['correo'] = user.email
            session['nombre'] = user.nombre
            session['rol'] = user.rol
            if es_equipo(): return redirect('/admin')
            return redirect('/suenos')
        else:
            flash("Correo o contraseña incorrectos")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ADMIN - RUTAS PROTEGIDAS
@app.route('/admin')
@solo_equipo
def admin():
    usuarios = Usuario.query.all()
    return render_template('admin.html', usuarios=usuarios, admin_email=ADMIN_CORREO, mi_correo=session.get('correo'))

@app.route('/admin/editar/<int:id>', methods=['GET','POST'])
@solo_equipo
def editar_deportes(id):
    user = Usuario.query.get_or_404(id)
    if request.method == 'POST':
        user.deportes = request.form['deportes']
        db.session.commit()
        return redirect('/admin')
    return render_template('editar_deportes.html', user=user)

@app.route('/admin/agregar', methods=['POST'])
@solo_admin
def agregar_usuario():
    nuevo = Usuario(nombre=request.form['nombre'], email=request.form['email'], deportes=request.form['deportes'], password="1234", rol="Usuario")
    db.session.add(nuevo)
    db.session.commit()
    return redirect('/admin')

@app.route('/admin/eliminar/<int:id>')
@solo_admin
def eliminar_usuario(id):
    user = Usuario.query.get_or_404(id)
    if user.email == ADMIN_CORREO: return "No puedes eliminar a Irene"
    db.session.delete(user)
    db.session.commit()
    return redirect('/admin')

# CREAR BD
with app.app_context():
    db.create_all()
    iniciales = [
        {"nombre": "Irene", "email": "irene@suenossports.com", "rol": "Admin", "deportes": "Todos", "password": "irene2010"},
        {"nombre": "Ariana", "email": "ariana@suenossports.com", "rol": "Editora", "deportes": "Vóley, Tenis", "password": "ari123"},
        {"nombre": "Veronica", "email": "veronica@suenossports.com", "rol": "Editora", "deportes": "Fútbol, Natación", "password": "vero456"},
        {"nombre": "Maleni", "email": "maleni@suenossports.com", "rol": "Editora", "deportes": "Básquet, Tenis", "password": "1234"},
    ]
    for u in iniciales:
        if not Usuario.query.filter_by(email=u["email"]).first():
            db.session.add(Usuario(**u))
    db.session.commit()

if __name__=='__main__':
    app.run(debug=True)