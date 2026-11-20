"""Point d'entree production (Render / gunicorn).

Important : le package moteur s'appelle `app/`, il masque donc `app.py`.
Ce fichier charge l'UI Flask via importlib sous le nom `sahabot_ui`,
puis expose l'objet WSGI `app` pour gunicorn (lancement : `gunicorn wsgi:app`).
"""
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location("sahabot_ui", str(ROOT / "app.py"))
_mod = importlib.util.module_from_spec(spec)
sys.modules["sahabot_ui"] = _mod
spec.loader.exec_module(_mod)

application = _mod.app
app = application

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
