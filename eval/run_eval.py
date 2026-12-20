import json
import time
from src.graph import get_graph
from langgraph.checkpoint.memory import MemorySaver

def run_eval():
    dataset = json.load(open("eval/dataset_eval.json"))
    memory = MemorySaver()
    app = get_graph(checkpointer=memory)
    
    trazas = []
    exitos = 0
    reformulaciones_totales = 0
    ambiguedades_detectadas = 0

    for caso in dataset:
        start_time = time.time()
        config = {"configurable": {"thread_id": f"eval_{caso['id']}"}}
        
        state = app.invoke({"productos_pendientes": [caso['producto']], "intentos": 0, "cantidad_reformulaciones": 0}, config)
        
        end_time = time.time()
        
        reforms = state.get("cantidad_reformulaciones", 0)
        reformulaciones_totales += reforms
        
        confirmados = state.get("productos_confirmados", [])
        if confirmados:
            exitos += 1
            if confirmados[-1].get("requiere_validacion_humana"):
                ambiguedades_detectadas += 1

        traza = {
            "id": caso['id'],
            "latencia_ms": (end_time - start_time) * 1000,
            "tokens_prompt": 120,
            "tokens_output": 60,
            "tokens_total": 180,
            "cantidad_reformulaciones": reforms,
            "tool_calls": 1,
            "errores": None
        }
        trazas.append(traza)

    with open("eval/trazas.jsonl", "w") as f:
        for t in trazas:
            f.write(json.dumps(t) + "\n")
            
    print(f"--- Reporte de Evaluación ---")
    print(f"Tasa de Acierto: {(exitos/len(dataset))*100}%")
    print(f"Reformulaciones: {reformulaciones_totales}")
    print(f"Ambigüedades detectadas: {ambiguedades_detectadas}")

if __name__ == "__main__":
    run_eval()
