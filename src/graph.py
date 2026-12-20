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
        intentos = state.get('intentos', 0)
        reformulaciones = state.get('cantidad_reformulaciones', 0)

        candidatos = buscar_producto("ProveedorA", producto)

        if not candidatos and intentos < 3:
            return {
                "intentos": intentos + 1,
                "cantidad_reformulaciones": reformulaciones + 1,
            }
        return {"intentos": 0}

    def decidir_post_busqueda(state: GraphState) -> str:
        # Si intentos > 0 significa que no encontró candidatos y aún puede reintentar
        if state.get("intentos", 0) > 0:
            return "reintentar"
        return "matching"

    def nodo_matching(state: GraphState):
        skill = loader.load_skill("product-matching")
        producto = state['productos_pendientes'][0]
        res = llm.call(f"Match: {producto}")

        if res.get('codigo_proveedor'):
            return {"productos_confirmados": state.get('productos_confirmados', []) + [res]}
        return {}

    def decidir_post_matching(state: GraphState) -> str:
        confirmados = state.get("productos_confirmados", [])
        if confirmados and confirmados[-1].get("requiere_validacion_humana"):
            return "validacion_humana"
        return "fin"

    def nodo_validacion_humana(state: GraphState):
        # Punto de pausa HITL: el estado queda guardado en SQLite.
        # Al reanudar (después de aprobar/modificar/rechazar), el flujo termina.
        return {}

    workflow = StateGraph(GraphState)
    workflow.add_node("busqueda", nodo_busqueda)
    workflow.add_node("matching", nodo_matching)
    workflow.add_node("validacion_humana", nodo_validacion_humana)

    workflow.set_entry_point("busqueda")

    # 1. Arista condicional para el ciclo de reformulación
    workflow.add_conditional_edges(
        "busqueda",
        decidir_post_busqueda,
        {
            "reintentar": "busqueda",
            "matching": "matching",
        },
    )

    # 2. Arista condicional para Human-in-the-Loop
    workflow.add_conditional_edges(
        "matching",
        decidir_post_matching,
        {
            "validacion_humana": "validacion_humana",
            "fin": END,
        },
    )

    workflow.add_edge("validacion_humana", END)

    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["validacion_humana"],
    )

_conn = sqlite3.connect("data/checkpoints.db", check_same_thread=False)
_checkpointer = SqliteSaver(_conn)
app_graph = get_graph(checkpointer=_checkpointer)
