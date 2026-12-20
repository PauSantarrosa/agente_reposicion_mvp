from typing import Dict, Any
from src.config import settings

class LLMClient:
    def call(self, prompt: str, context: Any = None) -> Dict:
        if not settings.USE_REAL_GEMINI:
            return self._mock_response(prompt, context)
        return {"error": "Not implemented"}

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
