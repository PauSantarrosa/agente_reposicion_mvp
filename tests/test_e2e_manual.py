import uuid
from dotenv import load_dotenv
load_dotenv()

from src.graph import get_graph

def nuevo_thread(prefijo: str) -> dict:
    return {"configurable": {"thread_id": f"{prefijo}-{uuid.uuid4().hex[:8]}"}}

def run_normal():
    print("\n=== 1. CAMINO NORMAL (Maped Greenlogic) ===")
    app = get_graph()
    config = nuevo_thread("e2e_normal_1")
    res = app.invoke(
        {"productos_pendientes": ["Maped Greenlogic"], "intentos": 0, "cantidad_reformulaciones": 0},
        config,
    )
    print("Pausado en:", app.get_state(config).next)
    print("Estado parcial:", res)

    app.update_state(config, {"decision_humana": "aprobar"})
    final = app.invoke(None, config)
    print("Pausado en (final):", app.get_state(config).next)
    print("Estado final:", final)


def run_ambiguo():
    print("\n=== 2. CAMINO AMBIGUO (abrochadora) ===")
    app = get_graph()
    config = nuevo_thread("e2e_ambiguo_1")
    res = app.invoke(
        {"productos_pendientes": ["abrochadora"], "intentos": 0, "cantidad_reformulaciones": 0},
        config,
    )
    print("Pausado en:", app.get_state(config).next)
    print("Estado parcial:", res)

    for _ in range(3):
        next_nodes = app.get_state(config).next
        if not next_nodes:
            break
        nodo = next_nodes[0]
        print(f"Aprobando nodo HITL: {nodo}")
        app.update_state(config, {"decision_humana": "aprobar"})
        res = app.invoke(None, config)
    else:
            print("ADVERTENCIA: se cortó tras 3 aprobaciones. Todavía pausado en:", app.get_state(config).next)
    
    print("Estado final:", res)

def run_rechazado():
    print("\n=== 3. CAMINO RECHAZADO (Maped Greenlogic) ===")
    app = get_graph()
    config = nuevo_thread("e2e_rechazado_1")
    app.invoke(
        {"productos_pendientes": ["Maped Greenlogic"], "intentos": 0, "cantidad_reformulaciones": 0},
        config,
    )
    print("Pausado en:", app.get_state(config).next)

    app.update_state(config, {"decision_humana": "rechazar"})
    final = app.invoke(None, config)
    print("Pausado en (final):", app.get_state(config).next)
    print("Estado final:", final)


def run_modificar():
    print("\n=== 4. CAMINO MODIFICAR (HITL) ===")
    app = get_graph()
    config = nuevo_thread("e2e_modificar_1")
    app.invoke(
        {"productos_pendientes": ["Maped Greenlogic"], "intentos": 0, "cantidad_reformulaciones": 0},
        config,
    )
    print("Pausado en:", app.get_state(config).next)

    app.update_state(
        config,
        {
            "decision_humana": "modificar",
            "draft_compra": {"item_modificado": "Maped Greenlogic", "cantidad": 10},
        },
    )
    final = app.invoke(None, config)
    print("Pausado en (después de modificar):", app.get_state(config).next)
    print("Estado:", final)


def run_multiple():
    print("\n=== 5. CAMINO MÚLTIPLE (2 productos) ===")
    app = get_graph()
    config = nuevo_thread("e2e_multiple_1")
    res = app.invoke(
        {
            "productos_pendientes": ["Maped Greenlogic", "abrochadora"],
            "intentos": 0,
            "cantidad_reformulaciones": 0,
        },
        config,
    )
    print("Pausado en:", app.get_state(config).next)

    for _ in range(3):
        next_nodes = app.get_state(config).next
        if not next_nodes:
            break
        nodo = next_nodes[0]
        print(f"Aprobando nodo HITL: {nodo}")
        app.update_state(config, {"decision_humana": "aprobar"})
        res = app.invoke(None, config)
    else:
            print("ADVERTENCIA: se cortó tras 3 aprobaciones. Todavía pausado en:", app.get_state(config).next)
    
    print("Estado final:", res)

if __name__ == "__main__":
    run_normal()
    run_ambiguo()
    run_rechazado()
    run_modificar()
    run_multiple()