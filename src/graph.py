from typing import Annotated, TypedDict, List, Dict, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.base import BaseCheckpointSaver
from src.schemas import EstadoAgente, ResultadoMatching
from src.tools.db_tool import consultar_equivalencia, guardar_equivalencia
from src.tools.proveedor_tool import buscar_producto
from src.skill_loader import SkillLoader
from src.llm_client import LLMClient
import sqlite3

# Definimos el estado del grafo
class GraphState(TypedDict):
    productos_pendientes: List[str]
    productos_confirmados: List[Dict]
    current_product: str
    trazas: List[Dict]
    tokens_usados: int

# Inicialización
loader = SkillLoader()
llm = LLMClient()

def get_graph(checkpointer: Optional[BaseCheckpointSaver] = None):
    # Si no se pasa un checkpointer, usamos SqliteSaver por defecto
    if checkpointer is None:
        conn = sqlite3.connect("agente_reposicion_mvp/data/checkpoints.db", check_same_thread=False)
        checkpointer = SqliteSaver(conn)
    
    def nodo_validar_entrada(state: GraphState):
        return {"productos_pendientes": state["productos_pendientes"]}

    def nodo_consultar_memoria(state: GraphState):
        return state

    def nodo_matching(state: GraphState):
        skill = loader.load_skill("product-matching")
        return state

    workflow = StateGraph(GraphState)
    workflow.add_node("validar", nodo_validar_entrada)
    workflow.add_node("consultar_memoria", nodo_consultar_memoria)
    workflow.add_node("matching", nodo_matching)

    workflow.set_entry_point("validar")
    workflow.add_edge("validar", "consultar_memoria")
    workflow.add_edge("consultar_memoria", "matching")
    workflow.add_edge("matching", END)

    return workflow.compile(checkpointer=checkpointer)

# Para compatibilidad con otros archivos
_conn = sqlite3.connect("agente_reposicion_mvp/data/checkpoints.db", check_same_thread=False)
_checkpointer = SqliteSaver(_conn)
app_graph = get_graph(checkpointer=_checkpointer)
