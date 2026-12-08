# Portail : nouveau lien Vercel `cbmpigap` (2026-12-08)

> Chantier mené le 2026-12-08 à la demande de Christian : « réinitialise les coordonnées de connexion et met le projet sur un nouveau lien Vercel de manière adaptée au backend ».
> Décisions prises en séance : lien Vercel du poste à réinitialiser ; nouveau projet `cbmpigap` dans la même équipe ; ancien projet `cbm-pigap-web` supprimé après bascule.

## 1. Compréhension

Le portail était lié, depuis le poste, au projet Vercel `cbm-pigap-web` (adresse `https://cbm-pigap-web.vercel.app`). Cette adresse n'était pas qu'un réglage Vercel : elle servait de valeur par défaut au serveur (`public_web_url`, adresses de vérification des licences et quittances, page de profil publique) et à l'application mobile (adresse du portail inscrite dans le QR de la carte professionnelle). Le serveur n'acceptait par ailleurs que cette origine (`CORS_ORIGINS`) et les aperçus de l'ancien projet (`CORS_ORIGIN_REGEX`).

Changer de lien Vercel demande donc trois choses cohérentes : un nouveau projet qui vise le serveur, un serveur qui accepte la nouvelle origine et des valeurs par défaut alignées dans le code.

## 2. Exécution

| Étape | État | Détail |
|-------|------|--------|
| Réinitialisation du lien local | Fait | `web/.vercel/` retiré, jeton de la CLI retiré de `web/.env.local` (copie de sûreté dans le brouillon de session) |
| Projet Vercel | Fait | `cbmpigap`, équipe byd-digital1, dossier `web/` relié (`web/.vercel/project.json`, non suivi par git) |
| Variables du projet | Fait | `VITE_API_URL` = adresse du serveur Railway, environnements Production et Preview |
| Mise en ligne de production | Fait | `vercel deploy --prod --yes` depuis `web/` ; adresse cible `https://cbmpigap.vercel.app` |
| Serveur (Railway) | Fait par Christian le 2026-12-08 | section 3.1 ; vérifié : nouvelle origine et aperçus acceptés, ancienne origine refusée, préflight de connexion accepté |
| Valeurs par défaut dans le code | Fait | `backend/app/core/config.py`, `backend/app/tests/test_security_redblue.py`, `mobile/src/config.ts`, `.env.example` |
| Tests | Fait | `pytest app/tests/test_security_redblue.py -k production` : 5 passés |
| Suppression de `cbm-pigap-web` | Fait le 2026-12-08 | `vercel project rm cbm-pigap-web --scope byd-digital1` ; l'ancienne adresse répond 404 |

Remarque : la file de construction de l'équipe byd-digital1 n'admet qu'une construction à la fois ; la mise en ligne est restée en attente derrière une construction du projet `xa-ai`.

## 3. Ce qui revient à Christian

### 3.1 Bascule du serveur (faite le 2026-12-08 ; commande refusée en mode automatique, lancée par Christian)

Depuis `backend/` (dossier déjà relié au projet Railway `api`, service `cbm-pigap`). La commande redémarre le service avec les mêmes sources.

```
railway variables --service cbm-pigap --environment production --set "CORS_ORIGINS=https://cbmpigap.vercel.app" --set 'CORS_ORIGIN_REGEX=^https://cbmpigap-[a-z0-9]+-byd-digital1\.vercel\.app$' --set "PUBLIC_WEB_URL=https://cbmpigap.vercel.app"
```

Avant cette commande, le nouveau portail s'affiche mais toute requête au serveur est refusée (origine inconnue). Après, l'ancien portail ne parle plus au serveur, ce qui est attendu puisqu'il est supprimé.

Contrôle après redémarrage :

```
curl -s -o /dev/null -w "%{http_code}\n" -H "Origin: https://cbmpigap.vercel.app" https://cbm-pigap-production.up.railway.app/health
```

Le code attendu est 200 avec l'en-tête `access-control-allow-origin: https://cbmpigap.vercel.app` (ajouter `-D -` pour le voir).

### 3.2 Application Android

Fait le 2026-12-08 : application 0.3.1 (code 7) construite avec la nouvelle adresse du portail et publiée en version GitHub `v0.3.1-mobile` (entrée du journal du même jour). Les cartes professionnelles émises par la 0.3.0 portent l'ancienne adresse, qui ne répond plus : les réimprimer depuis la 0.3.1. Reste à remettre l'accueil du portail en ligne (version affichée 0.3.1), commande refusée en mode automatique :

```
cd web && vercel deploy --prod --yes
```

### 3.3 Contrôle à l'écran connecté

Connexion sur `https://cbmpigap.vercel.app` avec un compte de démonstration, carte et tableau de bord : revient à Christian (aucun identifiant n'est saisi par l'agent sur une instance reliée au serveur en ligne).

## 4. Vérifications faites sans compte (2026-12-08)

| Contrôle | Résultat |
|----------|----------|
| `https://cbmpigap.vercel.app/` | 200 |
| Paquet servi | `assets/index-BO96vA1b.js`, même nom que la construction locale |
| Adresse du serveur dans le paquet | `https://cbm-pigap-production.up.railway.app` présente |
| `/health` du serveur avec l'origine `https://cbmpigap.vercel.app` | Avant bascule : 200 sans en-tête d'origine. Après bascule : 200 avec `access-control-allow-origin: https://cbmpigap.vercel.app` ; aperçu accepté ; ancienne origine refusée ; préflight POST `/api/v1/auth/login` accepté |
| `https://cbm-pigap-web.vercel.app/` après suppression | 404 |
