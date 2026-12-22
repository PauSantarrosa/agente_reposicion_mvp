import json
import time
from src.graph import get_graph
from langgraph.checkpoint.memory import MemorySaver
from src.llm_client import reset_token_usage, get_token_usage

def run_eval():
    dataset = json.load(open("eval/dataset_eval.json"))
    memory = MemorySaver()
    app = get_graph(checkpointer=memory)
    
    trazas = []
    exitos = 0
    reformulaciones_totales = 0
    ambiguedades_detectadas = 0
    costo_total_usd = 0.0
    latencia_total_ms = 0.0
   
    # Precios de referencia por 1.000.000 de tokens (Gemini 3.1 Flash-Lite - Dic 2026)
    PRECIO_INPUT_1M = 0.25
    PRECIO_OUTPUT_1M = 1.50

    for caso in dataset:
        reset_token_usage()
        start_time = time.time()
        config = {"configurable": {"thread_id": f"eval_{caso['id']}"}}
        
        state = app.invoke(
            {"productos_pendientes": [caso['producto']], "intentos": 0, "cantidad_reformulaciones": 0},
            config,
        )
        
        end_time = time.time()
        latencia_ms = round((end_time - start_time) * 1000, 2)
        latencia_total_ms += latencia_ms

        reforms = state.get("cantidad_reformulaciones", 0)
        reformulaciones_totales += reforms
        
        confirmados = state.get("productos_confirmados", [])
        if confirmados:
            exitos += 1
            if confirmados[-1].get("requiere_validacion_humana"):
                ambiguedades_detectadas += 1
                
        # Tokens reales acumulados por llm_client durante la ejecución de este caso
        uso = get_token_usage()
        tokens_prompt = uso["prompt"]
        tokens_output = uso["output"]
        tokens_total = tokens_prompt + tokens_output
        costo_usd = (
            (tokens_prompt / 1_000_000) * PRECIO_INPUT_1M
            + (tokens_output / 1_000_000) * PRECIO_OUTPUT_1M
        )
        costo_total_usd += costo_usd

        traza = {
            "id": caso['id'],
            "latencia_ms": latencia_ms,
            "tokens_prompt": tokens_prompt,
            "tokens_output": tokens_output,
            "tokens_total": tokens_total,
            "costo_usd": round(costo_usd, 6),
            "cantidad_reformulaciones": reforms,
            "tool_calls": 1,
            "errores": None
        }
    
        trazas.append(traza)

    # Imprimir en el reporte final
    total_casos = len(dataset)
    latencia_promedio = latencia_total_ms / total_casos if total_casos else 0
   
    with open("eval/trazas.jsonl", "w") as f:
        for t in trazas:
            f.write(json.dumps(t) + "\n")
            
    print(f"--- Reporte de Evaluación ---")
    print(f"Tasa de Acierto: {(exitos/len(dataset))*100}%")
    print(f"Reformulaciones: {reformulaciones_totales}")
    print(f"Ambigüedades detectadas: {ambiguedades_detectadas}")
    print(f"Latencia promedio: {latencia_promedio:.2f} ms")
    print(f"Costo total estimado: ${costo_total_usd:.6f} USD")

if __name__ == "__main__":
    run_eval()
