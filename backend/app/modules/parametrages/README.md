# Module paramétrages (ADR-017)

**Objectif :** rendre modifiables depuis le portail, avec motif et historique, les règles métier versionnées de `app/data/regles/`. Le fichier reste la valeur d'origine ; la version la plus récente enregistrée en base s'applique.

**Routes (`/api/v1/parametrages`) :**
- `GET ""` : liste, statut, dernière modification (admin, autorité)
- `GET /{nom}` : valeurs en vigueur, valeurs d'origine, historique (admin, autorité)
- `PUT /{nom}` : nouvelles valeurs et motif (admin) ; refusées si un lecteur du service les refuse
- `POST /{nom}/retablissement` : rétablit une version ; `numero` 0 rend la valeur d'origine (admin)

**Ajouter un paramétrage :** l'inscrire dans `catalogue.py` avec ses fonctions de lecture.

**Tester :** `pytest app/tests/test_parametrages.py`
