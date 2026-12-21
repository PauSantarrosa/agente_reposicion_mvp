from dotenv import load_dotenv
load_dotenv()

from src.graph import get_graph


def run_normal():
    print("\n=== 1. CAMINO NORMAL (Maped Greenlogic) ===")
    app = get_graph()
    config = {"configurable": {"thread_id": "e2e_normal_1"}}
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
    config = {"configurable": {"thread_id": "e2e_ambiguo_1"}}
    res = app.invoke(
        {"productos_pendientes": ["abrochadora"], "intentos": 0, "cantidad_reformulaciones": 0},
        config,
    )
    print("Pausado en:", app.get_state(config).next)
    print("Estado parcial:", res)

    while app.get_state(config).next:
        nodo = app.get_state(config).next[0]
        print(f"Aprobando nodo HITL: {nodo}")
        app.update_state(config, {"decision_humana": "aprobar"})
        res = app.invoke(None, config)
    print("Estado final:", res)


def run_rechazado():
    print("\n=== 3. CAMINO RECHAZADO (Maped Greenlogic) ===")
    app = get_graph()
    config = {"configurable": {"thread_id": "e2e_rechazado_1"}}
    app.invoke(
        {"productos_pendientes": ["Maped Greenlogic"], "intentos": 0, "cantidad_reformulaciones": 0},
        config,
    )
    print("Pausado en:", app.get_state(config).next)

    app.update_state(config, {"decision_humana": "rechazar"})
    final = app.invoke(None, config)
    print("Pausado en (final):", app.get_state(config).next)
    print("Estado final:", final)


if __name__ == "__main__":
    run_normal()
    run_ambiguo()
    run_rechazado()
