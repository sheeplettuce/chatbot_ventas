"""
catalogo.py
Acceso al catálogo de productos (SQLite). Es la ÚNICA fuente de verdad sobre
precios, existencias y promociones: el bot nunca debe inventar estos datos.
"""
import sqlite3
import unicodedata


def normalizar(texto):
    """Minúsculas y sin acentos: 'Audífonos' -> 'audifonos'."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def formato_precio(precio):
    """11999 -> '$11,999 MXN'"""
    return f"${precio:,.0f} MXN"


class Catalogo:
    def __init__(self, ruta="tienda.db"):
        self.con = sqlite3.connect(ruta, check_same_thread=False)
        self.con.row_factory = sqlite3.Row          # filas que se comportan como diccionarios

    def _lista(self, sql, parametros=()):
        return [dict(fila) for fila in self.con.execute(sql, parametros).fetchall()]

    # ------------------------------------------------------------------ consultas
    def todos(self):
        return self._lista("SELECT * FROM productos ORDER BY categoria, precio")

    def obtener(self, producto_id):
        filas = self._lista("SELECT * FROM productos WHERE id = ?", (producto_id,))
        return filas[0] if filas else None

    def categorias(self):
        return [f["categoria"] for f in self._lista(
            "SELECT categoria, COUNT(*) AS n FROM productos GROUP BY categoria ORDER BY categoria")]

    def filtrar(self, categoria=None, precio_max=None, precio_min=None, solo_disponibles=True, limite=10):
        sql, params = "SELECT * FROM productos WHERE 1=1", []
        if categoria:
            sql += " AND categoria = ?"
            params.append(categoria)
        if precio_max is not None:
            sql += " AND precio <= ?"
            params.append(precio_max)
        if precio_min is not None:
            sql += " AND precio >= ?"
            params.append(precio_min)
        if solo_disponibles:
            sql += " AND existencias > 0"
        sql += " ORDER BY precio LIMIT ?"
        params.append(limite)
        return self._lista(sql, params)

    def buscar_texto(self, consulta, limite=5):
        """Búsqueda simple por palabras (sin acentos) en nombre, descripción, categoría y etiquetas."""
        palabras = [p for p in normalizar(consulta).split() if len(p) > 2]
        resultados = []
        for producto in self.todos():
            texto = normalizar(" ".join([producto["nombre"], producto["descripcion"],
                                         producto["categoria"], producto["etiquetas"]]))
            coincidencias = sum(1 for p in palabras if p in texto)
            if coincidencias:
                resultados.append((coincidencias, producto))
        resultados.sort(key=lambda r: (-r[0], r[1]["precio"]))
        return [p for _, p in resultados[:limite]]

    # ------------------------------------------------------------------ pedidos
    def registrar_pedido(self, telefono, carrito):
        """Guarda un pedido pendiente. carrito = {producto_id: cantidad}. Devuelve el número de pedido."""
        cur = self.con.cursor()
        cur.execute("INSERT INTO pedidos (telefono, estado) VALUES (?, 'pendiente')", (telefono,))
        pedido_id = cur.lastrowid
        for producto_id, cantidad in carrito.items():
            producto = self.obtener(producto_id)
            cur.execute("INSERT INTO pedido_items VALUES (?, ?, ?, ?)",
                        (pedido_id, producto_id, cantidad, producto["precio"]))
        self.con.commit()
        return pedido_id

    # ------------------------------------------------------------------ texto
    @staticmethod
    def ficha(producto):
        """Texto corto para WhatsApp con los datos REALES del producto."""
        existencia = (f"✅ {producto['existencias']} disponibles" if producto["existencias"] > 0
                      else "❌ Agotado por ahora")
        lineas = [f"*{producto['nombre']}*",
                  producto["descripcion"],
                  f"💲 Precio: {formato_precio(producto['precio'])}",
                  existencia]
        if producto["promocion"]:
            lineas.append(f"🎁 Promoción: {producto['promocion']}")
        return "\n".join(lineas)
