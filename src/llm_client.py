from src.config import settings

class LLMClient:
    def call(self, prompt, schema=None):
        if not settings.USE_REAL_GEMINI:
            return self._mock_response(schema)
        # Aquí iría la llamada real
        return None

    def _mock_response(self, schema):
        # Retorno de ejemplo basado en el esquema esperado
        return {"codigo_proveedor": "MOCK-123", "nivel_confianza": "alta"}
