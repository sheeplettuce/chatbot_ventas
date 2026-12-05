"""
bot.py
El "cerebro" del chatbot: recibe un mensaje, detecta la intención, consulta las
herramientas (catálogo, buscador, recomendador) y arma la respuesta.

Las piezas opcionales se conectan al crear el bot:
    BotVentas(catalogo)                                   -> solo reglas (Fase 3)
    BotVentas(catalogo, buscador=...)                     -> + búsqueda semántica (Fase 4)
    BotVentas(catalogo, buscador=..., redactor=...)       -> + LLM con RAG (Fase 5)
    BotVentas(..., recomendador=...)                      -> + recomendaciones (Fase 6)

Cada respuesta es un diccionario:
    {"tipo": "texto",   "texto": "..."}
    {"tipo": "botones", "texto": "...", "botones": [{"id": "...", "titulo": "..."}]}      (máx. 3)
    {"tipo": "lista",   "texto": "...", "boton": "Ver opciones", "filas": [{"id", "titulo", "descripcion"}]}
"""
import re
import time
from dataclasses import dataclass, field

from catalogo import Catalogo, formato_precio, normalizar
from intenciones import detectar_categoria, detectar_intencion, extraer_opcion

PALABRAS_GENERICAS = {"laptop", "mouse", "teclado", "audifonos", "monitor", "memoria", "disco", "mochila",
                      "pulgadas", "para", "con", "de", "inalambrico", "gamer", "usb", "tableta", "cable",
                      "impresora", "webcam", "microfono", "funda", "soporte", "base", "pack", "full"}
MINUTOS_SESION = 30


@dataclass
class Sesion:
    """Lo que el bot recuerda de cada cliente (por número de teléfono)."""
    historial: list = field(default_factory=list)       # últimos mensajes [{"role", "content"}]
    resultados: list = field(default_factory=list)      # ids de la última lista mostrada (para "el 2")
    producto_actual: int | None = None                  # el producto del que se está hablando
    carrito: dict = field(default_factory=dict)         # {producto_id: cantidad}
    modo_humano: bool = False                           # True: la conversación pasó a un asesor
    ultima_actividad: float = field(default_factory=time.time)


def texto(t):
    return {"tipo": "texto", "texto": t}


def botones(t, opciones):
    return {"tipo": "botones", "texto": t,
            "botones": [{"id": i, "titulo": titulo[:20]} for i, titulo in opciones[:3]]}


def lista(t, productos, boton="Ver opciones"):
    filas = [{"id": f"detalle:{p['id']}", "titulo": p["nombre"][:24],
              "descripcion": f"{formato_precio(p['precio'])} · {p['categoria']}"[:72]} for p in productos[:10]]
    return {"tipo": "lista", "texto": t, "boton": boton, "filas": filas}


class BotVentas:
    def __init__(self, catalogo: Catalogo, buscador=None, recomendador=None, redactor=None):
        self.catalogo = catalogo
        self.buscador = buscador
        self.recomendador = recomendador
        self.redactor = redactor
        self.sesiones = {}
        self._preparar_nombres()

    # ================================================================== entrada principal
    def procesar(self, telefono, mensaje):
        """Recibe el mensaje de un cliente y devuelve una lista de respuestas."""
        sesion = self._sesion(telefono)
        mensaje = (mensaje or "").strip()[:500]          # límite de longitud: protección básica
        if not mensaje:
            return [texto("Por ahora solo puedo leer mensajes de texto 🙂")]

        if sesion.modo_humano:                           # un asesor humano atiende esta conversación
            if normalizar(mensaje) in {"bot", "asistente", "menu"}:
                sesion.modo_humano = False
                return [texto("¡Listo! Volviste con el asistente automático 🤖. ¿Qué buscas?")]
            return []

        intencion, datos = detectar_intencion(mensaje)
        if mensaje.startswith("cat:"):
            intencion, datos = "buscar", {"categoria": mensaje[4:], "presupuesto": None}
        manejador = getattr(self, f"_{intencion}", self._desconocida)
        respuestas = manejador(sesion, mensaje, datos)

        sesion.historial.append({"role": "user", "content": mensaje})
        sesion.historial.append({"role": "assistant", "content": respuestas[0]["texto"] if respuestas else ""})
        sesion.historial = sesion.historial[-8:]
        return respuestas

    def _sesion(self, telefono):
        sesion = self.sesiones.get(telefono)
        if sesion is None or time.time() - sesion.ultima_actividad > MINUTOS_SESION * 60:
            carrito = sesion.carrito if sesion else {}   # el carrito sobrevive aunque expire la sesión
            sesion = self.sesiones[telefono] = Sesion(carrito=carrito)
        sesion.ultima_actividad = time.time()
        return sesion

    # ================================================================== utilidades
    def _preparar_nombres(self):
        """Palabras "distintivas" de cada producto (aparecen en pocos nombres) para reconocerlo en el texto."""
        conteo = {}
        self.palabras_producto, self.categoria_producto = {}, {}
        for p in self.catalogo.todos():
            self.categoria_producto[p["id"]] = p["categoria"]
            palabras = {w for w in re.findall(r"[a-z0-9-]+", normalizar(p["nombre"]))
                        if len(w) > 2 and w not in PALABRAS_GENERICAS}
            self.palabras_producto[p["id"]] = palabras
            for w in palabras:
                conteo[w] = conteo.get(w, 0) + 1
        self.distintivas = {w for w, n in conteo.items() if n <= 2}

    def productos_mencionados(self, mensaje):
        """Productos cuyo nombre se menciona en el mensaje (p. ej. 'macbook', 'ecotank', 'k380')."""
        palabras = set(re.findall(r"[a-z0-9-]+", normalizar(mensaje)))
        categoria = detectar_categoria(mensaje)          # "impresora epson" -> prefiere la impresora a la tinta
        puntajes = []
        for pid, nombre in self.palabras_producto.items():
            comunes = palabras & nombre
            if comunes & self.distintivas or len(comunes) >= 2:
                bonus = 0.5 if self.categoria_producto[pid] == categoria else 0
                puntajes.append((len(comunes) + bonus, pid))
        puntajes.sort(reverse=True)
        return [pid for _, pid in puntajes]

    def _producto_de(self, sesion, mensaje, datos):
        """¿De qué producto habla el cliente? Por id, por número de opción, por nombre o por contexto."""
        if datos.get("producto_id"):
            return self.catalogo.obtener(datos["producto_id"])
        opcion = datos.get("opcion") or extraer_opcion(mensaje)
        if opcion and 1 <= opcion <= len(sesion.resultados):
            return self.catalogo.obtener(sesion.resultados[opcion - 1])
        mencionados = self.productos_mencionados(mensaje)
        if mencionados:
            return self.catalogo.obtener(mencionados[0])
        if sesion.producto_actual:
            return self.catalogo.obtener(sesion.producto_actual)
        return None

    def _redactar(self, sesion, mensaje, datos, plantilla):
        """Si hay LLM, redacta con él; si no, usa la plantilla (que siempre tiene los datos correctos)."""
        if self.redactor is None:
            return plantilla
        return self.redactor.redactar(mensaje, datos, plantilla, sesion.historial)

    def _lista_numerada(self, productos):
        return "\n".join(f"{i}. {p['nombre']} — {formato_precio(p['precio'])}"
                         + (f" 🎁 {p['promocion']}" if p["promocion"] else "")
                         for i, p in enumerate(productos, start=1))

    def _datos_productos(self, productos):
        return "\n".join(f"{i}. {p['nombre']} | {formato_precio(p['precio'])} | existencias: {p['existencias']}"
                         f" | {p['descripcion']}" + (f" | promoción: {p['promocion']}" if p["promocion"] else "")
                         for i, p in enumerate(productos, start=1))

    # ================================================================== intenciones
    def _saludo(self, sesion, mensaje, datos):
        return [botones("¡Hola! 👋 Soy el asistente virtual de *TecnoAgs*.\n"
                        "Te ayudo con precios, existencias, recomendaciones y tu pedido. ¿Qué estás buscando hoy?\n\n"
                        "🔒 Al continuar aceptas nuestro aviso de privacidad: "
                        "https://tecnoags.example/privacidad",
                        [("menu", "Ver categorías"), ("carrito", "Mi carrito"), ("humano", "Hablar con asesor")])]

    def _menu(self, sesion, mensaje, datos):
        filas = [{"id": f"cat:{c}", "titulo": c[:24], "descripcion": "Ver productos"}
                 for c in self.catalogo.categorias()[:10]]
        return [{"tipo": "lista", "texto": "Estas son nuestras categorías. También puedes escribirme lo que "
                 "buscas, por ejemplo: *audífonos para hacer ejercicio de menos de 2 mil*.",
                 "boton": "Categorías", "filas": filas}]

    def _buscar(self, sesion, mensaje, datos):
        categoria, presupuesto = datos.get("categoria"), datos.get("presupuesto")
        if mensaje.startswith("cat:"):                    # el cliente eligió una categoría de la lista
            productos = self.catalogo.filtrar(categoria=categoria, limite=8)
        elif self.buscador:
            productos = [p for p, _ in self.buscador.buscar(mensaje, k=5, categoria=categoria, precio_max=presupuesto)]
            if not productos and categoria:              # la frase no ayudó: mostramos la categoría
                productos = self.catalogo.filtrar(categoria=categoria, precio_max=presupuesto, limite=5)
        elif categoria or presupuesto:
            productos = self.catalogo.filtrar(categoria=categoria, precio_max=presupuesto, limite=5)
        else:
            productos = self.catalogo.buscar_texto(mensaje)

        if not productos:
            extra = f" de menos de {formato_precio(presupuesto)}" if presupuesto else ""
            return [botones(f"No encontré productos{extra} que coincidan con tu búsqueda 😕. "
                            "¿Quieres ver las categorías o hablar con un asesor?",
                            [("menu", "Ver categorías"), ("humano", "Hablar con asesor")])]

        sesion.resultados = [p["id"] for p in productos]
        sesion.producto_actual = None
        plantilla = (f"Encontré estas opciones:\n{self._lista_numerada(productos)}\n\n"
                     "Responde con el *número* para ver detalles o elige en la lista 👇")
        respuesta = self._redactar(sesion, mensaje, self._datos_productos(productos), plantilla)
        return [lista(respuesta, productos)]

    def _detalle(self, sesion, mensaje, datos):
        producto = self._producto_de(sesion, mensaje, datos)
        if producto is None:
            return [texto("¿Cuál producto te interesa? Escríbeme su nombre o el número de la lista.")]
        sesion.producto_actual = producto["id"]
        ficha = self.catalogo.ficha(producto)
        respuesta = self._redactar(sesion, mensaje, ficha, ficha)
        return [botones(respuesta, [(f"agregar:{producto['id']}", "Agregar al carrito"),
                                    (f"similares:{producto['id']}", "Ver similares"),
                                    (f"complementos:{producto['id']}", "Complementos")])]

    def _precio(self, sesion, mensaje, datos):
        if datos.get("categoria") and not self.productos_mencionados(mensaje) and not datos.get("opcion"):
            return self._buscar(sesion, mensaje, datos)  # "¿cuánto cuestan los monitores?"
        return self._detalle(sesion, mensaje, datos)

    def _comparar(self, sesion, mensaje, datos):
        numeros = [int(n) for n in re.findall(r"\b(\d{1,2})\b", mensaje)]
        ids = [sesion.resultados[n - 1] for n in numeros if 1 <= n <= len(sesion.resultados)]
        ids += [i for i in self.productos_mencionados(mensaje) if i not in ids]
        if len(ids) < 2:
            return [texto("Para comparar dime dos productos, por ejemplo: *compara 1 y 2* (de la última lista) "
                          "o *compara la MacBook Air y la Lenovo IdeaPad*.")]
        a, b = (self.catalogo.obtener(i) for i in ids[:2])
        diferencia = abs(a["precio"] - b["precio"])
        barato = a if a["precio"] < b["precio"] else b
        plantilla = (f"*Comparación*\n\n1️⃣ {self.catalogo.ficha(a)}\n\n2️⃣ {self.catalogo.ficha(b)}\n\n"
                     f"💡 *{barato['nombre']}* es más barato por {formato_precio(diferencia)}.")
        sesion.resultados = [a["id"], b["id"]]
        return [texto(self._redactar(sesion, mensaje, plantilla, plantilla))]

    def _recomendar(self, sesion, mensaje, datos):
        t = normalizar(mensaje)
        base = self._producto_de(sesion, mensaje, {k: v for k, v in datos.items() if k != "opcion"})
        mencionado = bool(self.productos_mencionados(mensaje))
        if base and (re.search(r"complement|accesorio|combina|que mas", t)
                     or (mencionado and re.search(r"\bpara (el|la|mi|mis|los|las)\b", t))):
            return self._complementos(sesion, mensaje, {"producto_id": base["id"]})
        if base and re.search(r"parecid|similar|otra opcion|alternativa|mas barat|mas economic|mejor", t):
            return self._similares(sesion, mensaje, {"producto_id": base["id"]})
        if datos.get("categoria"):
            if self.recomendador and datos.get("presupuesto"):
                opciones = self.recomendador.por_presupuesto(datos["categoria"], datos["presupuesto"])
                return self._mostrar_recomendaciones(sesion, mensaje, opciones, "Te recomiendo:")
            return self._buscar(sesion, mensaje, datos)
        if base:
            return self._complementos(sesion, mensaje, {"producto_id": base["id"]})
        return [texto("¡Con gusto te recomiendo algo! 😊 Dime *qué tipo de producto* buscas, *para qué lo usarás* "
                      "y tu *presupuesto*. Por ejemplo: *una laptop para la escuela de menos de 10 mil*.")]

    def _similares(self, sesion, mensaje, datos):
        if not self.recomendador:
            return [texto("Las recomendaciones todavía no están activadas.")]
        base = self.catalogo.obtener(datos["producto_id"])
        sesion.producto_actual = base["id"]
        t = normalizar(mensaje)
        preferencia = "barato" if re.search(r"barat|economic", t) else "mejor" if re.search(r"mejor|potente|mas caro", t) else None
        titulo = {"barato": "Opciones más económicas que", "mejor": "Opciones más completas que"}.get(
            preferencia, "Opciones parecidas a")
        return self._mostrar_recomendaciones(sesion, mensaje, self.recomendador.similares(base["id"], preferencia=preferencia),
                                             f"{titulo} *{base['nombre']}*:")

    def _complementos(self, sesion, mensaje, datos):
        if not self.recomendador:
            return [texto("Las recomendaciones todavía no están activadas.")]
        base = self.catalogo.obtener(datos["producto_id"])
        sesion.producto_actual = base["id"]
        opciones = self.recomendador.complementarios(base["id"])
        if not opciones:                                  # sin historial suficiente: ofrecemos alternativas
            return self._mostrar_recomendaciones(
                sesion, mensaje, self.recomendador.similares(base["id"]),
                f"Aún no tengo datos de qué se compra junto con *{base['nombre']}*, "
                "pero estas opciones son parecidas:")
        return self._mostrar_recomendaciones(sesion, mensaje, opciones, f"Para acompañar tu *{base['nombre']}*:")

    def _mostrar_recomendaciones(self, sesion, mensaje, opciones, titulo):
        if not opciones:
            return [botones("Por ahora no tengo una buena recomendación para eso 🤔. ¿Te ayudo con otra cosa?",
                            [("menu", "Ver categorías"), ("humano", "Hablar con asesor")])]
        productos = [p for p, _ in opciones]
        sesion.resultados = [p["id"] for p in productos]
        lineas = [f"{i}. {p['nombre']} — {formato_precio(p['precio'])}\n   _{motivo}_"
                  for i, (p, motivo) in enumerate(opciones, start=1)]
        plantilla = f"{titulo}\n" + "\n".join(lineas) + "\n\nResponde con el *número* para ver detalles."
        datos = self._datos_productos(productos) + "\nMotivos: " + " ".join(m for _, m in opciones)
        return [lista(self._redactar(sesion, mensaje, datos, plantilla), productos)]

    # ------------------------------------------------------------------ carrito y pedido
    def _agregar(self, sesion, mensaje, datos):
        producto = self._producto_de(sesion, mensaje, datos)
        if producto is None:
            return [texto("¿Qué producto quieres agregar? Escríbeme su nombre o el número de la lista.")]
        m = re.search(r"\b(\d{1,2})\s*(piezas|pzas|unidades|de esos|de esas)\b", normalizar(mensaje))
        cantidad = int(m.group(1)) if m else 1
        en_carrito = sesion.carrito.get(producto["id"], 0)
        if en_carrito + cantidad > producto["existencias"]:
            return [texto(f"Lo siento, solo tenemos {producto['existencias']} piezas de *{producto['nombre']}* 😕.")]
        sesion.carrito[producto["id"]] = en_carrito + cantidad
        sesion.producto_actual = producto["id"]
        return [botones(f"🛒 Agregué {cantidad} × *{producto['nombre']}* ({formato_precio(producto['precio'])}) "
                        "a tu carrito.",
                        [("carrito", "Ver carrito"), ("menu", "Seguir comprando"), ("confirmar", "Confirmar pedido")])]

    def _resumen_carrito(self, carrito):
        lineas, total = [], 0
        for pid, cantidad in carrito.items():
            p = self.catalogo.obtener(pid)
            subtotal = p["precio"] * cantidad
            total += subtotal
            lineas.append(f"• {cantidad} × {p['nombre']} = {formato_precio(subtotal)}")
        return "\n".join(lineas), total

    def _ver_carrito(self, sesion, mensaje, datos):
        if not sesion.carrito:
            return [botones("Tu carrito está vacío 🛒.", [("menu", "Ver categorías")])]
        detalle, total = self._resumen_carrito(sesion.carrito)
        return [botones(f"*Tu carrito*\n{detalle}\n\n*Total: {formato_precio(total)}*",
                        [("confirmar", "Confirmar pedido"), ("vaciar_carrito", "Vaciar carrito"),
                         ("menu", "Seguir comprando")])]

    def _vaciar_carrito(self, sesion, mensaje, datos):
        sesion.carrito.clear()
        return [texto("Listo, vacié tu carrito 🗑️.")]

    def _confirmar(self, sesion, mensaje, datos):
        if not sesion.carrito:
            return [texto("Tu carrito está vacío. Primero agrega algún producto 🙂.")]
        detalle, total = self._resumen_carrito(sesion.carrito)
        numero = self.catalogo.registrar_pedido(sesion_telefono(self, sesion), dict(sesion.carrito))
        sesion.carrito.clear()
        return [texto(f"✅ *Pedido #{numero} registrado*\n{detalle}\n*Total: {formato_precio(total)}*\n\n"
                      "Un asesor te escribirá en breve para confirmar el pago y la entrega. ¡Gracias por tu compra! 🙌")]

    # ------------------------------------------------------------------ otras
    def _humano(self, sesion, mensaje, datos):
        sesion.modo_humano = True
        return [texto("👩‍💼 Te comunico con un asesor. En horario de atención (lun a sáb, 9:00 a 19:00) "
                      "te responderá en unos minutos. Escribe *bot* si quieres volver al asistente.")]

    def _agradecimiento(self, sesion, mensaje, datos):
        return [texto("¡Con gusto! 😊 ¿Te ayudo con algo más?")]

    def _despedida(self, sesion, mensaje, datos):
        return [texto("¡Gracias por escribir a TecnoAgs! 👋 Aquí estaré cuando me necesites.")]

    def _desconocida(self, sesion, mensaje, datos):
        if self.buscador:                                 # quizá describe un producto con otras palabras
            resultados = self.buscador.buscar(mensaje, k=5, minimo=0.25)
            if resultados:
                return self._buscar(sesion, mensaje, datos)
        return [botones("No estoy seguro de haberte entendido 🤔. Puedo ayudarte con *precios*, "
                        "*recomendaciones* y *pedidos* de productos de tecnología.",
                        [("menu", "Ver categorías"), ("humano", "Hablar con asesor")])]


def sesion_telefono(bot, sesion):
    """Busca el teléfono al que pertenece una sesión (para registrar el pedido)."""
    return next((tel for tel, s in bot.sesiones.items() if s is sesion), "desconocido")
