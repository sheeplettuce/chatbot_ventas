"""
whatsapp.py
Conexión con la API oficial de WhatsApp (WhatsApp Business Platform / Cloud API de Meta):
  - validar_firma():     comprueba que el mensaje realmente viene de Meta
  - extraer_mensajes():  saca (teléfono, texto) del JSON que envía Meta al webhook
  - enviar():            convierte nuestras respuestas al formato de WhatsApp y las envía
"""
import hashlib
import hmac
import os

import requests

VERSION_API = os.environ.get("WHATSAPP_API_VERSION", "v23.0")


def validar_firma(cuerpo: bytes, firma: str | None, app_secret: str) -> bool:
    """
    Meta firma cada POST con HMAC-SHA256 usando el "App Secret" de tu app.
    La cabecera X-Hub-Signature-256 trae "sha256=<firma>". Si no coincide, alguien más envió la petición.
    """
    if not firma or not firma.startswith("sha256="):
        return False
    esperada = hmac.new(app_secret.encode(), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, firma.removeprefix("sha256="))


def extraer_mensajes(payload: dict):
    """
    Devuelve una lista de diccionarios {"id", "telefono", "texto", "nombre"} con los mensajes entrantes.
    Para los botones y listas usamos el "id" del botón (por ejemplo "agregar:12").
    Ignora las notificaciones de estado (enviado, entregado, leído).
    """
    mensajes = []
    for entrada in payload.get("entry", []):
        for cambio in entrada.get("changes", []):
            valor = cambio.get("value", {})
            nombres = {c["wa_id"]: c.get("profile", {}).get("name", "") for c in valor.get("contacts", [])}
            for m in valor.get("messages", []):
                tipo = m.get("type")
                if tipo == "text":
                    contenido = m["text"]["body"]
                elif tipo == "interactive":
                    interactivo = m["interactive"]
                    contenido = interactivo.get(interactivo["type"], {}).get("id", "")   # button_reply o list_reply
                elif tipo == "button":                   # respuesta a botón de una plantilla
                    contenido = m["button"].get("payload") or m["button"].get("text", "")
                else:
                    contenido = ""                       # audio, imagen, ubicación...: no soportados aún
                mensajes.append({"id": m["id"], "telefono": m["from"], "texto": contenido,
                                 "nombre": nombres.get(m["from"], "")})
    return mensajes


def a_formato_whatsapp(respuesta: dict, telefono: str) -> dict:
    """Convierte una respuesta del bot al JSON que espera la API de WhatsApp."""
    base = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": telefono}
    if respuesta["tipo"] == "botones":
        return {**base, "type": "interactive", "interactive": {
            "type": "button",
            "body": {"text": respuesta["texto"][:1024]},
            "action": {"buttons": [{"type": "reply", "reply": {"id": b["id"], "title": b["titulo"][:20]}}
                                   for b in respuesta["botones"][:3]]}}}
    if respuesta["tipo"] == "lista" and respuesta["filas"]:
        return {**base, "type": "interactive", "interactive": {
            "type": "list",
            "body": {"text": respuesta["texto"][:1024]},
            "action": {"button": respuesta.get("boton", "Ver opciones")[:20],
                       "sections": [{"title": "Opciones", "rows": [
                           {"id": f["id"], "title": f["titulo"][:24], "description": f["descripcion"][:72]}
                           for f in respuesta["filas"][:10]]}]}}}
    return {**base, "type": "text", "text": {"body": respuesta["texto"][:4096]}}


def enviar(respuesta: dict, telefono: str, token: str, phone_number_id: str, timeout=15):
    """Envía una respuesta por la Cloud API. Devuelve el JSON de Meta (o lanza un error)."""
    url = f"https://graph.facebook.com/{VERSION_API}/{phone_number_id}/messages"
    r = requests.post(url, json=a_formato_whatsapp(respuesta, telefono),
                      headers={"Authorization": f"Bearer {token}"}, timeout=timeout)
    if r.status_code >= 400:
        raise RuntimeError(f"WhatsApp respondió {r.status_code}: {r.text[:300]}")
    return r.json()
