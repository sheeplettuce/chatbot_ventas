# Chatbot de ventas TecnoAgs

Chatbot para la venta de productos tecnologicos por WhatsApp. Incluye un
simulador web para probar el flujo sin publicar una cuenta de WhatsApp.

El bot reconoce intenciones, consulta un catalogo local, busca productos,
realiza comparaciones, administra un carrito y registra pedidos. Puede usar
busqueda TF-IDF o embeddings locales con Ollama. El recomendador puede
sugerir productos similares, opciones por presupuesto y complementos segun
el historial de compras.

## Requisitos

- Windows
- Python 3.11 o superior
- Ollama, opcional, para embeddings y redaccion con LLM
- Cuenta de Meta para WhatsApp Cloud API, opcional

## Instalacion

```powershell
cd C:\chatbot_ventas
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crea o modifica `.env` en la raiz del proyecto:

```dotenv
RUTA_BD=tienda.db

USAR_BUSCADOR=si
USAR_EMBEDDINGS=no
USAR_RECOMENDADOR=si
USAR_LLM=no

OLLAMA_URL=http://localhost:11434
OLLAMA_MODELO=qwen3:4b
OLLAMA_EMBED=embeddinggemma
```

No publiques `.env` ni credenciales reales en el repositorio.

## Activacion de las piezas

Las variables aceptan `si`, `sí`, `true`, `1` o `yes` para activar una pieza.

| Variable | Funcion |
|---|---|
| `USAR_BUSCADOR=si` | Habilita la busqueda por lenguaje natural. |
| `USAR_EMBEDDINGS=si` | Usa embeddings de Ollama. Requiere `USAR_BUSCADOR=si` y Ollama disponible. |
| `USAR_EMBEDDINGS=no` | Usa TF-IDF con scikit-learn. |
| `USAR_RECOMENDADOR=si` | Habilita similares, complementos y opciones por presupuesto. |
| `USAR_LLM=si` | Usa Ollama para redactar respuestas. La base de datos sigue decidiendo los datos mostrados. |
| `USAR_LLM=no` | Usa directamente las plantillas verificadas del bot. |
| `RUTA_BD` | Ruta al archivo SQLite del catalogo y los pedidos. |

Ejemplo sin Ollama:

```dotenv
USAR_BUSCADOR=si
USAR_EMBEDDINGS=no
USAR_RECOMENDADOR=si
USAR_LLM=no
```

Ejemplo completo con Ollama:

```dotenv
USAR_BUSCADOR=si
USAR_EMBEDDINGS=si
USAR_RECOMENDADOR=si
USAR_LLM=si
```

Antes de activar embeddings o LLM, inicia Ollama y descarga los modelos:

```powershell
ollama pull qwen3:4b
ollama pull embeddinggemma
```

## Ejecucion

Inicia el simulador local:

```powershell
.\venv\Scripts\Activate.ps1
uvicorn app:app --reload
```

Abre `http://127.0.0.1:8000`.

Para publicar temporalmente el servidor local con Cloudflare Tunnel:

```powershell
cloudflared tunnel --url http://localhost:8000
```

El servidor puede configurarse como webhook de WhatsApp con las variables
`WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`,
`WHATSAPP_APP_SECRET` y `WHATSAPP_API_VERSION`.

## Evaluacion

Ejecuta la evaluacion con la configuracion activa:

```powershell
python evaluar.py
```

La prueba contiene 28 casos de intenciones y una conversacion completa que
revisa precios incorrectos y latencia.

### Resultados sin LLM

Ejecutado con plantilla determinista, buscador por embeddings y recomendador
activo:

- Exactitud de intenciones: **28/28 = 100 %**
- Respuestas con precios inexistentes en el catalogo: **0**
- Latencia promedio: **1501 ms**
- Latencia maxima: **11175 ms**

La ejecucion sin LLM tambien demostro que los datos del catalogo permanecen
como fuente principal y que el flujo conserva precios validos.

### Resultados con LLM

La evaluacion con `USAR_LLM=si` activo el redactor mediante Ollama y obtuvo
**28/28 = 100 %** de exactitud en la etapa de intenciones.

No se conserva en el repositorio una medicion final completa de latencia,
precios o rechazos del verificador para la configuracion con LLM. Por ello,
deben obtenerse nuevamente ejecutando `python evaluar.py` con Ollama activo
si se requiere documentar:

- latencia promedio y maxima;
- numero de respuestas con precios incorrectos;
- numero de respuestas rechazadas por el verificador;
- comparacion final contra la configuracion sin LLM.

El redactor esta diseñado para validar que el LLM no introduzca precios que
no existan en los datos de origen. Si Ollama falla o la respuesta no pasa la
verificacion, el bot utiliza la plantilla correcta.

## Prueba con usuarios

No se encontro en el proyecto un registro cuantitativo de sesiones reales con
usuarios, encuestas de satisfaccion ni cuestionarios SUS. Tampoco se encontro
un conjunto de criterios aceptados/rechazados de pruebas de usuario.

La prueba disponible puede ejecutarse manualmente en el simulador:

1. Enviar saludos y preguntar por una categoria.
2. Buscar con lenguaje natural y aplicar presupuesto.
3. Seleccionar una opcion y pedir detalles.
4. Comparar dos productos.
5. Pedir productos similares o complementarios.
6. Agregar cantidades al carrito y confirmar el pedido.
7. Probar mensajes ambiguos y solicitudes de transferir a un asesor.

Para cada usuario conviene registrar intentos totales, tareas completadas,
errores, tiempo de resolucion y comentarios cualitativos. Esa evidencia debe
guardar un resumen de participantes y condiciones de prueba antes de afirmar
resultados representativos.

## Limitaciones

- Las respuestas dependen de la calidad y vigencia de `tienda.db`.
- El identificador de conversacion es el numero de telefono; en el simulador
  puede usarse un identificador de prueba.
- La sesion expira despues de 30 minutos, aunque el carrito se conserva.
- TF-IDF ofrece menos entendimiento semantico que embeddings.
- Los embeddings requieren Ollama y pueden depender de la latencia local.
- El LLM solo redacta; Ollama puede fallar y activar el fallback a plantillas.
- La generacion LLM puede ser lenta y no conviene para respuestas de latencia
  estricta.
- Las recomendaciones por reglas de asociacion requieren historial suficiente
  de pedidos; con poca evidencia se usan alternativas similares.
- El flujo humano cambia la conversacion a modo asesor y requiere una
  integracion operativa real para atenderla.
- La API de WhatsApp requiere credenciales, permisos y configuracion de webhook.
- No se incluyen datos reales de pruebas con usuarios ni una muestra amplia
  de conversaciones.
- El proyecto no realiza autenticacion de usuarios ni cifrado adicional en
  el simulador local.

## Generacion de datos

Para reconstruir o modificar el conjunto inicial de prueba:

```powershell
python generar_datos.py
python ver_pedidos.py
python ver_reglas.py
```
