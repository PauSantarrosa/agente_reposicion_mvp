from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class ProductoInput(BaseModel):
    productos: List[str] = Field(..., min_items=1)

class DecisionHumana(BaseModel):
    accion: str = Field(..., description="aprobar | modificar | rechazar")
    datos_modificados: Optional[Dict[str, Any]] = None

class ResultadoMatching(BaseModel):
    candidato_seleccionado: Optional[str] = None
    codigo_proveedor: str
    caracteristicas_coincidentes: List[str]
    diferencias: List[str]
    nivel_confianza: str = Field(..., description="alta | media | baja")
    justificacion: str
    requiere_validacion_humana: bool

class EstadoAgente(BaseModel):
    productos_pendientes: List[str]
    productos_confirmados: List[Dict] = []
    draft: Optional[Dict] = None
    trazas: List[Dict] = []
    tokens_usados: int = 0
