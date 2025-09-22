
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from config import Config
from models import bd, Usuario, Cliente, Producto, Factura, DetalleFactura
from datetime import datetime

aplicacion = Flask(__name__)
aplicacion.config.from_object(Config)
bd.init_app(aplicacion)

# ---------- Protecciones ----------
@aplicacion.before_request
def requerir_sesion():
    libres = ("vista_acceso", "vista_registro", "static")
    if request.endpoint not in libres and not session.get("uid"):
        flash("Necesitás iniciar sesión para continuar.", "warning")
        return redirect(url_for("vista_acceso"))

@aplicacion.before_request
def cargar_en_contexto():
    identificador = session.get("uid")
    g.usuario_activo = Usuario.query.get(identificador) if identificador else None

# ---------- CLI ----------
@aplicacion.cli.command("inicializar")
def comando_inicializar():
    with aplicacion.app_context():
        bd.create_all()
        print("Estructura creada.")

# ---------- Inicio ----------
@aplicacion.get("/")
def portada():
    if session.get("uid"):
        total_cli = Cliente.query.count()
        total_prod = Producto.query.count()
        total_fac = Factura.query.count()
        suma_total = bd.session.query(bd.func.coalesce(bd.func.sum(Factura.total), 0.0)).scalar()
        return render_template("dashboard.html", titulo="Panel",
                               total_cli=total_cli, total_prod=total_prod,
                               total_fac=total_fac, suma_total=suma_total)
    return redirect(url_for("vista_acceso"))

# ---------- Autenticación ----------
@aplicacion.route("/registro", methods=["GET", "POST"])
def vista_registro():
    if request.method == "POST":
        alias = request.form.get("nombre")
        correo = request.form.get("email")
        clave = request.form.get("password")

        if not alias or not correo or not clave:
            flash("Por favor, completá todos los campos.", "danger")
            return redirect(url_for("vista_registro"))

        if Usuario.query.filter_by(email=correo).first():
            flash("Ese correo ya está en uso.", "warning")
            return redirect(url_for("vista_registro"))

        nuevo = Usuario(nombre=alias, email=correo, rol="usuario")
        nuevo.definir_clave(clave)
        bd.session.add(nuevo)
        bd.session.commit()
        flash("Alta realizada. Iniciá sesión ahora.", "success")
        return redirect(url_for("vista_acceso"))
    return render_template("auth/registro.html", titulo="Registro")

@aplicacion.route("/acceder", methods=["GET", "POST"])
def vista_acceso():
    if request.method == "POST":
        correo_ingresado = request.form.get("email")
        clave_ingresada = request.form.get("password")

        persona = Usuario.query.filter_by(email=correo_ingresado).first()
        if not persona or not persona.validar_clave(clave_ingresada):
            flash("Datos inválidos. Revisá tu correo y contraseña.", "danger")
            return redirect(url_for("vista_acceso"))

        session.clear()
        session["uid"] = persona.id_usuario
        flash(f"¡Bienvenido, {persona.nombre}!", "success")
        return redirect(request.args.get("next") or url_for("portada"))
    return render_template("auth/acceso.html", titulo="Acceso")

@aplicacion.get("/salir")
def cerrar_sesion():
    session.clear()
    flash("Sesión finalizada.", "info")
    return redirect(url_for("vista_acceso"))

# ---------- Clientes ----------
@aplicacion.get("/clientes")
def clientes_tabla():
    listado = Cliente.query.order_by(Cliente.id_cliente.desc()).all()
    return render_template("clientes/listar.html", registros=listado, titulo="Clientes")

@aplicacion.route("/clientes/crear", methods=["GET","POST"])
def clientes_alta():
    if request.method == "POST":
        nombre_cli = request.form.get("nombre")
        if not nombre_cli:
            flash("El nombre del cliente es obligatorio.", "danger")
            return redirect(url_for("clientes_alta"))
        fila = Cliente(
            nombre=nombre_cli,
            direccion=request.form.get("direccion"),
            telefono=request.form.get("telefono"),
            email=request.form.get("email"),
        )
        bd.session.add(fila)
        bd.session.commit()
        flash("Cliente guardado correctamente.", "success")
        return redirect(url_for("clientes_tabla"))
    return render_template("clientes/crear.html", titulo="Alta de Cliente")

@aplicacion.route("/clientes/<int:pk>/editar", methods=["GET","POST"])
def clientes_editar(pk):
    fila = Cliente.query.get_or_404(pk)
    if request.method == "POST":
        fila.nombre = request.form.get("nombre")
        fila.direccion = request.form.get("direccion")
        fila.telefono = request.form.get("telefono")
        fila.email = request.form.get("email")
        bd.session.commit()
        flash("Cambios aplicados al cliente.", "success")
        return redirect(url_for("clientes_tabla"))
    return render_template("clientes/editar.html", cliente=fila, titulo="Editar Cliente")

@aplicacion.post("/clientes/<int:pk>/eliminar")
def clientes_eliminar(pk):
    fila = Cliente.query.get_or_404(pk)
    bd.session.delete(fila)
    try:
        bd.session.commit()
        flash("Cliente eliminado.", "info")
    except Exception:
        bd.session.rollback()
        flash("No se pudo eliminar. Verificá si tiene facturas.", "warning")
    return redirect(url_for("clientes_tabla"))

# ---------- Productos ----------
@aplicacion.get("/productos")
def productos_tabla():
    listado = Producto.query.order_by(Producto.id_producto.desc()).all()
    return render_template("productos/listar.html", registros=listado, titulo="Productos")

@aplicacion.route("/productos/crear", methods=["GET","POST"])
def productos_alta():
    if request.method == "POST":
        texto = request.form.get("descripcion")
        precio_val = request.form.get("precio", type=float)
        if not texto or precio_val is None:
            flash("Descripción y precio son requeridos.", "danger")
            return redirect(url_for("productos_alta"))
        fila = Producto(
            descripcion=texto,
            precio=precio_val,
            stock=request.form.get("stock", type=int) or 0
        )
        bd.session.add(fila)
        bd.session.commit()
        flash("Producto cargado.", "success")
        return redirect(url_for("productos_tabla"))
    return render_template("productos/crear.html", titulo="Alta de Producto")

@aplicacion.route("/productos/<int:pk>/editar", methods=["GET","POST"])
def productos_editar(pk):
    fila = Producto.query.get_or_404(pk)
    if request.method == "POST":
        fila.descripcion = request.form.get("descripcion")
        fila.precio = request.form.get("precio", type=float)
        fila.stock = request.form.get("stock", type=int) or 0
        bd.session.commit()
        flash("Producto actualizado.", "success")
        return redirect(url_for("productos_tabla"))
    return render_template("productos/editar.html", producto=fila, titulo="Editar Producto")

@aplicacion.post("/productos/<int:pk>/eliminar")
def productos_eliminar(pk):
    fila = Producto.query.get_or_404(pk)
    bd.session.delete(fila)
    bd.session.commit()
    flash("Producto eliminado.", "info")
    return redirect(url_for("productos_tabla"))

# ---------- Facturas ----------
@aplicacion.get("/facturas")
def facturas_tabla():
    listado = Factura.query.order_by(Factura.id_factura.desc()).all()
    return render_template("facturas/listar.html", registros=listado, titulo="Facturas")

@aplicacion.route("/facturas/crear", methods=["GET","POST"])
def facturas_crear():
    if request.method == "POST":
        pk_cliente = request.form.get("id_cliente", type=int)
        ids = request.form.getlist("id_producto")
        cantidades = request.form.getlist("cantidad")

        if not pk_cliente or not ids:
            flash("Elegí un cliente y por lo menos un producto.", "danger")
            return redirect(url_for("facturas_crear"))

        nueva = Factura(id_cliente=pk_cliente, total=0.0)
        bd.session.add(nueva)
        bd.session.flush()

        acumulado = 0.0
        for i, idp in enumerate(ids):
            if not idp:
                continue
            art = Producto.query.get(int(idp))
            cant = int(cantidades[i] or 1)
            if not art or cant <= 0:
                continue
            if art.stock < cant:
                bd.session.rollback()
                flash(f"Stock insuficiente para {art.descripcion}.", "warning")
                return redirect(url_for("facturas_crear"))

            art.stock -= cant
            reng = DetalleFactura(
                id_factura=nueva.id_factura,
                id_producto=art.id_producto,
                cantidad=cant,
                precio_unitario=art.precio,
                subtotal=round(art.precio * cant, 2)
            )
            bd.session.add(reng)
            acumulado += reng.subtotal

        nueva.total = round(acumulado, 2)
        bd.session.commit()
        flash("Factura generada correctamente.", "success")
        return redirect(url_for("facturas_tabla"))

    clientes = Cliente.query.all()
    productos = Producto.query.all()
    return render_template("facturas/crear.html", clientes=clientes, productos=productos, titulo="Nueva Factura")

@aplicacion.context_processor
def extras():
    return {"anio": datetime.utcnow().year}

if __name__ == "__main__":
    with aplicacion.app_context():
        bd.create_all()
    aplicacion.run(debug=True)
