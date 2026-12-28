"""Double-click entry points. Keep model downloads separate from the web server."""

import ctypes
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import urllib.request
import webbrowser
from contextlib import closing
from http.client import HTTPException

import uvicorn

from . import ephemeris, rag

HOST, PORT = "127.0.0.1", 8077
URL = f"http://{HOST}:{PORT}/"


def notify(message):
    print(message, flush=True)
    if os.name == "nt":
        ctypes.windll.user32.MessageBoxW(0, message, "Jyotish Vidya", 0)


def ready():
    try:
        with urllib.request.urlopen(URL + "api/health", timeout=1) as response:
            data = json.load(response)
        return isinstance(data, dict) and data.get("ok") is True and "rules" in data and "corpus" in data
    except (OSError, ValueError, HTTPException):
        return False


def progress(done, total):
    print(
        f"\rJPL DE440s  {done * 100 // total}%  {done / 1e6:.1f} / {total / 1e6:.1f} MB", end="", flush=True
    )


def open_page():
    if not webbrowser.open(URL):
        notify(f"ब्राउज़र में यह पता खोलें। Open this address in your browser:\n{URL}")


def start():
    with closing(socket.socket()) as sock:
        try:
            sock.bind((HOST, PORT))
        except OSError:
            if ready():
                open_page()
                return 0
            notify(
                "पोर्ट 8077 व्यस्त है। दूसरा प्रोग्राम बंद करें।\nPort 8077 is busy. Close the other program and retry."
            )
            return 1

        try:
            ephemeris.ensure_ephemeris(progress)
        except (OSError, HTTPException):
            notify(
                "ग्रहों की फ़ाइल नहीं मिली। इंटरनेट और खाली जगह जाँचें।\nCould not download planet data. Check internet and disk space, then retry."
            )
            return 1

        config = uvicorn.Config("jyotish_vidya.api:app", host=HOST, port=PORT, access_log=False)
        server = uvicorn.Server(config)
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        for _ in range(100):
            worker.join(0.1)
            if not worker.is_alive():
                break
            if ready():
                print(f"\n{URL}  Keep this window open. Ctrl+C to stop.", flush=True)
                open_page()
                try:
                    while worker.is_alive():
                        worker.join(0.5)
                except KeyboardInterrupt:
                    server.should_exit = True
                    worker.join(5)
                return 0
        server.should_exit = True
        notify("ऐप शुरू नहीं हुआ। फिर से कोशिश करें।\nCould not start the app. Please try again.")
        return 1


def model():
    executable = shutil.which("ollama")
    if not executable:
        webbrowser.open("https://ollama.com/download/windows")
        notify(
            "Ollama इंस्टॉल करें और फिर get-model.bat खोलें।\nInstall Ollama, then double-click get-model.bat again."
        )
        return 1
    status = rag.model_status()
    if not status["reachable"]:
        notify("Ollama चालू करें और फिर कोशिश करें।\nStart Ollama and try again.")
        return 1
    for name in status["missing"]:
        subprocess.run([executable, "pull", name], check=True, env={**os.environ, "OLLAMA_HOST": rag.OLLAMA})
    notify("मॉडल तैयार हैं। पूछें टैब खोलें।\nModels ready. Open the Ask tab.")
    return 0


def main(action):
    try:
        return model() if action == "model" else start()
    except (OSError, subprocess.CalledProcessError, webbrowser.Error):
        notify(
            "ऐप या डाउनलोड में समस्या है। इंटरनेट और खाली जगह जाँचें।\nCould not start or download. Check internet and free disk space."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
