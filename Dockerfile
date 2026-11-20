# SAHABOT Clinical — conteneur pour Hugging Face Spaces (gratuit, sans carte bancaire)
# NB : HF Spaces exige que l'app ecoute sur le port 7860.
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=7860 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 7860

# wsgi.py contourne le masquage du fichier app.py par le package moteur `app/`
CMD ["gunicorn", "wsgi:app", "--bind", "0.0.0.0:7860", "--workers", "1", "--threads", "4", "--timeout", "120"]
