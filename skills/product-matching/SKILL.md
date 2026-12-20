---
name: product-matching
description: Evalúa y empareja descripciones internas de productos de librería con candidatos devueltos por APIs de proveedores mayoristas, priorizando tipo de producto, marca y modelo, manejando abreviaturas y detectando ambigüedades sin inventar datos.
---

# Instrucciones de Matching

1. **Analizar** el producto interno y el candidato del proveedor.
2. **Normalizar** marcas y tipos de producto (ej: "ABROCHADORA" = "ABROCHADORA").
3. **Comparar** atributos:
   - Marca (debe coincidir o ser equivalente).
   - Modelo/Tipo (debe coincidir en funcionalidad).
   - Características técnicas (ej: gramaje, tamaño).
4. **Decidir**:
   - Match exacto: Confianza alta.
   - Match parcial: Confianza media (requiere validación si hay dudas).
   - No es el mismo producto: Descartar.
5. **No inventar** datos. Si la información del proveedor es insuficiente, marcar como confianza baja y pedir validación.
