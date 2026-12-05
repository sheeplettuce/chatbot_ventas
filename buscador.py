"""
buscador.py
Búsqueda de productos a partir de frases en lenguaje natural.

Dos modos:
  - "tfidf":      búsqueda por PALABRAS (scikit-learn). Rápida, no necesita Ollama.
  - "embeddings": búsqueda por SIGNIFICADO con vectores de Ollama (embeddinggemma).
                  Entiende que "algo para escuchar música" se relaciona con "audífonos".
"""
import hashlib
import json
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

import ollama_cliente
from catalogo import normalizar


def texto_producto(p):
    """Texto que representa a cada producto dentro del buscador."""
    return f"{p['nombre']}. Categoría: {p['categoria']}. {p['descripcion']} Etiquetas: {p['etiquetas']}"


class Buscador:
    def __init__(self, catalogo, modo="tfidf", archivo_cache="embeddings.npz"):
        self.catalogo = catalogo
        self.productos = catalogo.todos()
        self.modo = modo
        textos = [texto_producto(p) for p in self.productos]
        if modo == "embeddings":
            self.matriz = self._cargar_o_calcular(textos, archivo_cache)
        else:
            self.vectorizador = TfidfVectorizer(preprocessor=normalizar, ngram_range=(1, 2), sublinear_tf=True)
            self.matriz = self.vectorizador.fit_transform(textos).toarray()
            self.matriz /= np.linalg.norm(self.matriz, axis=1, keepdims=True) + 1e-9

    def _cargar_o_calcular(self, textos, archivo):
        """Los embeddings tardan en calcularse: los guardamos en disco y solo se recalculan si cambia el catálogo."""
        huella = hashlib.md5(json.dumps(textos).encode()).hexdigest()
        if os.path.exists(archivo):
            guardado = np.load(archivo)
            if str(guardado["huella"]) == huella:
                return guardado["matriz"]
        print(f"Calculando embeddings de {len(textos)} productos con Ollama...")
        matriz = np.array(ollama_cliente.embed(textos), dtype=np.float32)
        np.savez(archivo, matriz=matriz, huella=huella)
        return matriz

    def vector_consulta(self, consulta):
        if self.modo == "embeddings":
            return np.array(ollama_cliente.embed([consulta])[0], dtype=np.float32)
        v = self.vectorizador.transform([consulta]).toarray()[0]
        return v / (np.linalg.norm(v) + 1e-9)

    def buscar(self, consulta, k=5, categoria=None, precio_max=None, minimo=0.05):
        """Devuelve [(producto, similitud)] ordenados de más a menos parecido."""
        similitudes = self.matriz @ self.vector_consulta(consulta)      # similitud coseno (vectores normalizados)
        resultados = []
        for i in np.argsort(-similitudes):
            p = self.productos[i]
            if similitudes[i] < minimo:
                break
            if categoria and p["categoria"] != categoria:
                continue
            if precio_max is not None and p["precio"] > precio_max:
                continue
            if p["existencias"] <= 0:
                continue
            resultados.append((p, float(similitudes[i])))
            if len(resultados) == k:
                break
        return resultados

    def similares_a(self, producto_id, k=3):
        """Productos con la descripción más parecida a la de un producto dado."""
        i = next(j for j, p in enumerate(self.productos) if p["id"] == producto_id)
        similitudes = self.matriz @ self.matriz[i]
        orden = [j for j in np.argsort(-similitudes) if j != i]
        return [(self.productos[j], float(similitudes[j])) for j in orden[:k * 3]]
