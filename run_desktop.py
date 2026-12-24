import sys
import threading
import webbrowser

import uvicorn
from backend.app import app


def open_browser() -> None:
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    print("=" * 52)
    print("PLZ-Watt v0.2.0 startet...")
    print("Browser oeffnet sich unter: http://127.0.0.1:8000")
    print("Dieses Fenster zum Beenden einfach schliessen.")
    print("=" * 52)
    try:
        threading.Timer(1.5, open_browser).start()
        uvicorn.run(app, host="127.0.0.1", port=8000)
    except Exception as exc:
        print(f"\nFehler beim Starten: {exc}")
        input("Enter druecken zum Schliessen...")
