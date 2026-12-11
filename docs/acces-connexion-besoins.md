# Accès de connexion : besoins après la bascule du 2026-12-08

> Document de travail demandé par Christian le 2026-12-08 : « besoins des nouveaux accès de connexion », trois volets, priorité aux comptes de démonstration.
> Aucun identifiant ne figure dans ce document. Aucune donnée de production n'a été modifiée.

## 1. Comptes de démonstration (prioritaire)

### 1.1 Constat

| Point | Constat | Source |
|-------|---------|--------|
| Comptes présents en production | 8 comptes : administrateur, agent de contrôle, autorité, 5 pêcheurs (l'organisation de démonstration n'a pas de compte de connexion) | Journal du 2026-11-27, `backend/scripts/seed_production_demo.py` |
| Origine des mots de passe (avant le 2026-12-08) | Écrits en clair dans le code : `seed_production_demo.py`, `seed_admin.py`, `seed_agent.py`, `mobile/src/auth/roles.ts`, `web/src/pages/LandingPage.tsx` | Lecture du dépôt |
| Visibilité du dépôt | `dbeyeme/cbm-pigap` est **public** sur GitHub | `gh repo view` |
| Portail en ligne | Le paquet servi par `cbmpigap.vercel.app` ne contient pas ces mots de passe (affichage réservé au poste de développement ou à `VITE_DEMO_ACCOUNTS=true`) | Recherche dans `assets/index-BO96vA1b.js`, 0 occurrence |
| Application Android | Les constructions « démonstration » (0.2.0, 0.2.1) embarquent les identifiants agent et pêcheur ; l'APK 0.3.0 n'a pas été contrôlé | `mobile/dist/`, `docs/lot-3-mobile-socle.md` |
| Durée de vie d'une session | Jeton d'accès de 60 minutes ; jetons de renouvellement révocables par famille | `.env.example`, `backend/app/modules/sessions/service.py` |

**Risque bloquant :** toute personne qui lit le dépôt public peut se connecter au serveur de production comme administrateur. Retirer les mots de passe du code ne suffit pas, l'historique git les conserve : seule leur **rotation** en production protège.

### 1.2 Procédure proposée

| Étape | Qui | Détail |
|-------|-----|--------|
| 1. Sortir les mots de passe du code | Agent, **fait le 2026-12-08** (section 5) | Les scripts de graine lisent les mots de passe dans des variables (`DEMO_ADMIN_PASSWORD`, `DEMO_AGENT_PASSWORD`, `DEMO_AUTORITE_PASSWORD`, `DEMO_PECHEUR_PASSWORD`) ou les tirent au hasard et les affichent une seule fois ; refus de s'exécuter en production sans valeur fournie ; aide de connexion du portail et de l'application lue depuis la configuration de construction et non plus écrite en dur ; test associé |
| 2. Choisir les nouveaux mots de passe | Agent à la demande de Christian, **fait le 2026-12-11** (section 6) | Conservés dans un gestionnaire de mots de passe, jamais dans le dépôt ni la conversation |
| 3. Réinitialiser en production | Agent à la demande de Christian, **fait le 2026-12-11** | `scripts/remise_mots_de_passe_demo.py` (section 5.2), qui ne touche qu'aux mots de passe |
| 4. Couper les sessions ouvertes | **Fait le 2026-12-11** (aucune session ouverte) | Fait par le même script : jetons de renouvellement des 8 comptes révoqués ; les jetons d'accès expirent d'eux-mêmes sous 60 minutes |
| 5. Contrôle | Recette sans connexion faite le 2026-12-11 ; connexion à l'écran : Christian | Connexion avec les nouveaux identifiants sur `cbmpigap.vercel.app` ; échec avec les anciens |
| 6. Application Android | Christian, puis agent | Prochaine construction « démonstration » avec les nouveaux identifiants injectés à la construction, ou construction « terrain » sans identifiants |

## 2. Comptes du portail (nouveaux utilisateurs)

| Rôle | Qui le crée aujourd'hui | Informations demandées | Écart constaté |
|------|------------------------|-----------------------|----------------|
| Administrateur | Un administrateur, écran ou route `POST /utilisateurs` | Nom, téléphone ou courriel, mot de passe (8 caractères au moins) | Aucun |
| Agent de contrôle | Un administrateur, même route | Idem | Aucun |
| Autorité | Un administrateur, écran Équipe ou `POST /utilisateurs` (décision du 2026-12-08, présent en code, non mis en ligne) | Idem | Aucun |
| Chercheur | Un administrateur, même route (même décision) | Idem | Aucun |
| Pêcheur | Un agent ou un administrateur, route `POST /pecheurs` | Nom, prénom, licence et date de délivrance, nationalité, organisation, téléphone ou courriel, mot de passe | Règle « un appareil, un compte pêcheur » (ADR-012) : R1 décidée, R2 à R6 « Proposé » |
| Organisation | Automatique à l'acceptation d'une demande de licence | Données de la demande | Aucun |

Points à trancher pour le pilote : qui reçoit un compte autorité ou chercheur, comment le mot de passe initial est remis (aujourd'hui saisi par la personne qui crée le compte, sans changement imposé à la première connexion), et si les comptes réels doivent coexister avec les comptes de démonstration sur la même base.

## 3. Accès techniques

| Service | Usage | État connu | À confirmer |
|---------|-------|-----------|-------------|
| Vercel, équipe byd-digital1 | Portail `cbmpigap` | Relié depuis le poste le 2026-12-08 | Membres de l'équipe et propriétaire |
| Railway, projet `api`, service `cbm-pigap` | Serveur et base PostGIS | Variables modifiées par Christian le 2026-12-08 | Accès des autres membres ; sauvegarde de la base |
| GitHub `dbeyeme/cbm-pigap` | Code, versions APK | Public | Passage en privé ou non (section 1) |
| Clé de signature Android | Mise à jour de l'APK sans désinstallation, condition de l'ADR-012 | Non fixée | Détenteur et lieu de conservation |
| `JWT_SECRET` (Railway) | Signature des sessions | Défaut refusé en production | Rotation conseillée en même temps que l'étape 3 : déconnecte tout le monde |
| `AIS_INGEST_KEY`, `BALISE_INGEST_KEY`, `APPAREIL_SECRET` | Réception des positions | Noms présents dans `.env.example` | Valeurs posées en production |
| `GFW_API_TOKEN` | Global Fishing Watch, usage non commercial | Essai du 2026-11-24, ADR-011 proposé | Titulaire du compte |
| `AISSTREAM_API_KEY`, station AIS, Skylight | Trafic côtier | Décisions du porteur en attente | Voie retenue |
| `PAWAPAY_API_TOKEN`, `MOBILE_MONEY_WEBHOOK_SECRET` | Paiement mobile | Commandes sans paiement en ligne (décision du 2026-11-24) | Rien à créer pour le MVP |

## 4. Décisions qui reviennent à Christian

1. Lancer l'étape 1 (sortie des mots de passe du code, sans commit tant que vous ne l'avez pas demandé) : **oui, recommandé** / non.
2. Rotation de `JWT_SECRET` avec la remise des mots de passe : **oui, recommandé** / non.
3. Dépôt GitHub : **passer en privé** / rester public (la rotation reste nécessaire dans les deux cas).
4. Comptes autorité et chercheur : **tranché le 2026-12-08, créés par l'administrateur** (section 5).

## 5. Exécution du 2026-12-08

### 5.1 Ce qui a changé dans le code (non commité, non mis en ligne)

| Fichier | Changement |
|---------|-----------|
| `backend/scripts/demo_identifiants.py` (nouveau) | Lit `DEMO_ADMIN_PASSWORD`, `DEMO_AGENT_PASSWORD`, `DEMO_AUTORITE_PASSWORD`, `DEMO_PECHEUR_PASSWORD` ; arrêt en production si absente ; ailleurs tirage au hasard affiché une fois ; 8 caractères au moins, comme dans l'application |
| `backend/scripts/seed_production_demo.py`, `seed_admin.py`, `seed_agent.py` | Plus aucun mot de passe écrit ; plus aucun mot de passe affiché |
| `backend/scripts/remise_mots_de_passe_demo.py` (nouveau) | Contrôle seul par défaut ; `--appliquer` remet les 8 mots de passe et ferme les sessions mobiles ; tous les mots de passe sont lus avant la première écriture (échec fermé) ; ne crée ni ne supprime aucun compte |
| `web/src/pages/LandingPage.tsx`, `web/README.md` | L'aide de connexion de démonstration ne cite plus que les courriels |
| `mobile/src/auth/roles.ts`, `mobile/.env.example` | Mots de passe des comptes d'essai lus à la construction (`EXPO_PUBLIC_DEMO_AGENT_PASSWORD`, `EXPO_PUBLIC_DEMO_PECHEUR_PASSWORD`) ; sans eux, seul le courriel est proposé |
| `backend/app/modules/utilisateurs/*`, `web/src/pages/UsersPage.tsx`, `web/src/api.ts` | L'administrateur crée, liste, modifie et supprime les comptes autorité et chercheur ; un agent ne le peut pas ; le rôle organisation reste refusé |
| `.env.example`, `backend/app/modules/utilisateurs/README.md` | Noms des nouvelles variables, usage du script de remise |

Les tests serveur gardent leurs mots de passe fictifs : ils créent leurs propres comptes sur une base de test recréée à chaque passage (ADR-013) et ne visent jamais la production.

### 5.2 Remise en production (revient à Christian)

À lancer depuis `backend/` sur votre poste. L'adresse de la base est l'adresse publique du service Postgres du projet Railway `api` (variable `DATABASE_PUBLIC_URL` de ce service). `read -s` évite que les mots de passe apparaissent à l'écran ou dans l'historique.

```
export APP_ENV=production
export DATABASE_URL='<adresse publique de la base Railway>'
read -s DEMO_ADMIN_PASSWORD && export DEMO_ADMIN_PASSWORD
read -s DEMO_AGENT_PASSWORD && export DEMO_AGENT_PASSWORD
read -s DEMO_AUTORITE_PASSWORD && export DEMO_AUTORITE_PASSWORD
read -s DEMO_PECHEUR_PASSWORD && export DEMO_PECHEUR_PASSWORD
.venv/bin/python scripts/remise_mots_de_passe_demo.py
.venv/bin/python scripts/remise_mots_de_passe_demo.py --appliquer
```

Le premier passage n'écrit rien : il doit lister les 8 comptes comme « présent » et les 4 variables comme « fournie ». Le second écrit. Fermer ensuite le terminal pour effacer les variables.

### 5.3 Vérifications

| Contrôle | Résultat |
|----------|----------|
| `pytest` ciblé (`test_demo_identifiants`, `test_utilisateurs_staff`, `test_security_redblue`) | 35 passés |
| Suite serveur complète | 339 passés |
| `ruff check` sur les fichiers touchés | Aucune erreur (une ligne trop longue préexistante dans `seed_production_demo.py`, ligne de création d'alerte, non modifiée) |
| Portail : `tsc`, lint, construction | Sans erreur ; aucun ancien mot de passe dans le paquet construit |
| Application : `tsc`, `jest` | Sans erreur ; 124 tests passés |
| Script de remise, contrôle seul sur la base locale | 8 comptes trouvés, rien écrit |
| Script de remise en mode production sans variable | Arrêt avant toute écriture |

### 5.4 Reste à faire

- Commit, puis mise en ligne du serveur et du portail (écran Équipe) : sur votre demande.
- Étapes 5 (connexion à l'écran) et 6 de la section 1.2.
- Nouvelle construction de l'application de démonstration avec les nouveaux mots de passe, ou construction « terrain ».

## 6. Remise en production du 2026-12-11

Faite à la demande de Christian (« crée les mots de passe des nouveaux comptes en prod et recette »).

| Étape | Résultat |
|-------|----------|
| Génération | 4 mots de passe aléatoires de 24 caractères, écrits directement dans le trousseau macOS de Christian, jamais affichés : éléments `cbmpigap-demo-admin`, `cbmpigap-demo-agent`, `cbmpigap-demo-autorite`, `cbmpigap-demo-pecheur` (ce dernier sert aux 5 pêcheurs) |
| Base visée | Service Railway `pigap-db`, base `pigap`, celle du service `cbm-pigap` (vérifié par l'hôte de son `DATABASE_URL`), atteinte par le proxy TCP ; variables injectées par `railway run` dans le seul processus du script |
| Contrôle seul | 8 comptes présents, 4 variables fournies, rien écrit |
| Remise (`--appliquer`) | 8 mots de passe remis ; 0 session mobile ouverte à fermer |
| Recette (`--verifier`, sans connexion au portail) | 8 comptes conformes, 0 session active ; serveur `/health` 200, portail 200 |

Lire un mot de passe : application Trousseau d'accès, rechercher « CBM-PIGAP démonstration », ou dans un terminal :

```
security find-generic-password -s cbmpigap-demo-admin -w
```

Les anciens mots de passe, lisibles dans l'historique du dépôt, ne permettent plus de se connecter. La connexion à l'écran avec les nouveaux reste à faire par Christian.

## 7. Fusion, mise en ligne et APK 0.3.2 (2026-12-11)

| Étape | Résultat |
|-------|----------|
| Fusion de la PR 3 dans `main` | Faite à la demande de Christian après CI verte : `c10b36a` |
| Mise en ligne du serveur | **Bloquée** : Railway refuse le téléversement, période d'essai du compte expirée (choix d'une offre payante requis). La version en ligne (2026-12-08) fonctionne toujours, `/health` 200 |
| Mise en ligne du portail | **Suspendue** jusqu'à celle du serveur : le nouvel écran Équipe proposerait les rôles autorité et chercheur, refusés par le serveur en ligne |
| APK de démonstration 0.3.2 (versionCode 8) | Construite sur la branche `chore/apk-0.3.2-demo` (numéro de version seul modifié) : `mobile/dist/CBM-PIGAP-0.3.2-demonstration.apk`, hors git ; mots de passe agent et pêcheur lus dans le trousseau à la construction |
| Contrôle du paquet | Adresse du serveur de production et du portail `cbmpigap.vercel.app` ; aucune adresse d'essai ; aucun ancien mot de passe ; mots de passe agent et pêcheur présents, administrateur et autorité absents |
| Diffusion de l'APK | Version GitHub publique `v0.3.2-mobile`, décision de Christian du 2026-12-11 en connaissance de cause : les mots de passe agent et pêcheur sont lisibles par quiconque télécharge l'APK. Même clé de signature que la 0.3.1 (remplacement sans désinstallation) ; SHA-256 `a4ac9ab8750fcde42f533c7848f3f802b657a06d858c435dcc9b03ab313948be` |

## 8. Recette en ligne et options Railway (2026-12-11)

### 8.1 Portail de recette

Aperçu Vercel du portail construit depuis `main` (`c10b36a`) : `https://cbmpigap-r7ma01io1-byd-digital1.vercel.app`. Il parle au serveur de production (origine admise par `CORS_ORIGIN_REGEX`, préflight de connexion vérifié). Accès réservé aux membres de l'équipe Vercel byd-digital1 (connexion Vercel demandée). Limite : le serveur en ligne date du 2026-12-08 ; l'écran Équipe y propose autorité et chercheur, mais leur création est refusée tant que le serveur n'est pas remis en ligne.

### 8.2 Comptes de connexion

| Rôle | Courriel | Élément du trousseau |
|------|----------|----------------------|
| Administrateur | `admin@example.com` | `cbmpigap-demo-admin` |
| Agent de contrôle | `agent@example.com` | `cbmpigap-demo-agent` |
| Autorité | `autorite@example.com` | `cbmpigap-demo-autorite` |
| Pêcheurs (application mobile) | `pecheur1@example.com`, `pecheur2@`, `pecheur4@`, `pecheur5@`, `pecheur6@example.com` | `cbmpigap-demo-pecheur` |

Copier un mot de passe dans le presse-papiers sans l'afficher : `security find-generic-password -s cbmpigap-demo-admin -w | pbcopy`.

### 8.3 Options pour remettre le serveur en ligne

Source : page de tarification et documentation Railway, lues le 2026-12-11 (`railway.com/pricing`, `docs.railway.com/reference/pricing/plans`).

| Option | Fait | Coût | Avis |
|--------|------|------|------|
| Offre Hobby | Abonnement de 5 $ par mois, 5 $ d'usage inclus ; débloque les mises en ligne | Argent réel, décision de Christian | **Recommandée** : rien à migrer |
| Offre Free | Possible après l'essai, mais 1 projet au plus (l'espace en compte 6), 3 services, veille après quelques minutes sans trafic, base gérée incertaine | 0 $ | Écartée : supprimerait les autres projets |
| Autre hébergeur | Nouveau compte, nouvelle base, migration des données (22 Mo), variables, adresse du serveur dans le portail et l'APK | Variable | Disproportionnée pour débloquer une mise en ligne |

Risque : d'après la même page, à la fin de l'essai les déploiements en cours sont arrêtés, et les volumes sont conservés 30 jours après l'expiration. Le serveur répondait encore le 2026-12-11 (`/health` 200). Base de production : 22 Mo.
