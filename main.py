import flet as ft
import requests
import random
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import KNeighborsClassifier

BIN_ID = "6b28a7bb1b791d55a101e024"
API_KEY = "‎$2a$10$eYzG6kWaLDNJxqqePoPJkeMyKGKi1UMztUNMWKLVLWEgN3XrkPL5S"

API_KEY = "".join(c for c in API_KEY if 32 <= ord(c) <= 126).strip()
URL = "https://api." + "jsonbin.io/v3/b/" + BIN_ID
HEADERS = {"X-Master-Key": API_KEY, "Content-Type": "application/json"}

def main(page: ft.Page):
    page.title = "Mi IA Personal"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 15

    memoria = requests.get(URL, headers=HEADERS).json()["record"]

    def entrenar():
        vec = TfidfVectorizer()
        X = vec.fit_transform(memoria["frases"])
        mod = KNeighborsClassifier(n_neighbors=1, metric="cosine")
        mod.fit(X, memoria["intenciones"])
        return vec, mod

    vectorizador, ia_texto = entrenar()

    chat = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    entrada = ft.TextField(hint_text="Escribe un mensaje...", expand=True)

    txt_frase = ft.TextField(label="Cuando yo diga... (ej. tengo hambre)")
    txt_tema = ft.TextField(label="Tema (ej. comida)")
    txt_resp = ft.TextField(label="La IA debe responder...")

    def guardar_aprendizaje(e):
        nonlocal vectorizador, ia_texto
        if txt_frase.value and txt_tema.value and txt_resp.value:
            f = txt_frase.value.lower().strip()
            t = txt_tema.value.lower().strip()
            r = txt_resp.value.strip()

            memoria["frases"].append(f)
            memoria["intenciones"].append(t)
            if t not in memoria["respuestas"]:
                memoria["respuestas"][t] = []
            memoria["respuestas"][t].append(r)

            requests.put(URL, json=memoria, headers=HEADERS)
            vectorizador, ia_texto = entrenar()

            dialogo.open = False
            chat.controls.append(ft.Text(f"IA: ¡Aprendido! Ya sé qué responder sobre '{t}'.", color="green"))
            txt_frase.value = txt_tema.value = txt_resp.value = ""
            page.update()

    dialogo = ft.AlertDialog(
        title=ft.Text("Enséñale algo nuevo a tu IA"),
        content=ft.Column([txt_frase, txt_tema, txt_resp], tight=True),
        actions=[ft.TextButton("Guardar en la nube", on_click=guardar_aprendizaje)],
    )
    page.overlay.append(dialogo)

    def abrir_ensenar(e):
        dialogo.open = True
        page.update()

    def enviar_mensaje(e):
        if not entrada.value:
            return
        texto_usuario = entrada.value.strip()
        chat.controls.append(ft.Text(f"Tú: {texto_usuario}", weight="bold"))
        entrada.value = ""

        mensaje_num = vectorizador.transform([texto_usuario.lower()])
        distancia, _ = ia_texto.kneighbors(mensaje_num)

        if distancia[0][0] > 0.65:
            resp = "Todavía no entiendo eso. Toca el botón '+' para enseñarme."
        else:
            intencion = ia_texto.predict(mensaje_num)[0]
            resp = random.choice(memoria["respuestas"][intencion])

        chat.controls.append(ft.Text(f"IA: {resp}", color="cyan"))
        page.update()

    chat.controls.append(ft.Text("IA: ¡Hola! Memoria conectada a la nube.", color="cyan"))

    page.add(
        chat,
        ft.Row([
            ft.IconButton(icon=ft.Icons.ADD_CIRCLE, on_click=abrir_ensenar, tooltip="Enseñar"),
            entrada,
            ft.IconButton(icon=ft.Icons.SEND, on_click=enviar_mensaje)
        ])
    )

ft.app(target=main)
