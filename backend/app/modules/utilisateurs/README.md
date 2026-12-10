# Module utilisateurs : comptes gérés par l'administrateur

CRUD des comptes `agent_controle`, `admin`, `autorite` et `chercheur` (hors pêcheurs, gérés en M1,
et organisations, créées à l'acceptation d'une demande de licence). Autorité et chercheur ajoutés
le 2026-12-08 sur décision du porteur.

## Endpoints

| Méthode | Chemin | Auth | Notes |
|---------|--------|------|-------|
| POST | `/api/v1/utilisateurs` | admin | Créer agent, admin, autorité ou chercheur |
| GET | `/api/v1/utilisateurs` | admin | Liste ; filtres `role`, `q` |
| GET | `/api/v1/utilisateurs/{id}` | admin | Détail |
| PATCH | `/api/v1/utilisateurs/{id}` | admin | Nom, rôle, contact, mot de passe |
| DELETE | `/api/v1/utilisateurs/{id}` | admin | Interdit sur soi / dernier admin |

## Tester

```bash
cd backend && pytest app/tests/test_utilisateurs_staff.py -q
```

Seed local (mots de passe lus dans `DEMO_AGENT_PASSWORD` et `DEMO_ADMIN_PASSWORD`, tirés au
hasard et affichés une fois si absents ; obligatoires en production) :

```bash
python scripts/seed_agent.py
python scripts/seed_admin.py
```

Remise des mots de passe des huit comptes de démonstration, sans réensemencement :

```bash
python scripts/remise_mots_de_passe_demo.py              # contrôle seul
python scripts/remise_mots_de_passe_demo.py --appliquer  # écrit et ferme les sessions mobiles
```
