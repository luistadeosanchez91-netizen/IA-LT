import flet as ft
import urllib.request
import json
import ssl

BIN_ID = "6b28a7bb1b791d55a101e024"
JSONBIN_KEY = "$2a$10$eYzG6kWaLDNJxqqePoPJkeMyKGKi1UMztUNMWKLVLWEgN3XrkPL5S"
GROQ_KEY = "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"

JSONBIN_KEY = "".join(c for c in JSONBIN_KEY if 32 <= ord(c) <= 126).strip()
GROQ_KEY = "".join(c for c in GROQ_KEY if 32 <= ord(c) <= 126).strip()

URL_NUBE = "https://api." + "jsonbin.io/v3/b/" + BIN_ID
URL_IA = "https://openrouter." + "ai" + "/api/v1/chat/completions"
SSL_CTX = ssl._create_unverified_context()

def leer_diccionario():
    req = urllib.request.Request(URL_NUBE, headers={"X-Master-Key": JSONBIN_KEY})
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))["record"]
        if "jergas" not in data:
            data["jergas"] = {"btw": "por cierto"}
        return data

def guardar_diccionario(datos):
    cuerpo = json.dumps(datos).encode("utf-8")
    req = urllib.request.Request(
        URL_NUBE,
        data=cuerpo,
        headers={"X-Master-Key": JSONBIN_KEY, "Content-Type": "application/json"},
        method="PUT"
    )
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=10) as resp:
        return resp.status == 200

def preguntar_ia(mensaje, historial, jergas):
    glosario = "\n".join([f"- '{k}' significa: {v}" for k, v in jergas.items()])
    sistema = (
        "Eres IA LT, un asistente personal amigable que habla español natural. "
        "Usa este diccionario de expresiones personales que el usuario te ha enseñado:\n"
        f"{glosario}"
    )
    mensajes_api = [{"role": "system", "content": sistema}] + historial[-8:] + [{"role": "user", "content": mensaje}]
    "model": "meta-llama/llama-3.3-70b-instruct:free",
    cuerpo = json.dumps({
        "model": "openai/gpt-oss-120b",
        "messages": mensajes_api,
        "temperature": 0.7
    }).encode("utf-8")

    req = urllib.request.Request(
        URL_IA,
        data=cuerpo,
        headers={
            "Authorization": f"Bearer {GROQ_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=15) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res["choices"][0]["message"]["content"]

def main(page: ft.Page):
    page.title = "IA LT"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 15

    chat = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    historial = []

    try:
        memoria = leer_diccionario()
        chat.controls.append(ft.Text("IA LT: ¡Lista! Ya entiendo español y cargué tu diccionario personal.", color="cyan"))
    except Exception as ex:
        memoria = {"jergas": {"btw": "por cierto"}}
        chat.controls.append(ft.Text(f"Aviso de nube: {ex}", color="orange"))

    entrada = ft.TextField(hint_text="Escríbeme lo que sea...", expand=True)
    txt_expresion = ft.TextField(label="Expresión o palabra (ej. btw)")
    txt_significado = ft.TextField(label="¿Qué significa? (ej. por cierto)")

    def guardar_palabra(e):
        if txt_expresion.value and txt_significado.value:
            exp = txt_expresion.value.lower().strip()
            sig = txt_significado.value.strip()
            memoria["jergas"][exp] = sig
            dialogo.open = False
            try:
                guardar_diccionario(memoria)
                chat.controls.append(ft.Text(f"IA LT: ¡Guardado! Ya sé que '{exp}' significa '{sig}'.", color="green"))
            except Exception as ex:
                chat.controls.append(ft.Text(f"Error al guardar: {ex}", color="red"))
            txt_expresion.value = txt_significado.value = ""
            page.update()

    dialogo = ft.AlertDialog(
        title=ft.Text("Enseñar expresión nueva"),
        content=ft.Column([txt_expresion, txt_significado], tight=True),
        actions=[ft.TextButton("Guardar en mi nube", on_click=guardar_palabra)],
    )
    page.overlay.append(dialogo)

    def enviar_mensaje(e):
        if not entrada.value:
            return
        texto = entrada.value.strip()
        chat.controls.append(ft.Text(f"Tú: {texto}", weight="bold"))
        entrada.value = ""
        page.update()

        try:
            respuesta = preguntar_ia(texto, historial, memoria["jergas"])
            historial.append({"role": "user", "content": texto})
            historial.append({"role": "assistant", "content": respuesta})
        except Exception as ex:
            respuesta = f"Error al conectar con Groq: {ex}"

        chat.controls.append(ft.Text(f"IA LT: {respuesta}", color="cyan"))
        page.update()

    page.add(
        chat,
        ft.Row([
            ft.IconButton(icon=ft.Icons.ADD_CIRCLE, on_click=lambda e: (setattr(dialogo, "open", True), page.update()), tooltip="Enseñar expresión"),
            entrada,
            ft.IconButton(icon=ft.Icons.SEND, on_click=enviar_mensaje)
        ])
    )

ft.app(target=main)
