from typing import TypedDict, List, Dict,  Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.base import BaseCheckpointSaver
from src.tools.proveedor_tool import buscar_producto
from src.skill_loader import SkillLoader
from src.llm_client import LLMClient
import sqlite3

class GraphState(TypedDict, total=False):
    # Campos originales (compatibles con eval/run_eval.py y tests)
    productos_pendientes: List[str]
    productos_confirmados: List[Dict]
    intentos: int
    cantidad_reformulaciones: int
    # Campos del flujo consolidado
    candidatos: List[Dict]
    resultado_matching: Optional[Dict]
    draft_compra: Dict[str, List[Dict]]
    pedido_aprobado: bool
    decision_humana: Optional[str]        # "aprobar" | "modificar" | "rechazar"
    estado_pedido: Optional[str] # "aprobado" | "modificado_y_aprobado" | "rechazado"

loader = SkillLoader()
llm = LLMClient()

def get_graph(checkpointer: Optional[BaseCheckpointSaver] = None):
    if checkpointer is None:
        conn = sqlite3.connect("data/checkpoints.db", check_same_thread=False)
        checkpointer = SqliteSaver(conn)

    # 1. NODO AGÉNTICO: consulta, búsqueda con reformulación (máx. 3) + skill matching
    def agente_resolucion(state: GraphState):
        pendientes = state.get("productos_pendientes", [])
        if not pendientes:
            return {}

        producto = pendientes[0]
        intentos = state.get("intentos", 0)
        reformulaciones = state.get("cantidad_reformulaciones", 0)
        candidatos: List[Dict] = []

        # Bucle de búsqueda en Proveedor A y B (hasta 3 intentos / reformulaciones)
        while intentos < 3:
            res_a = buscar_producto("ProveedorA", producto) or []
            res_b = buscar_producto("ProveedorB", producto) or []
            candidatos = res_a + res_b
            if candidatos:
                break
            intentos += 1
            reformulaciones += 1

        # Matching aplicando la skill del dominio
        _skill = loader.load_skill("product-matching")
        res_match = llm.call(f"Match: {producto}", context={"candidatos": candidatos, "skill_product_matching": _skill}) or {}

        confirmados = list(state.get("productos_confirmados", []))
        if res_match.get("codigo_proveedor"):
            confirmados.append(res_match)

        return {
            "candidatos": candidatos,
            "resultado_matching": res_match,
            "productos_confirmados": confirmados,
            "intentos": 0 if candidatos else intentos,
            "cantidad_reformulaciones": reformulaciones,
        }

    # Decisión después del nodo agéntico
    def decidir_post_resolucion(state: GraphState) -> str:
        confirmados = state.get("productos_confirmados", [])
        if confirmados and confirmados[-1].get("requiere_validacion_humana"):
            return "hitl_validacion"
        return "consolidar_pedido"

    # 2. HITL #1: Validación humana si hubo ambigüedad
    def hitl_validacion(state: GraphState):
        decision = state.get("decision_humana", "aprobar")
        if decision == "rechazar":
            # Saca el producto ambiguo para no consolidarlo en el pedido
            confirmados = list(state.get("productos_confirmados", []))
            if confirmados:
                confirmados.pop()
            return {"productos_confirmados": confirmados}
        # Si es "aprobar" o "modificar", el caller ya actualizó el estado con update_state()
        return {}

    # 3. NODO DETERMINÍSTICO: mejor precio/stock + draft por proveedor
    def consolidar_pedido(state: GraphState):
        # TODO: si tenés función de upsert en equivalencias_proveedores (SQLite), llamala acá
        draft: Dict[str, List[Dict]] = {}
        for item in state.get("productos_confirmados", []):
            prov = item.get("proveedor", "ProveedorA")
            draft.setdefault(prov, []).append(item)
        return {"draft_compra": draft}

    # 4. HITL #2: Aprobación final del pedido
    def hitl_aprobacion_pedido(state: GraphState):
        decision = state.get("decision_humana", "aprobar")
        if decision == "rechazar":
            return {"pedido_aprobado": False, "estado_pedido": "rechazado"}
        if decision == "modificar":
            return {"pedido_aprobado": True, "estado_pedido": "modificado_y_aprobado"}
        return {"pedido_aprobado": True, "estado_pedido": "aprobado"}

    # --- Construcción del grafo (4 nodos) ---
    workflow = StateGraph(GraphState)

    workflow.add_node("agente_resolucion", agente_resolucion)
    workflow.add_node("hitl_validacion", hitl_validacion)
    workflow.add_node("consolidar_pedido", consolidar_pedido)
    workflow.add_node("hitl_aprobacion_pedido", hitl_aprobacion_pedido)

    workflow.set_entry_point("agente_resolucion")

    workflow.add_conditional_edges(
        "agente_resolucion",
        decidir_post_resolucion,
        {
            "hitl_validacion": "hitl_validacion",
            "consolidar_pedido": "consolidar_pedido",
        },
    )
    workflow.add_edge("hitl_validacion", "consolidar_pedido")
    workflow.add_edge("consolidar_pedido", "hitl_aprobacion_pedido")
    workflow.add_edge("hitl_aprobacion_pedido", END)

    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["hitl_validacion", "hitl_aprobacion_pedido"],
    )

_conn = sqlite3.connect("data/checkpoints.db", check_same_thread=False)
_checkpointer = SqliteSaver(_conn)
app_graph = get_graph(checkpointer=_checkpointer)