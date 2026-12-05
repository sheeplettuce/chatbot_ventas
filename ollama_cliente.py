"""
ollama_cliente.py
Cliente mínimo para la API local de Ollama (http://localhost:11434).
  - chat():  conversa con un modelo de lenguaje (LLM)
  - embed(): convierte textos en vectores (embeddings)
"""
import os

import requests

URL_OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODELO_CHAT = os.environ.get("OLLAMA_MODELO", "qwen3:4b")
MODELO_EMBED = os.environ.get("OLLAMA_EMBED", "embeddinggemma")


class OllamaNoDisponible(Exception):
    """Ollama no está instalado, no está corriendo o no tiene el modelo descargado."""


def _post(ruta, cuerpo, timeout):
    try:
        r = requests.post(f"{URL_OLLAMA}{ruta}", json=cuerpo, timeout=timeout)
    except requests.RequestException as e:
        raise OllamaNoDisponible(f"No hay conexión con Ollama en {URL_OLLAMA}: {e}") from e
    if r.status_code != 200:
        raise OllamaNoDisponible(f"Ollama respondió {r.status_code}: {r.text[:200]}")
    return r.json()


def chat(mensajes, modelo=MODELO_CHAT, temperatura=0.3, timeout=60):
    """
    mensajes = [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]
    Devuelve el texto de la respuesta.
    """
    datos = _post("/api/chat", {
        "model": modelo,
        "messages": mensajes,
        "stream": False,
        "think": False,                       # sin "razonamiento" visible: respuestas directas y rápidas
        "options": {"temperature": temperatura, "num_predict": 300},
    }, timeout)
    return datos["message"]["content"].strip()


def embed(textos, modelo=MODELO_EMBED, timeout=120):
    """Recibe una lista de textos y devuelve una lista de vectores (ya normalizados por Ollama)."""
    datos = _post("/api/embed", {"model": modelo, "input": textos}, timeout)
    return datos["embeddings"]


def disponible():
    try:
        requests.get(f"{URL_OLLAMA}/api/tags", timeout=3).raise_for_status()
        return True
    except requests.RequestException:
        return False
