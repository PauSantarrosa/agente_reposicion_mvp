from fastapi import FastAPI, HTTPException
from src.schemas import ProductoInput, DecisionHumana
from src.graph import app_graph
from langgraph.types import Command

app = FastAPI()

@app.post("/reposicion/iniciar")
async def iniciar_reposicion(data: ProductoInput):
    # Lógica para iniciar el grafo
    thread_config = {"configurable": {"thread_id": "1"}}
    state = app_graph.invoke({"productos_pendientes": data.productos}, thread_config)
    return {"status": "iniciado", "state": state}

@app.get("/reposicion/{thread_id}/estado")
async def obtener_estado(thread_id: str):
    state = app_graph.get_state({"configurable": {"thread_id": thread_id}})
    return {"state": state.values}

@app.post("/reposicion/{thread_id}/validar")
async def validar(thread_id: str, decision: DecisionHumana):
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

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "checkpoints.db"

@app.get("/equivalencias")
async def listar_equivalencias():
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

