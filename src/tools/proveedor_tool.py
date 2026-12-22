import httpx
from src.config import settings


def buscar_producto(proveedor, query):
    # El servidor mock está en el mismo puerto según el archivo docker-compose o la estructura
    # Normalizamos el nombre del proveedor para la ruta
    # Los endpoints definidos son: /proveedor-a/buscar_producto y /proveedor-b/buscar_producto
    path_map = {
        "ProveedorA": "proveedor-a",
        "ProveedorB": "proveedor-b"
    }
    path = path_map.get(proveedor, "proveedor-a")
    url = f"{settings.PROVEEDOR_API_URL}/{path}/buscar_producto"
    
    try:
        # Usamos timeout para evitar bloquear el grafo
        with httpx.Client(timeout=2.0) as client:
            response = client.get(url, params={"q": query})
            response.raise_for_status()
            data = response.json()
            # Aseguramos que retorne una lista de diccionarios
            return data if isinstance(data, list) else []
    except Exception:
        # En caso de error, retornamos lista vacía para que el flujo continúe/reformule
        return []

def consultar_por_codigo(proveedor, codigo):
    # Placeholder si es necesario en el futuro
    return {"codigo": codigo, "disponibilidad": 10}
