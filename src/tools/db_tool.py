from src.db import SessionLocal, Equivalencia

def consultar_equivalencia(producto, proveedor):
    db = SessionLocal()
    return db.query(Equivalencia).filter_by(producto_bd=producto, proveedor=proveedor).first()

def guardar_equivalencia(producto, proveedor, codigo):
    db = SessionLocal()
    eq = Equivalencia(producto_bd=producto, proveedor=proveedor, codigo_proveedor=codigo)
    db.add(eq)
    db.commit()
