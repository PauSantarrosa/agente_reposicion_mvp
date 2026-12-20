from typing import Annotated, TypedDict, List, Dict, Optional, Any
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.base import BaseCheckpointSaver
from src.tools.proveedor_tool import buscar_producto
from src.skill_loader import SkillLoader
from src.llm_client import LLMClient
import sqlite3

class GraphState(TypedDict):
    productos_pendientes: List[str]
    productos_confirmados: List[Dict]
    intentos: int
    cantidad_reformulaciones: int

loader = SkillLoader()
llm = LLMClient()

def get_graph(checkpointer: Optional[BaseCheckpointSaver] = None):
    if checkpointer is None:
        conn = sqlite3.connect("data/checkpoints.db", check_same_thread=False)
        checkpointer = SqliteSaver(conn)
    
    def nodo_busqueda(state: GraphState):
        producto = state['productos_pendientes'][0]
        # Asegurar inicialización de contadores
        intentos = state.get('intentos', 0)
        reformulaciones = state.get('cantidad_reformulaciones', 0)
        
        candidatos = buscar_producto("ProveedorA", producto)
        
        if not candidatos and intentos < 3:
            return {"intentos": intentos + 1, "cantidad_reformulaciones": reformulaciones + 1}
        return {"intentos": 0}

    def nodo_matching(state: GraphState):
        skill = loader.load_skill("product-matching")
        producto = state['productos_pendientes'][0]
        res = llm.call(f"Match: {producto}")
        
        if res.get('codigo_proveedor'):
            return {"productos_confirmados": state.get('productos_confirmados', []) + [res]}
        return {}

    workflow = StateGraph(GraphState)
    workflow.add_node("busqueda", nodo_busqueda)
    workflow.add_node("matching", nodo_matching)

    workflow.set_entry_point("busqueda")
    workflow.add_edge("busqueda", "matching")
    workflow.add_edge("matching", END)

    return workflow.compile(checkpointer=checkpointer)

_conn = sqlite3.connect("data/checkpoints.db", check_same_thread=False)
_checkpointer = SqliteSaver(_conn)
app_graph = get_graph(checkpointer=_checkpointer)
