import json
from typing import Dict, Any
from google import genai
from google.genai import types
from src.config import settings

# Acumulador simple de tokens de la última ejecución (nivel módulo)
token_usage = {"prompt": 0, "output": 0}


def reset_token_usage():
    token_usage["prompt"] = 0
    token_usage["output"] = 0


def get_token_usage() -> dict:
    return dict(token_usage)


class LLMClient:
    def __init__(self):
        self._client = None
        if settings.USE_REAL_GEMINI:
            if not getattr(settings, "GEMINI_API_KEY", None):
                raise ValueError("USE_REAL_GEMINI=True requiere GEMINI_API_KEY en .env")
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)

    def call(self, prompt: str, context: Any = None) -> Dict:
        if settings.USE_REAL_GEMINI:
            return self._real_gemini_call(prompt, context)
        else:
            return self._mock_response(prompt, context)

    def _real_gemini_call(self, prompt: str, context: Any = None) -> Dict:
        system_prompt = (
            "Sos un asistente de reposición para una librería escolar. "
            "Analizá el producto solicitado y respondé ÚNICAMENTE un JSON válido "
            "con estas tres claves exactas:\n"
            '- "codigo_proveedor": string con el código si hay match claro, o null si no se puede identificar.\n'
            '- "nivel_confianza": "alta", "media" o "baja".\n'
            '- "requiere_validacion_humana": boolean (true si el producto es ambiguo, '
            "inexistente o la confianza es media/baja; false solo si la confianza es alta)."
        )

        contenido = prompt
        if context is not None:
            contenido = f"{prompt}\n\nContexto adicional:\n{json.dumps(context, ensure_ascii=False)}"

        try:
            response = self._client.models.generate_content(
                model=getattr(settings, "GEMINI_MODEL", "gemini-3.1-flash-lite"),
                contents=contenido,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    temperature=0.0,
                ),
            )
            usage = getattr(response, "usage_metadata", None)
            if usage:
                token_usage["prompt"] += (usage.prompt_token_count or 0)
                token_usage["output"] += (usage.candidates_token_count or 0) + (
                    getattr(usage, "thoughts_token_count", 0) or 0
                )

            return json.loads(response.text)
        except Exception as e:
            return {
                "codigo_proveedor": None,
                "nivel_confianza": "baja",
                "requiere_validacion_humana": True,
                "error": str(e),
            }

    def _mock_response(self, prompt: str, context: Any) -> Dict:
        query = prompt.lower()
        if "maped greenlogic" in query:
            return {"codigo_proveedor": "M-123", "nivel_confianza": "alta", "requiere_validacion_humana": False}
        if "abroch. maped mini" in query:
            return {"codigo_proveedor": "M-10", "nivel_confianza": "alta", "requiere_validacion_humana": False}
        if "producto inexistente" in query:
            return {"codigo_proveedor": None, "nivel_confianza": "baja", "requiere_validacion_humana": True}
        if "tijera" in query:
            return {"codigo_proveedor": None, "nivel_confianza": "baja", "requiere_validacion_humana": True}
        if query == "match: abrochadora":
            return {"codigo_proveedor": "AMB-01", "nivel_confianza": "media", "requiere_validacion_humana": True}
        if "producto sin stock" in query:
            return {"codigo_proveedor": "S-0", "nivel_confianza": "alta", "requiere_validacion_humana": False}
        return {"codigo_proveedor": "UNKNOWN", "nivel_confianza": "baja", "requiere_validacion_humana": True}
