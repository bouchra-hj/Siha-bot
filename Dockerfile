# SAHABOT Clinical — conteneur pour SnapDeploy / Hugging Face Spaces / Render.
# Le port d'ecoute suit la variable PORT definie par la plateforme
# (SnapDeploy: 5000, HF Spaces: 7860), avec 7860 par defaut.
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 7860

# shell form : ${PORT:-7860} est evalue au demarrage, gunicorn s'adapte a la plateforme
CMD ["sh", "-c", "gunicorn wsgi:app --bind 0.0.0.0:${PORT:-7860} --workers 1 --threads 4 --timeout 120"]
