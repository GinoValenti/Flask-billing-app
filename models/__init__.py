
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

bd = SQLAlchemy()

class Usuario(bd.Model):
    __tablename__ = "usuarios"
    id_usuario = bd.Column(bd.Integer, primary_key=True)
    nombre = bd.Column(bd.String(120), nullable=False)
    email = bd.Column(bd.String(120), unique=True, nullable=False)
    password = bd.Column(bd.String(255), nullable=False)  # guardamos hash aquí
    rol = bd.Column(bd.String(50), default="usuario")

    def definir_clave(self, texto):
        self.password = generate_password_hash(texto)

    def validar_clave(self, texto):
        return check_password_hash(self.password, texto)

class Cliente(bd.Model):
    __tablename__ = "clientes"
    id_cliente = bd.Column(bd.Integer, primary_key=True)
    nombre = bd.Column(bd.String(120), nullable=False)
    direccion = bd.Column(bd.String(200))
    telefono = bd.Column(bd.String(50))
    email = bd.Column(bd.String(120))

class Producto(bd.Model):
    __tablename__ = "productos"
    id_producto = bd.Column(bd.Integer, primary_key=True)
    descripcion = bd.Column(bd.String(200), nullable=False)
    precio = bd.Column(bd.Float, nullable=False, default=0.0)
    stock = bd.Column(bd.Integer, nullable=False, default=0)

class Factura(bd.Model):
    __tablename__ = "facturas"
    id_factura = bd.Column(bd.Integer, primary_key=True)
    id_cliente = bd.Column(bd.Integer, bd.ForeignKey("clientes.id_cliente"), nullable=False)
    fecha = bd.Column(bd.DateTime, nullable=False, default=datetime.utcnow)
    total = bd.Column(bd.Float, nullable=False, default=0.0)

    cliente = bd.relationship("Cliente", backref=bd.backref("facturas", lazy=True))

class DetalleFactura(bd.Model):
    __tablename__ = "detalle_factura"
    id_detalle = bd.Column(bd.Integer, primary_key=True)
    id_factura = bd.Column(bd.Integer, bd.ForeignKey("facturas.id_factura"), nullable=False)
    id_producto = bd.Column(bd.Integer, bd.ForeignKey("productos.id_producto"), nullable=False)
    cantidad = bd.Column(bd.Integer, nullable=False, default=1)
    precio_unitario = bd.Column(bd.Float, nullable=False, default=0.0)
    subtotal = bd.Column(bd.Float, nullable=False, default=0.0)

    producto = bd.relationship("Producto")
    factura = bd.relationship("Factura", backref=bd.backref("detalles", lazy=True))
