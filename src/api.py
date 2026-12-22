import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException
from langgraph.types import Command
from src.graph import app_graph
from src.schemas import DecisionHumana, ProductoInput

app = FastAPI(
    title="Agente de Reposición de Inventario",
    description="API del agente LangGraph con pausas HITL, consulta de equivalencias en SQLite y mocks de proveedores integrados.",
    version="1.0.0",
)

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "checkpoints.db"


import uuid

@app.post(
    "/reposicion/iniciar",
    summary="Iniciar flujo de reposición",
    tags=["Agente"],
)
async def iniciar_reposicion(data: ProductoInput):
    """Recibe una lista de productos pendientes e inicia el grafo de reposición."""
    thread_id = str(uuid.uuid4())
    thread_config = {"configurable": {"thread_id": thread_id}}
    state = app_graph.invoke({"productos_pendientes": data.productos}, thread_config)
    return {"status": "iniciado", "thread_id": thread_id, "state": state}


@app.get(
    "/reposicion/{thread_id}/estado",
    summary="Consultar estado del hilo",
    tags=["Agente"],
)
async def obtener_estado(thread_id: str):
    """Devuelve el estado actual del grafo para un `thread_id` específico."""
    state = app_graph.get_state({"configurable": {"thread_id": thread_id}})
    return {"state": state.values}


@app.post(
    "/reposicion/{thread_id}/validar",
    summary="Resolver pausa HITL",
    tags=["Agente"],
)
async def validar(thread_id: str, decision: DecisionHumana):
    """Envía la decisión humana (`aprobar`, `modificar` o `rechazar`) y reanuda el grafo si está pausado."""
    config = {"configurable": {"thread_id": thread_id}}
    grafo = app_graph

    # Verificar que el hilo exista y esté pausado
    estado_actual = grafo.get_state(config)
    if not estado_actual.next:
        return {
            "thread_id": thread_id,
            "pausado_en": [],
            "mensaje": "Este thread_id no tiene ningún nodo HITL pendiente.",
            "pedido_aprobado": estado_actual.values.get("pedido_aprobado"),
            "estado_pedido": estado_actual.values.get("estado_pedido"),
        }

    # Actualizar el estado con la decisión humana (y draft_compra si el modelo DecisionHumana lo trae)
    payload = {"decision_humana": decision.accion}
    if decision.datos_modificados is not None:
        payload["draft_compra"] = decision.datos_modificados

    grafo.update_state(config, payload)
    grafo.invoke(None, config)

    nuevo_estado = grafo.get_state(config)
    valores = nuevo_estado.values

    return {
        "thread_id": thread_id,
        "pausado_en": list(nuevo_estado.next),
        "pedido_aprobado": valores.get("pedido_aprobado"),
        "estado_pedido": valores.get("estado_pedido"),
        "draft_compra": valores.get("draft_compra"),
    }


@app.get(
    "/equivalencias",
    summary="Listar equivalencias guardadas",
    tags=["Base de datos"],
)
async def listar_equivalencias():
    """Consulta todas las equivalencias de productos almacenadas en SQLite."""
    if not DB_PATH.exists():
        return {"equivalencias": []}

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("SELECT * FROM equivalencias").fetchall()
        return {"equivalencias": [dict(r) for r in rows]}
    except sqlite3.OperationalError:
        return {"equivalencias": []}
    finally:
        conn.close()


# --- Catálogos y lógica mock de proveedores ---

CATALOGO_PROVEEDOR_A = [
    {"id": "A1", "descripcion": "ABROCHADORA MAPED GREEN", "stock": 10},
]

CATALOGO_PROVEEDOR_B = [
    {"id": "B1", "descripcion": "ABROCH. MAPED MINI", "stock": 5},
]


def buscar_en_catalogo(catalogo: list[dict], q: str) -> list[dict]:
    q_lower = q.lower().strip()
    palabras = [p for p in q_lower.split() if p]
    if not palabras:
        return []
    return [
        item for item in catalogo
        if any(p in item["descripcion"].lower() for p in palabras)
    ]


def buscar_por_id(catalogo: list[dict], producto_id: str) -> dict:
    for item in catalogo:
        if item["id"].lower() == producto_id.lower():
            return item
    raise HTTPException(status_code=404, detail=f"Producto '{producto_id}' no encontrado")


@app.get(
    "/proveedor-a/buscar_producto",
    summary="Buscar en Proveedor A",
    tags=["Proveedores (Mock)"],
)
async def buscar_a(q: str):
    """Filtra productos del catálogo de Proveedor A por coincidencia de texto en la descripción."""
    return buscar_en_catalogo(CATALOGO_PROVEEDOR_A, q)


@app.get(
    "/proveedor-a/producto/{producto_id}",
    summary="Obtener producto por ID (Proveedor A)",
    tags=["Proveedores (Mock)"],
)
async def obtener_por_id_a(producto_id: str):
    """Obtiene un producto específico de Proveedor A usando su ID (404 si no existe)."""
    return buscar_por_id(CATALOGO_PROVEEDOR_A, producto_id)


@app.get(
    "/proveedor-b/buscar_producto",
    summary="Buscar en Proveedor B",
    tags=["Proveedores (Mock)"],
)
async def buscar_b(q: str):
    """Filtra productos del catálogo de Proveedor B por coincidencia de texto en la descripción."""
    return buscar_en_catalogo(CATALOGO_PROVEEDOR_B, q)


@app.get(
    "/proveedor-b/producto/{producto_id}",
    summary="Obtener producto por ID (Proveedor B)",
    tags=["Proveedores (Mock)"],
)
async def obtener_por_id_b(producto_id: str):
    """Obtiene un producto específico de Proveedor B usando su ID (404 si no existe)."""
    return buscar_por_id(CATALOGO_PROVEEDOR_B, producto_id)
