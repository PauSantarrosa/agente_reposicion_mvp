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
    # Reanudar con Command(resume=...)
    return {"status": "procesado"}

@app.get("/equivalencias")
async def listar_equivalencias():
    return {"equivalencias": []}
