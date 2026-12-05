"""
app.py
Servidor web del chatbot (FastAPI):
  GET  /              -> simulador de chat tipo WhatsApp (para desarrollar sin cuenta de Meta)
  POST /api/chat      -> el simulador envía aquí los mensajes
  GET  /webhook       -> verificación del webhook por parte de Meta
  POST /webhook       -> mensajes reales de WhatsApp
Ejecutar:  uvicorn app:app --reload
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

load_dotenv()                                    # lee las variables del archivo .env

import ollama_cliente  # noqa: E402  (después de load_dotenv para que lea la configuración)
import whatsapp  # noqa: E402
from bot import BotVentas  # noqa: E402
from catalogo import Catalogo  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bot")


def activo(nombre):
    return os.environ.get(nombre, "no").lower() in {"si", "sí", "true", "1", "yes"}


def crear_bot():
    """Arma el bot con las piezas activadas en el archivo .env."""
    catalogo = Catalogo(os.environ.get("RUTA_BD", "tienda.db"))
    buscador = recomendador = redactor = None
    hay_ollama = ollama_cliente.disponible()
    if activo("USAR_BUSCADOR"):
        from buscador import Buscador
        modo = "embeddings" if activo("USAR_EMBEDDINGS") and hay_ollama else "tfidf"
        buscador = Buscador(catalogo, modo=modo)
        log.info("Buscador activado (modo %s)", modo)
    if activo("USAR_RECOMENDADOR"):
        from recomendador import Recomendador
        recomendador = Recomendador(catalogo, buscador)
        log.info("Recomendador activado (%d productos con reglas de asociación)", len(recomendador.reglas))
    if activo("USAR_LLM"):
        if hay_ollama:
            from redactor import Redactor
            redactor = Redactor()
            log.info("LLM activado (%s)", redactor.modelo)
        else:
            log.warning("USAR_LLM=si pero Ollama no responde: se usarán plantillas")
    return BotVentas(catalogo, buscador=buscador, recomendador=recomendador, redactor=redactor)


app = FastAPI(title="Chatbot de ventas TecnoAgs")
bot = crear_bot()
procesados = set()                               # ids de mensajes ya atendidos (Meta puede reenviarlos)


# ---------------------------------------------------------------- simulador
class MensajeSimulador(BaseModel):
    telefono: str = "5214490000000"
    texto: str


@app.get("/")
def simulador():
    return FileResponse(Path(__file__).parent / "static" / "simulador.html")


@app.post("/api/chat")
def chat(mensaje: MensajeSimulador):
    return {"respuestas": bot.procesar(mensaje.telefono, mensaje.texto)}


# ---------------------------------------------------------------- WhatsApp
@app.get("/webhook")
def verificar_webhook(request: Request):
    """Meta llama a esta ruta UNA vez al configurar el webhook. Respondemos el 'challenge' si el token coincide."""
    p = request.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == os.environ.get("WHATSAPP_VERIFY_TOKEN"):
        return PlainTextResponse(p.get("hub.challenge", ""))
    raise HTTPException(status_code=403, detail="Token de verificación incorrecto")


def atender(mensaje):
    respuestas = bot.procesar(mensaje["telefono"], mensaje["texto"])
    for r in respuestas:
        try:
            whatsapp.enviar(r, mensaje["telefono"], os.environ["WHATSAPP_TOKEN"],
                            os.environ["WHATSAPP_PHONE_NUMBER_ID"])
        except Exception as e:                    # no tiramos el servidor si falla un envío
            log.error("No se pudo enviar el mensaje: %s", e)


@app.post("/webhook")
async def recibir_webhook(request: Request, tareas: BackgroundTasks):
    cuerpo = await request.body()
    secreto = os.environ.get("WHATSAPP_APP_SECRET")
    if secreto and not whatsapp.validar_firma(cuerpo, request.headers.get("X-Hub-Signature-256"), secreto):
        raise HTTPException(status_code=401, detail="Firma inválida")
    for mensaje in whatsapp.extraer_mensajes(await request.json()):
        if mensaje["id"] in procesados:
            continue
        procesados.add(mensaje["id"])
        log.info("Mensaje de ***%s: %s", mensaje["telefono"][-4:], mensaje["texto"][:60])
        tareas.add_task(atender, mensaje)        # respondemos 200 de inmediato y atendemos después
    return {"status": "ok"}
