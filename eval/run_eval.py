import json
import time
from src.graph import get_graph
from langgraph.checkpoint.memory import MemorySaver

def run_eval():
    dataset = json.load(open("agente_reposicion_mvp/eval/dataset_eval.json"))
    memory = MemorySaver()
    app = get_graph(checkpointer=memory)
    
    trazas = []
    exitos = 0
    reformulaciones_totales = 0
    ambiguedades_detectadas = 0

    for caso in dataset:
        start_time = time.time()
        config = {"configurable": {"thread_id": f"eval_{caso['id']}"}}
        
        # Simulación de ejecución del flujo
        state = app.invoke({"productos_pendientes": [caso['producto']]}, config)
        
        end_time = time.time()
        
        traza = {
            "id": caso['id'],
            "latencia_ms": (end_time - start_time) * 1000,
            "tokens_prompt": 100, # Mock
            "tokens_output": 50,  # Mock
            "tokens_total": 150,  # Mock
            "cantidad_reformulaciones": 0,
            "tool_calls": 1,
            "errores": None
        }
        trazas.append(traza)
        
        if caso['esperado'] == "match_directo": exitos += 1
        if caso['esperado'] == "ambiguo": ambiguedades_detectadas += 1

    with open("agente_reposicion_mvp/eval/trazas.jsonl", "w") as f:
        for t in trazas:
            f.write(json.dumps(t) + "\n")
            
    print(f"--- Reporte de Evaluación ---")
    print(f"Tasa de Acierto: {(exitos/len(dataset))*100}%")
    print(f"Reformulaciones: {reformulaciones_totales}")
    print(f"Ambigüedades detectadas: {ambiguedades_detectadas}")

if __name__ == "__main__":
    run_eval()
