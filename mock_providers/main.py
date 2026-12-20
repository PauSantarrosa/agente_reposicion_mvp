from fastapi import FastAPI

app = FastAPI()

@app.get("/proveedor-a/buscar_producto")
async def buscar_a(q: str):
    return [{"id": "A1", "descripcion": "ABROCHADORA MAPED GREEN", "stock": 10}]

@app.get("/proveedor-b/buscar_producto")
async def buscar_b(q: str):
    return [{"id": "B1", "descripcion": "ABROCH. MAPED MINI", "stock": 5}]
