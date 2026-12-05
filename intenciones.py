"""
intenciones.py
Detecta QUÉ quiere el cliente (la intención) y extrae datos útiles del mensaje
(presupuesto, número de opción, categoría) usando reglas sencillas.
"""
import re

from catalogo import normalizar

# Palabras clave por intención (sin acentos y en minúsculas). El orden de la lista importa:
# se revisan de arriba hacia abajo y gana la primera que coincide.
REGLAS = [
    ("humano", ["asesor", "humano", "persona real", "agente", "hablar con alguien", "atencion a clientes"]),
    ("confirmar", ["confirmar", "confirmo", "finalizar compra", "terminar compra", "pagar", "hacer pedido"]),
    ("vaciar_carrito", ["vaciar carrito", "borrar carrito", "cancelar pedido", "quitar todo"]),
    ("agregar", ["agrega", "agregar", "anade", "anadir", "lo quiero", "me lo llevo", "lo compro",
                 "quiero comprar", "quiero llevar", "apartalo"]),
    ("ver_carrito", ["carrito", "mi pedido", "que llevo", "cuanto llevo", "total"]),
    ("comparar", ["compara", "comparar", "diferencia", " vs ", "versus", "cual es mejor", "cual me conviene mas"]),
    ("recomendar", ["recomienda", "recomiendas", "recomendacion", "sugier", "que me conviene",
                    "parecido", "similar", "complement", "accesorio", "que mas", "combina"]),
    ("precio", ["precio", "cuanto cuesta", "cuanto vale", "cuanto sale", "costo", "cuesta",
                "existencia", "disponible", "hay en stock", "stock", "promocion", "descuento", "oferta"]),
    ("menu", ["menu", "ayuda", "que vendes", "que venden", "catalogo", "categorias", "que tienen", "opciones"]),
    ("despedida", ["adios", "hasta luego", "bye", "nos vemos", "es todo", "eso es todo"]),
    ("agradecimiento", ["gracias", "muy amable", "excelente servicio"]),
    ("saludo", ["hola", "buenas", "buen dia", "buenos dias", "buenas tardes", "buenas noches", "que tal", "hey"]),
]

# Palabras que indican que el cliente busca algo para comprar
PALABRAS_PRODUCTO = {
    "Laptops": ["laptop", "computadora", "lap", "notebook", "portatil", "chromebook", "macbook"],
    "Mouse": ["mouse", "raton"],
    "Teclados": ["teclado"],
    "Audífonos": ["audifono", "audifonos", "auriculares", "diadema", "headset"],
    "Monitores": ["monitor", "pantalla"],
    "Almacenamiento": ["usb", "memoria", "ssd", "disco", "microsd", "almacenamiento"],
    "Mochilas": ["mochila", "funda", "maleta"],
    "Webcams": ["webcam", "camara web", "camara"],
    "Micrófonos": ["microfono"],
    "Impresoras": ["impresora"],
    "Consumibles": ["tinta", "toner", "hojas", "papel"],
    "Tabletas": ["tableta", "tablet", "ipad"],
    "Redes": ["router", "wifi", "repetidor", "internet", "cable de red", "modem"],
    "Energía": ["no-break", "nobreak", "bateria", "power bank", "multicontacto", "cargador"],
}


def detectar_categoria(texto):
    t = normalizar(texto)
    for categoria, palabras in PALABRAS_PRODUCTO.items():
        if any(re.search(rf"\b{re.escape(p)}", t) for p in palabras):
            return categoria
    return None


def extraer_presupuesto(texto):
    """'algo de menos de 3 mil' -> 3000 ; 'hasta $1,500' -> 1500 ; sin presupuesto -> None"""
    t = normalizar(texto).replace(",", "")
    m = re.search(r"(menos de|hasta|maximo|max|no mas de|presupuesto de|tengo|por debajo de|alrededor de)\s*\$?\s*(\d+(?:\.\d+)?)\s*(mil|k)?", t)
    if not m:
        return None
    valor = float(m.group(2))
    if m.group(3):
        valor *= 1000
    return valor


def extraer_opcion(texto):
    """Si el cliente responde con el número de una opción: '2', 'el 2', 'la opcion 3', 'el segundo'."""
    t = normalizar(texto).strip()
    m = re.fullmatch(r"(\d{1,2})", t) or re.search(r"\b(?:el|la|opcion|numero)\s+(\d{1,2})\b", t)
    if m:
        return int(m.group(1))
    ordinales = {"primero": 1, "primera": 1, "segundo": 2, "segunda": 2, "tercero": 3, "tercera": 3,
                 "cuarto": 4, "cuarta": 4, "quinto": 5, "quinta": 5}
    for palabra, n in ordinales.items():
        if re.search(rf"\b{palabra}\b", t):
            return n
    return None


def detectar_intencion(texto):
    """
    Devuelve (intencion, datos). Los botones de WhatsApp envían identificadores como
    'agregar:12' o 'similares:12'; esos se interpretan directamente.
    """
    if ":" in texto and texto.split(":")[0] in {"agregar", "similares", "complementos", "detalle"}:
        accion, valor = texto.split(":", 1)
        return accion, {"producto_id": int(valor)}
    if texto in {"carrito", "confirmar", "humano", "menu", "vaciar_carrito"}:
        return {"carrito": "ver_carrito"}.get(texto, texto), {}

    t = f" {normalizar(texto)} "
    datos = {"categoria": detectar_categoria(texto), "presupuesto": extraer_presupuesto(texto),
             "opcion": extraer_opcion(texto)}

    for intencion, palabras in REGLAS:
        if any(p in t for p in palabras):
            # "hola, busco una laptop" -> es una búsqueda, no solo un saludo
            if intencion in {"saludo", "agradecimiento", "menu"} and (datos["categoria"] or datos["presupuesto"]):
                return "buscar", datos
            return intencion, datos
    if datos["opcion"] is not None:                 # "2", "el 2", "quiero el segundo"
        return "detalle", datos
    if datos["categoria"] or datos["presupuesto"] or re.search(r"\b(busco|necesito|quiero|tienen|venden|hay)\b", t):
        return "buscar", datos
    return "desconocida", datos
