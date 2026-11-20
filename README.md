# Siha-bot 🩺

Assistant santé sur **Telegram** — دارجة · العربية · français.

Décrivez vos symptômes, le bot donne une **première orientation** (jamais un
diagnostic) et rappelle systématiquement de consulter un médecin.

> هاد المساعد كيدير غير توجيه أولي، ماشي تشخيص. دائماً امشي لعند الطبيب.
> Cet assistant ne remplace pas un avis médical.

## Commandes

| Commande | Rôle |
|---|---|
| `/start` | Message de bienvenue + avertissement |
| `/help` | Liste des commandes |
| `/lang ar · fr · darija` | Changement de langue (mémorisé par utilisateur) |
| `/symptoms` | Invite à décrire ses symptômes |
| `/advice` | Conseil santé général |

## Lancement

```bash
pip install -r requirements.txt
export SIHA_BOT_TOKEN="123456:ABC..."   # token from @BotFather
python bot.py
```

Variables d'environnement (voir `.env.example`) :

- `SIHA_BOT_TOKEN` – **obligatoire**, token du bot Telegram ;
- `SIHA_LANG` – langue par défaut (`ar`, `fr`, `darija`) ;
- `SIHA_DATA_DIR` – dossier des données (par défaut `data/`, git-ignoré).

## Tests

```bash
python -m unittest discover -s tests -v
```

La CI GitHub Actions exécute automatiquement `compileall` et les tests à chaque
push / pull request.

## Structure

```
bot.py        Boucle Telegram (long polling), handlers, analyse des symptômes
config.py     Configuration par variables d'environnement
tokens.py     Traductions (ar / fr / darija) + base de mots-clés symptoms → conseils
storage.py    Persistance JSON (langue préférée, historique des symptômes)
tests/        Tests unitaires (unittest, sans réseau ni token réel)
```

## Sécurité

- Le token du bot **ne figure jamais dans le code** : uniquement via
  `SIHA_BOT_TOKEN` ; `.env` et `data/` sont git-ignorés.
