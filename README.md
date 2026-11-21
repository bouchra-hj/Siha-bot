# SAHABOT Clinical — pre-triage sante mentale (Maroc) + moteur IA medico-trilingue

> Application web complete pour hackathon sante + IA : pre-triage par urgence et suivi a distance
> en **darija / arabe / francais-Y (arabizi)**. SAHABOT **n'est pas un diagnostic** — c'est un pont
> entre le patient et le medecin.

# Partie historique : Tabib AI — le moteur d'Intelligence Artificielle

Noyau medico-intelligent pour l'application : il analyse les messages en **darija, arabe et francais**, il detecte les symptomes, il mene le dialogue medical (texte, messages vocaux, appel vocal via le client), il declenche l'urgence avec les numeros Maroc, il propose les medecins par ville/specialite, et il genere un **rapport medical** avec numero de dossier destine au medecin (generaliste ou specialiste).

---

# SAHABOT Clinical — application web (hackathon)

## Lancement (demo jury)

```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5000
```

## Mettre en ligne (Render.com — mode gratuit)

1. Rendez-vous sur https://dashboard.render.com → **New +** → **Web Service**.
2. **Connectez le depot GitHub** `bouchra-hj/Siha-bot` (autorisez l'acces).
3. Dans le formulaire : branche `main`, commande de demarrage
   `gunicorn wsgi:app --bind 0.0.0.0:$PORT` (le fichier `render.yaml` a la racine
   pre-remplit tout automatiquement : **New + → Blueprint → deploy**).
4. Attendez le build (~2 min) → URL du type `https://sahabot-clinical.onrender.com`.
5. Les controleurs du jury peuvent l'ouvrir sur leur telephone — rien a installer.

> Note : le mode gratuit met le service en veille apres 15 min d'inactivite ;
> la premiere requete peut prendre ~30 s a reveiller.

> `wsgi.py` est le point d'entree production : le package moteur `app/` masque
> `app.py` en Python, donc gunicorn doit passer par `wsgi:app`.

## Mettre en ligne gratuitement SANS carte bancaire (Hugging Face Spaces)

1. Creer un compte sur https://huggingface.co (gratuit).
2. En haut a droite : avatar → Settings → Access Tokens → **New token** (role `write`) → copier le token `hf_...`.
3. Creer le Space : https://huggingface.co/new-space → Nom : `sahabot-clinical` → Licence MIT → **SDK : Docker** (Blank) → Public → Create.
4. Dans un terminal :

```bash
git clone https://github.com/bouchra-hj/Siha-bot.git sahabot-space
cd sahabot-space
rm -rf .git
git init -b main
git remote add space https://bouchra-hj:<VOTRE_TOKEN_HF>@huggingface.co/spaces/bouchra-hj/sahabot-clinical
git add -A
git commit -m "SAHABOT Clinical sur HF Spaces"
git push -u space main
```

5. Le build prend ~2-3 min : l'app sera sur `https://bouchra-hj-sahabot-clinical.hf.space`.

> Le `Dockerfile` a la racine est deja pret pour HF Spaces (port 7860).

## Mettre en ligne en 3 clics SANS carte bancaire (Railway)

Railway se connecte avec le compte GitHub (pas de carte) :

1. https://railway.app → **Login with GitHub** → autoriser.
2. **New Project** → **Deploy from GitHub repo** → choisir `Siha-bot`.
3. Railway lit `railway.json` tout seul (build + demarrage gunicorn, **PORT=8080 fixe**) → **Deploy**.
4. Onglet Settings → Networking → **Generate Domain** → URL publique `https://....up.railway.app`.
5. **Important** : dans Networking, le domaine public doit avoir **Target Port = 8080** (sinon « Application failed to respond ») — cliquer sur le domaine et choisir 8080.

> `railway.json` a la racine configure automatiquement build et start.

## Mettre en ligne gratuitement SANS carte bancaire (PythonAnywhere)

PythonAnywhere n'exige jamais de carte et l'app ne s'endort pas. Procédure :

1. Créer un compte sur https://www.pythonanywhere.com (email suffit).
2. Onglet **Consoles** → **Bash** → lancer :

```bash
git clone https://github.com/bouchra-hj/Siha-bot.git
pip3.10 install --user -r ~/Siha-bot/requirements.txt
```

3. Onglet **Web** → **Add a new web app** → Manual configuration → **Python 3.10**.
4. Dans cette page : Code → **WSGI configuration file** → remplacer tout son
   contenu par le fichier `wsgi_pythonanywhere.py` du depot (apres avoir remplace
   `VOTRE-USERNAME` par votre nom d'utilisateur PythonAnywhere).
5. Bouton vert **Reload** → l'app est sur `https://VOTRE-USERNAME.pythonanywhere.com`.

> Astuce demo : onglet Web → Static files → URL `/static/` → Directory
> `/home/VOTRE-USERNAME/Siha-bot/static` (plus rapide sur la plan gratuite).


## Comptes de demonstration

| Role    | Identifiant | Mot de passe | Remarques |
|---------|-------------|--------------|-----------|
| Patient | `amine`     | `demo1234`   | lie au Dr Amrani (DR-DEMO-001) |
| Medecin | `dr.amrani` | `demo1234`   | essai gratuit 14 j, puis abonnement 250 MAD/mois (simule) |

## Parcours jury (5 minutes)

1. Accueil patient : 3 modes (appel vocal / messages vocaux / ecrit + Web Speech API cote navigateur).
2. Chat darija : « راسي كيوجعني » → questions une par une → **niveau d'urgence VERT / ORANGE / ROUGE**.
3. Protocole de crise : « بغيت نموت » → **ROUGE immediate**, numeros d'urgence + bouton rouge « aide maintenant », alerte instantanee chez le medecin lie.
4. Check-in quotidien (humeur 1-5, sommeil, anxiete, note) + historique graphique.
5. Rapport medecin (nom, n° dossier, resume, symptomes + duree, urgence, questions suggerees, tendance humeur, **« Pre-analyse IA — PAS un diagnostic »**) — export PDF via impression ; **consentement explicite avant partage**, le patient choisit le medecin.
6. Dashboard medecin : patients tries par urgence (rouge d'abord), filtres, alertes, notes privees, RDV, stats, abonnement simule.

## Fichiers cles de SAHABOT

- `ai_engine.py` — moteur IA, sort un JSON structure : `detected_symptoms`, `urgency (GREEN/ORANGE/RED)`, `follow_up_question`, `language`, `summary`, `mental_flags`, `crisis`, `advice`.
- `lexicon.py` — facade de reconnaissance (symptomes + sante mentale DSM-5) sur darija/ar/fr/arabizi.
- `questions_bank.json` / `clinical_data.json` — questions de triage, patients/medecins de demo, tarifs, confidentialite (loi 09-08 / CNDP).
- `app.py` (UI Flask) + `templates/` + `static/` — interface patient & medecin, RTL pour l'arabe, palette blanc / bleu ciel / rose, rouge reserve aux urgences.
- `test.py` — tests d'acceptation du parcours complet (`python test.py`).

## Numericos d'urgence verifies (Maroc)

- **141** SAMU — **150** Protection civile — **19** Police secours — **177** Gendarmerie royale.
> (Le prompt initial indiquait « Protection Civile 15 » ; la valeur verifiee est **150**.)

## Confidentialite & securite (demo)

- Consentement explicite du patient avant tout partage ; le medecin ne voit que ses patients lies.
- Loi marocaine 09-08 (CNDP) citee sur la page confidentialite ; bouton de suppression des donnees.
- Demo en memoire (pas de stockage persistant) ; en production : chiffrement au repos + TLS.

---

## Moteur IA (detaills)

## Ce que fait cette partie

- **Analyse NLU** : normalisation (bel eksa : hamza, tachkeel, arabizi "wje3 7amsha", accents francais), detection de la langue, detection des symptomes (match d'expressions + negation + intensite + duree).
- **Agent de dialogue** : Greeting -> questions de suivi -> triage -> rapport ; comme l'exemple : "راسي كيوجعني" -> "واش كتحس بالدوخة؟" -> "واش كتاكّل مزيان ولا الشهي ناقص؟".
- **Triage** : 4 niveaux — SELF_CARE / CONSULT / CONSULT_URGENT / EMERGENCY, avec combinaisons dangereuses (ex. وجع الصدر + ضيق التنفس).
- **Urgences Maroc** : 150 (Protection civile / SAMU), 19 (Police secours), 177 (Gendarmerie royale).
- **Rapport / dossier** : `DOS-YYYYMMDD-XXXXXX` contenant anamnese, symptomes, intensite, duree, urgence, conseils modernes + medecine traditionnelle marocaine, orientation (generaliste ou specialiste).
- **Annuaire medecins** : recherche par ville + specialite (remplacer `doctors_sample.json` par la vraie base).

## API

| Method | Route | Description |
|---|---|---|
| POST | `/sessions` | ouvrir un dossier patient : `{name, city, age, sex, mode: text\|audio_messages\|call}` |
| POST | `/nlu/analyze` | analyser un texte sans dialogue |
| POST | `/sessions/{sid}/turn` | envoyer un message du patient → reponse de l'agent |
| GET  | `/sessions/{sid}/report` | rapport medical (JSON + markdown) |
| POST | `/mental/analyze` | ecranage sante mentale seul : crise + troubles (selection DSM-5) + orientation |
| GET  | `/doctors?city=&specialty=` | annuaire des medecins (specialties `psychiatre` / `psychologue` incluses) |
| POST | `/knowledge/reload` | recharger la base de donnees sans redemarrer |
| GET  | `/health` | etat du moteur |

**Mode vocal / appel** : cette API reste texte-entrant / texte-sortant et sert les trois modes de l'interface (3 choix : appelle/reponses vocales, messages audio, ecriture) : l'application cliente branche ASR (reconnaissance vocale) avant et TTS (synthese vocale) sur le champ `speak` de chaque reponse. Le mode est enregistre dans la session via `mode`.

## Lancement

```bash
pip install -r requirements.txt
python run.py            # API sur http://127.0.0.1:8000 (docs interactifs: /docs)
```

Tests :

```bash
pip install -r requirements-dev.txt
pytest
```

## Brancher votre base de donnees + le manuel

1. Placez vos fichiers dans le dossier `data` (ou via la variable d'environnement `TABIB_DATA_DIR`).
2. Remplacez `symptoms_trilingual.json` suivi le meme schema (voir `data/SCHEMA.md`), et `doctors_*.json` par l'annuaire inscrit. J'ai le manuel, on l'integre comme conseil/explications supplementaires dans `advice` du meme format.
3. `POST /knowledge/reload` — le moteur recharge tout sans redemarrer.

## Sante mentale (DSM-5)

Qui a pour mission de lever la barriere psychiatrique (les gens craignent d'etre etiquetes « fous ») : le moteur ecrane les messages en darija / arabe / francais-Y (arabizi), detecte 11 familles de troubles (depression, anxiete, panique, phobie sociale, TOC, TSPT, insomnie, bipolarite, psychose, TCA, addictions — codes DSM-5 Fxx), pose des questions de suivi uniquement aux drapeaux positifs, **sans jamais poser un diagnostic**.

- **Crise suicidaire / auto-agressive** detectee en priorite sur toutes les autres regles : reponse immediate avec les numeros d'urgence.
- **Message anti-stigmatisation systematique** : « l'ordre psychiatrique n'est pas un etat de folie... ».
- **Orientation** : `psychiatre` ou `psychologue` selon le trouble, avec le numero de dossier du patient.
- Les expertises proviennent uniquement de courtes reformulations redigees a partir de la reference deux fois (`data/manuals/DSM-5_FR_2015.pdf`, stockee localement) : aucun texte de l'ouvrage n'est reproduit dans le code.

## Login / Auth

La **securite d'authentification** (login des utilisateurs) est cote application (frontend), pas dans ce moteur ; le moteur definit seulement le nom du patient et le numero de dossier dans son rapport.
