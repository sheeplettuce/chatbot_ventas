"""
recomendador.py
Tres tipos de recomendación, cada una con su EXPLICACIÓN:
  1. similares():        productos parecidos (misma categoría, precio cercano, descripción parecida)
  2. por_presupuesto():  lo mejor de una categoría que cabe en el presupuesto
  3. complementarios():  reglas de asociación: "quienes compraron X también compraron Y"
"""
from collections import Counter
from itertools import combinations

from catalogo import formato_precio


class Recomendador:
    def __init__(self, catalogo, buscador=None, min_soporte=0.005, min_confianza=0.2):
        self.catalogo = catalogo
        self.buscador = buscador
        self.reglas = self.calcular_reglas(min_soporte, min_confianza)

    # ------------------------------------------------------------------ 1. similares
    def similares(self, producto_id, k=3, preferencia=None):
        """preferencia: None, "barato" (solo más baratos) o "mejor" (solo más caros/completos)."""
        base = self.catalogo.obtener(producto_id)
        if self.buscador:
            candidatos = [p for p, _ in self.buscador.similares_a(producto_id, k=k)]
        else:
            candidatos = self.catalogo.filtrar(categoria=base["categoria"], limite=50)
        resultado = []
        for p in candidatos:
            if p["id"] == base["id"] or p["existencias"] <= 0:
                continue
            if p["categoria"] != base["categoria"]:
                continue
            if preferencia == "barato" and p["precio"] >= base["precio"]:
                continue
            if preferencia == "mejor" and p["precio"] <= base["precio"]:
                continue
            diferencia = abs(p["precio"] - base["precio"]) / base["precio"]
            if diferencia > 0.6 and preferencia is None:   # precio muy distinto: otro tipo de cliente
                continue
            mas = "más barato" if p["precio"] < base["precio"] else "un poco más caro"
            resultado.append((p, f"Es de la misma categoría y {mas} ({formato_precio(p['precio'])})."))
            if len(resultado) == k:
                break
        return resultado

    # ------------------------------------------------------------------ 2. por presupuesto
    def por_presupuesto(self, categoria, presupuesto, k=3):
        opciones = self.catalogo.filtrar(categoria=categoria, precio_max=presupuesto, limite=50)
        opciones.sort(key=lambda p: -p["precio"])     # lo más completo que cabe en el presupuesto
        return [(p, f"Cabe en tu presupuesto de {formato_precio(presupuesto)}.") for p in opciones[:k]]

    # ------------------------------------------------------------------ 3. reglas de asociación
    def calcular_reglas(self, min_soporte, min_confianza):
        """
        Analiza el historial de pedidos y calcula, para cada par de productos (A, B):
          soporte(A,B)   = % de pedidos que contienen A y B
          confianza(A→B) = de los pedidos con A, % que también tienen B
          lift(A→B)      = confianza / % de pedidos con B  (lift > 1: se compran juntos más de lo normal)
        """
        canastas = {}
        for pedido_id, producto_id in self.catalogo.con.execute(
                "SELECT pedido_id, producto_id FROM pedido_items"):
            canastas.setdefault(pedido_id, set()).add(producto_id)
        n = len(canastas) or 1
        cuenta, pares = Counter(), Counter()
        for productos in canastas.values():
            cuenta.update(productos)
            pares.update(combinations(sorted(productos), 2))

        reglas = {}
        for (a, b), juntos in pares.items():
            soporte = juntos / n
            if soporte < min_soporte:
                continue
            for x, y in ((a, b), (b, a)):
                confianza = juntos / cuenta[x]
                lift = confianza / (cuenta[y] / n)
                if confianza >= min_confianza and lift > 1:
                    reglas.setdefault(x, []).append((y, confianza, lift))
        for x in reglas:
            reglas[x].sort(key=lambda r: -r[1])
        return reglas

    def complementarios(self, producto_id, k=3):
        resultado = []
        for otro_id, confianza, lift in self.reglas.get(producto_id, []):
            p = self.catalogo.obtener(otro_id)
            if p and p["existencias"] > 0:
                resultado.append((p, f"El {confianza:.0%} de quienes compraron este producto también se llevaron este."))
            if len(resultado) == k:
                break
        return resultado
