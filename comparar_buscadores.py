"""
comparar_buscadores.py  (Fase 4)
Compara la búsqueda por PALABRAS (TF-IDF) con la búsqueda por SIGNIFICADO (embeddings de Ollama).
Uso:  python comparar_buscadores.py
"""
import ollama_cliente
from buscador import Buscador
from catalogo import Catalogo, formato_precio

CONSULTAS = [
    "algo para respaldar mis fotos",
    "quiero escuchar música en el gimnasio",
    "para que mi internet llegue a mi cuarto",
    "una compu ligera para la universidad",
    "teclado para escribir en mi tablet",
]

catalogo = Catalogo()
buscadores = {"PALABRAS (TF-IDF)": Buscador(catalogo, modo="tfidf")}
if ollama_cliente.disponible():
    buscadores["SIGNIFICADO (embeddings)"] = Buscador(catalogo, modo="embeddings")
else:
    print("⚠️ Ollama no está disponible: solo se mostrará la búsqueda por palabras.\n")

for consulta in CONSULTAS:
    print(f"🔎 «{consulta}»")
    for nombre, buscador in buscadores.items():
        resultados = buscador.buscar(consulta, k=3, minimo=0.0)
        print(f"   {nombre}:")
        for producto, similitud in resultados:
            print(f"      {similitud:.2f}  {producto['nombre']} ({formato_precio(producto['precio'])})")
    print()
