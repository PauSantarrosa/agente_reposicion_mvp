# Agente de Reposición de Stock y Compras a Proveedores

MVP de un agente de IA construido con **LangGraph**, **FastAPI**, **SQLite**, **Pydantic v2** y **Gemini (`gemini-3.1-flash-lite`)** que automatiza la búsqueda, el *matching* semántico y el armado del borrador de pedido para reponer stock en una librería escolar, artística y de oficina.

## Integrantes

- **Paula Leonor Santarrosa**

---

## Problema

Agilizar la búsqueda en los distintos proveedores de productos a reponer y acelerar el armado del pedido para una librería escolar, artística y de oficina.

En el día a día, los códigos y las descripciones que manejan los proveedores mayoristas no coinciden con las descripciones internas del inventario. El proyecto resuelve un problema de **identificación semántica de productos** que hoy requiere interpretación y experiencia humana para evitar errores de compra (modelos distintos, presentaciones incorrectas o faltantes de stock).

## Usuario / Destinatario

- **Dueño/a de la librería y/o sus empleados**, encargados de controlar el stock mínimo, consultar disponibilidad y precios en proveedores mayoristas y aprobar las órdenes de reposición.

---

## Descripción

El sistema automatiza el proceso de reposición de punta a punta a partir de una lista de productos en stock mínimo:


### 1. Cómo buscar el producto

El agente aprovecha el LLM para interpretar la descripción original e identificar las características disponibles, sin inventar datos que no estén en el texto.

**Ejemplo — descripción a buscar:** `ABROCHADORA MAPED GREENLOGIC`

El modelo puede identificar:
- **Tipo de producto:** Abrochadora
- **Marca:** Maped
- **Línea o modelo:** Greenlogic

A partir de esta interpretación, el agente decide qué términos utilizar para consultar la API del proveedor. Puede comenzar buscando `"Abrochadora Maped Greenlogic"` y, si no obtiene resultados o solo obtiene ruido irrelevante, **reformular la búsqueda** usando `"Abrochadora Maped"`, `"Maped Green"` o simplemente `"Abrochadora"`.

El agente cuenta con una **tool de búsqueda** (`buscar_producto`) y decide dinámicamente cómo reformular la consulta según los resultados obtenidos, respetando un límite máximo de intentos.

### 2. Cómo identifica el producto correcto

Una vez obtenidos los resultados del proveedor, el agente envía al LLM la descripción original del producto junto con las descripciones de los candidatos encontrados.

| Producto encontrado | Evaluación esperada |
| :--- | :--- |
| Abrochadora Maped Mini Nº10 | Coincidencia parcial |
| Abrochadora Maped Pocket N10 | Modelo diferente |
| Abrochadora Maped Vivo N10 | Modelo diferente |
| Abrochadora Maped Green Mini 353011 | Mejor candidato |
| Tijera Maped Green-Soft x17cm | Producto diferente |

Se define una **Agent Skill especializada** (`skills/product-matching/SKILL.md`, con `references/` para *Progressive Disclosure* y `scripts/`) donde se establecen los criterios de matching:
- Priorizar el tipo de producto, la marca y el modelo.
- Interpretar abreviaturas y diferencias de escritura.
- Considerar características como tamaño, gramaje, color o cantidad de unidades según el tipo de producto.
- Descartar candidatos con características incompatibles.
- No inventar información que no esté en las descripciones.
- Reconocer explícitamente cuando no encuentra una coincidencia suficientemente clara.

Mediante **Structured Outputs (Pydantic)**, el modelo devuelve el candidato seleccionado, las características coincidentes, las diferencias detectadas, su nivel de confianza (`alta` | `media` | `baja`) y la justificación de su elección. En el ejemplo anterior, si el agente determina que *Green Mini* es el mejor candidato pero no tiene evidencia suficiente para confirmar que corresponde exactamente a *Greenlogic*, **pausa el flujo y solicita validación humana**.

### 3. Cómo aprovechar las validaciones anteriores

Cuando el agente propone un producto y se confirma que es correcto (ya sea por alta confianza o por validación humana), guarda esa equivalencia en una tabla persistente en SQLite (`equivalencias_proveedores`):

| Producto en BD | Proveedor | Código del proveedor |
| :--- | :--- | :--- |
| ABROCHADORA MAPED GREENLOGIC | Proveedor A | 353011 |

La próxima vez que se necesite reponer ese producto, el agente ya dispone de una equivalencia confirmada y puede consultar directamente su precio y disponibilidad por código, ahorrando llamadas al LLM y reduciendo errores.

---

## Flujo y simulación de proveedores

`Stock mínimo` → `Consulta de equivalencias conocidas` → `Búsqueda inteligente en proveedores` → `Matching de productos` → `Validación humana cuando corresponda` → `Comparación determinística de precios y stock` → `Propuesta de compra (draft)` → `HITL (aprobación final)` → `Generación del pedido`

Los proveedores están simulados mediante APIs locales (`mock_providers/`), reproduciendo intencionalmente escenarios reales difíciles:
- Búsquedas que no devuelven resultados (`[]`)
- Resultados irrelevantes
- Descripciones diferentes o abreviadas
- Coincidencias ambiguas
- Productos sin stock (`stock: 0`)

Esto permite evaluar el desempeño del agente midiendo cuántas veces encuentra el producto correcto, cuántas veces necesita reformular una búsqueda y cuántas veces reconoce que no tiene información suficiente para decidir.

El proyecto integra **tools**, **Agent Skills**, **structured outputs**, **estado/memoria persistente** y **Human-in-the-Loop (HITL)**.



## Recorrido de Demo (Endpoints principales)

Con el servidor levantado en `http://127.0.0.1:8000`, abrir Swagger UI en **`/docs`**:

1. **`POST /reposicion/iniciar`**: envía la lista de productos en stock mínimo y **genera un `thread_id` único (UUID)**. Ejecuta interpretación, consulta de equivalencias, búsqueda/reformulación y matching. Si hay ambigüedad, se pausa en `hitl_validacion`; si la confianza es alta, avanza hasta `hitl_aprobacion_pedido`.
2. **`GET /reposicion/{thread_id}/estado`**: consulta el estado actual del workflow, candidatos, `resultado_matching` y `draft_compra` para ese `thread_id`.
3. **`POST /reposicion/{thread_id}/validar`**: envía la decisión humana (`aprobar` | `modificar` | `rechazar`) para reanudar el flujo tras el HITL #1 (ambigüedad) y el HITL #2 (draft final de compra).
4. **`GET /equivalencias`**: muestra las equivalencias confirmadas almacenadas en SQLite.


Con el servidor levantado en `http://127.0.0.1:8000`, abrir Swagger UI en **`/docs`**. Los endpoints están agrupados en tres secciones: **Agente**, **Base de datos** y **Proveedores (Mock)**.

### 1. Iniciar el flujo de reposición
**`POST /reposicion/iniciar`**

Inicia una nueva ejecución del grafo generando un `thread_id` único (UUID) y guarda el estado en SQLite (`checkpoints.db`).

```json
{
  "productos": ["Maped Greenlogic"]
}
```
Qué observar: la respuesta devuelve un thread_id y el estado parcial pausado en el nodo HITL correspondiente (hitl_aprobacion_pedido en modo mock, o hitl_validacion si el matching devuelve confianza media/baja).

### 2. Consultar el estado de la ejecución

GET /reposicion/{thread_id}/estado

Reemplazar {thread_id} por el UUID devuelto en el paso anterior.

Qué observar: muestra los candidatos recuperados de los proveedores, el resultado_matching generado aplicando la skill product-matching, los productos_confirmados y el draft_compra.

### 3. Resolver la pausa Human-in-the-Loop (HITL)

POST /reposicion/{thread_id}/validar

Permite aprobar, modificar o rechazar la propuesta antes de continuar el grafo:

Aprobar:
```json
{ "accion": "aprobar" }
```
Rechazar:
```json
{ "accion": "rechazar" }
```
Modificar:
```json
{
  "accion": "modificar",
  "datos_modificados": { "item_modificado": "Maped Greenlogic", "cantidad": 10 }
}
```

Qué observar: al finalizar las pausas pendientes, pausado_en queda vacío ([]) y se actualiza estado_pedido (aprobado, rechazado o modificado_y_aprobado).

### 4. Consultar equivalencias persistidas

GET /equivalencias

Lista las equivalencias de productos almacenadas en la base SQLite.

### 5. Probar los proveedores mock integrados

Endpoints HTTP servidos en el mismo puerto (8000) para simular catálogos externos:

GET /proveedor-a/buscar_producto?q=abrochadora — Filtra el catálogo de Proveedor A por texto.
GET /proveedor-a/producto/A1 — Obtiene el producto A1 por ID (404 si no existe).
GET /proveedor-b/buscar_producto?q=maped — Filtra el catálogo de Proveedor B por texto.
GET /proveedor-b/producto/B1 — Obtiene el producto B1 por ID (404 si no existe).


Con esto se ejecuta el recorrido completo del camino feliz, las 3 acciones HITL, persistencia y mocks.

---

## Arquitectura

### Arquitectura del Grafo (`StateGraph`)

```mermaid
graph TD;
    __start__([<p>__start__</p>]):::first
    agente_resolucion(agente_resolucion)
    hitl_validacion(hitl_validacion<hr/><small><em>__interrupt = before</em></small>)
    consolidar_pedido(consolidar_pedido)
    hitl_aprobacion_pedido(hitl_aprobacion_pedido<hr/><small><em>__interrupt = before</em></small>)
    __end__([<p>__end__</p>]):::last
    __start__ --> agente_resolucion;
    agente_resolucion -.-> consolidar_pedido;
    agente_resolucion -.-> hitl_validacion;
    consolidar_pedido --> hitl_aprobacion_pedido;
    hitl_validacion --> consolidar_pedido;
    hitl_aprobacion_pedido --> __end__;
    classDef default fill:#f2f0ff,line-height:1.2
    classDef first fill-opacity:0
    classDef last fill:#bfb6fc
```

- **`agente_resolucion`**: verifica de forma determinística si existe una equivalencia guardada en SQLite (si existe, consulta directo por ID al proveedor sin llamar al LLM). Si no existe, ejecuta la búsqueda por texto con reformulación usando Gemini.
- **`hitl_validacion`** (`interrupt_before`): pausa para validación humana cuando hay ambigüedad o baja confianza.
- **`consolidar_pedido`**: nodo determinístico que arma el `draft_compra`.
- **`hitl_aprobacion_pedido`** (`interrupt_before`): pausa final para aprobar, modificar o rechazar el pedido antes de llegar a `__end__`.

### Diagrama Flujo E2E

```mermaid
flowchart TD
    A(["POST /reposicion/iniciar<br/>(productos_pendientes, thread_id)"]) --> VAL{"¿Validación entrada OK<br/>y existe equivalencia<br/>en BD SQLite?"}
    
    VAL -- "Sí (match guardado)" --> ID["Consulta directa por ID<br/>GET /proveedor-X/producto/{id}"]
    ID --> F["consolidar_pedido<br/>(Determinístico: arma draft_compra)"]
    
    VAL -- "No (sin equivalencia)" --> B["agente_resolucion<br/>(Consulta /buscar_producto?q=...<br/>+ gemini-3.1-flash-lite)"]
    
    B --> C{"¿Hay ambigüedad<br/>o baja confianza?"}
    
    C -- "Sí" --> D[["⏸ PAUSA: hitl_validacion<br/>(Validación de producto)"]]
    D --> E["POST /reposicion/{thread_id}/validar<br/>(Guarda nueva equivalencia en BD)"]
    E --> F
    
    C -- "No (match claro o<br/>3 intentos agotados)" --> F
    
    F --> G[["⏸ PAUSA: hitl_aprobacion_pedido<br/>(pausado_en = ['hitl_aprobacion_pedido'])"]]
    
    G -. "Consulta estado<br/>GET /reposicion/{thread_id}/estado" .-> G
    G --> H["POST /reposicion/{thread_id}/validar<br/>(decision.accion)"]
    
    H -- "aprobar" --> I["pedido_aprobado = True<br/>estado_pedido = 'aprobado'"]
    H -- "modificar" --> J["Actualiza draft_compra<br/>pedido_aprobado = True<br/>estado_pedido = 'modificado_y_aprobado'"]
    H -- "rechazar" --> K["pedido_aprobado = False<br/>estado_pedido = 'rechazado'"]
    
    I --> END(["END (pausado_en = [])"])
    J --> END
    K --> END

    classDef agente fill:#e7f3ff,stroke:#0d6efd,stroke-width:2px,color:#000;
    classDef determ fill:#e9ecef,stroke:#495057,stroke-width:2px,color:#000;
    classDef pausa fill:#fff3cd,stroke:#d39e00,stroke-width:2px,color:#000;
    classDef endpoint fill:#f0f4ff,stroke:#0d6efd,stroke-width:1px,color:#000;
    classDef fin fill:#d1e7dd,stroke:#198754,stroke-width:2px,color:#000;
    classDef rechazo fill:#f8d7da,stroke:#dc3545,stroke-width:1px,color:#000;

    class B agente;
    class VAL,ID,F determ;
    class D,G pausa;
    class A,E,H endpoint;
    class END,I,J fin;
    class K rechazo;
```

-----


### Decisiones técnicas principales

- **LangGraph + `SqliteSaver`:** permite modelar el ciclo de búsqueda/reformulación con estado explícito, persistir checkpoints en disco y pausar/reanudar el flujo con `interrupt()` y `Command(resume=...)` para los dos puntos de HITL.
- **Agent Skills (`skills/product-matching/`):** desacopla el conocimiento de dominio del código fuente mediante `SKILL.md` (frontmatter YAML + instrucciones) y `references/` cargados bajo demanda (*Progressive Disclosure*).
- **Gemini `gemini-3.1-flash-lite` con modo simulado (`USE_REAL_GEMINI=false`):** permite correr tests y evaluaciones de forma reproducible y sin costo de cuota.
- **SQLite:** resuelve sin infraestructura externa tanto la memoria de negocio (`equivalencias_proveedores`) como los checkpoints del grafo.
- **Docker Compose:** garantiza ejecución reproducible levantando el servicio del agente y el servicio mock de proveedores.

---

## Instalación y ejecución

### 1. Configurar variables de entorno

Copia el archivo de ejemplo y ajusta tus variables:

```bash
cp .env.example .env
```
Variables principales en `.env`:

```env
USE_REAL_GEMINI=false
GEMINI_API_KEY=tu_api_key_aqui
```
La API del agente y los endpoints mock de proveedores están consolidados en un único servicio en el puerto `8000`, por lo que solo necesitás levantar **un servidor**.

### 2. Opción A — Ejecución con Docker Compose (recomendada)

```bash
docker compose up --build
```

### 3. Opción B — Ejecución local (sin Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api:app --reload --port 8000
```
Una vez levantado, accedé a la documentación interactiva (Swagger) en: `http://127.0.0.1:8000/docs`


---


## Tests y evaluación

### Ejecutar pruebas unitarias:

```bash
pytest
```
### 3. Ejecutar pruebas del flujo E2E manual
Con el servidor corriendo en el puerto 8000:

```bash
python -m tests.test_e2e_manual
```

### Ejecutar el conjunto de casos de evaluación y generar trazas en `eval/trazas.jsonl`:

```bash
python -m eval.run_eval
```

El reporte registra por caso: latencia (`ms`), consumo de tokens (`prompt`/`output`/`total`), llamadas a tools, errores y métricas agregadas:
- **Tasa de acierto (Task Success)**
- **Cantidad de reformulaciones**
- **Ambigüedades detectadas (abstención correcta)**

### Resultados de evaluación (`eval/run_eval.py` con Gemini real)

 > La tasa de acierto de 50% en modo LLM real refleja la variabilidad propia del matching semántico frente a un catálogo acotado de prueba (que dispara reformulaciones y cambios en el `nivel_confianza` respecto del modo mock determinista).

 > **Nota:** En modo mock (`USE_REAL_GEMINI=False`), los tokens y el costo reportados son `0` porque no se realizan llamadas a la API de Gemini. Los valores de la tabla corresponden a una corrida real con `gemini-3.1-flash-lite`.


### Métricas agregadas
| Métrica | Valor (última corrida) |
| --- | --- |
| **Tasa de acierto (Task Success)** | 50.0% |
| **Cantidad de reformulaciones** | 6 |
| **Ambigüedades detectadas (abstención correcta)** | 1 |
| **Latencia promedio** | 1007.44 ms |
| **Costo total estimado (tokens reales vía `usage_metadata`)** | $0.000982 USD |

### **Variabilidad en modo LLM real (`gemini-3.1-lite`) vs. mock:** 
En las pruebas E2E con el modelo real, el nivel de confianza y el disparo de pausas HITL dependen tanto de las reglas del `SKILL.md` como de la cantidad de candidatos devueltos por el catálogo:

  * **Caso `"abrochadora"`:** en **mock** se fuerza confianza `media` (`requiere_validacion_humana: true`) y pausa en `hitl_validacion`. 
  En **Gemini real**, al recibir un único candidato coincidente (`A1: ABROCHADORA MAPED GREEN`), asignó confianza `alta` (`requiere_validacion_humana: false`) y avanzó directo a generar el `draft_compra` y pausar en `hitl_aprobacion_pedido`.
  * **Caso `"Maped Greenlogic"`:** en **mock** devuelve confianza `alta` y pasa directo al draft. En **Gemini real**, al recibir dos candidatos similares (`A1` y `B1`), asignó confianza `media` y activó la pausa preventiva en `hitl_validacion`.


---

## 13. Limitaciones conocidas

### Aspectos fuera de alcance en este MVP
* **Integración con portales B2B reales:** Los proveedores (`Proveedor A` y `Proveedor B`) están simulados mediante APIs locales con FastAPI (`mock_providers`). La conexión a sitios web reales con autenticación (usuario/contraseña, cookies persistentes, CAPTCHA o scraping con Playwright) queda fuera del alcance de esta versión.
* **Emisión automática de órdenes de compra:** El agente genera y valida un *draft* de compra agrupado por proveedor, pero no envía pedidos ni dispara pagos ni correos reales.
* **Lectura directa del sistema de stock:** La lista de productos a reponer se recibe como entrada en la API (`POST /reposicion/iniciar`); no se conecta directamente a un ERP, POS o planilla Excel en producción.
* **Interfaz gráfica dedicada:** La interacción se realiza a través del Swagger UI de FastAPI (`/docs`) o peticiones HTTP. No se incluye un frontend web ni un bot de WhatsApp/Telegram.
* **Gestión de usuarios y autenticación:** La API no implementa login, roles ni control de permisos por usuario.


### Alcance del MVP y Limitaciones Conocidas

* **Procesamiento de a un producto por ejecución:** el flujo está optimizado y validado para procesar un único producto por `thread_id`. El procesamiento en lote (múltiples productos dentro de una misma ejecución) queda como próxima iteración.
* **Catálogos de proveedores simulados (mock):** la búsqueda de productos y stock se realiza contra endpoints HTTP integrados con catálogos reducidos de prueba; no está conectado a APIs reales ni ERPs externos.
* **Variabilidad en modo LLM real:** con `gemini-3.1-lite`, el nivel de confianza (`alta` / `media` / `baja`) y el disparo de pausas HITL no son deterministas y dependen tanto de las reglas del `SKILL.md` como de la cantidad de candidatos devueltos.

* **Persistencia local:** el estado del grafo y las equivalencias se almacenan en SQLite local (`checkpoints.db`), pensado para entorno de demo/MVP sin autenticación ni gestión multiusuario.

* **Dependencia de la calidad de la descripción inicial:** Cuando un producto no tiene una equivalencia previa en SQLite, la precisión del *matching* depende de los datos presentes en la descripción ingresada. Descripciones demasiado genéricas o sin marca/modelo derivan en baja confianza y requieren validación humana (HITL).
* **Comparación basada únicamente en precio y stock:** El agente selecciona el proveedor de menor precio con stock disponible, pero no contempla variables logísticas reales como costos de envío/flete prorrateado, mínimos de compra por proveedor, plazos de entrega o descuentos por volumen/bulto cerrado.
* **Persistencia local con SQLite:** La base de datos SQLite (tanto para `equivalencias_proveedores` como para los checkpoints de LangGraph) está pensada para ejecución local o en un único contenedor. En un despliegue productivo concurrente o multi-instancia sería necesario migrar a PostgreSQL.
* **Modo simulado en evaluación:** Al ejecutar `eval/run_eval.py` con `USE_REAL_GEMINI=false`, las métricas validan el flujo, los nodos, las pausas HITL y la trazabilidad sin consumir cuota de API, pero el rendimiento semántico real depende de las ejecuciones con `gemini-3.1-flash-lite` activado.
