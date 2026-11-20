"""Fichier WSGI pour PythonAnywhere (gratuit, sans carte bancaire).

A copier-coller dans l'onglet Web → "WSGI configuration file"
(remplacez VOTRE-USERNAME par votre nom d'utilisateur PythonAnywhere,
visible dans /home/VOTRE-USERNAME).
"""
import sys

sys.path.insert(0, "/home/VOTRE-USERNAME/Siha-bot")

from wsgi import application  # noqa: E402,F401
