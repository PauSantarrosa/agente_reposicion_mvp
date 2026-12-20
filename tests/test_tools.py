import pytest
from src.tools.db_tool import guardar_equivalencia, consultar_equivalencia

def test_db_equivalencia():
    guardar_equivalencia("test", "A", "COD-1")
    res = consultar_equivalencia("test", "A")
    assert res is not None
    assert res.codigo_proveedor == "COD-1"
