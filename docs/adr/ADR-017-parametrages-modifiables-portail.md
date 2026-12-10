# ADR-017 : paramétrages métier modifiables depuis le portail

- **Statut :** Accepté le 2026-12-11 (demande de Christian : « options validées et modifiables à l'avenir », « états confirmés et éditables avec options à l'avenir »)
- **Date :** 2026-12-11
- **Décideurs :** Christian BEYEME (+ agent)
- **Liens :** `backend/app/core/regles.py`, `backend/app/modules/parametrages/`, `web/src/pages/ParametragesPage.tsx`, [ADR-012](ADR-012-un-appareil-un-pecheur.md), [ADR-016](ADR-016-sorties-lieu-de-peche-zones-favorables.md)

## Contexte

Les règles métier vivent dans des fichiers JSON versionnés (`backend/app/data/regles/`), jamais dans le code ni dans l'environnement. Le 2026-12-11, Christian valide les règles proposées et confirme les états de traitement des alertes, en demandant qu'elles restent modifiables. Avec les seuls fichiers, toute modification exige un développeur, un commit et une mise en ligne.

## Options envisagées

1. Garder les fichiers seuls : simple, mais chaque ajustement passe par l'équipe technique.
2. Déplacer toutes les règles en base : modifiables, mais la valeur d'origine et sa revue de code disparaissent.
3. Fichier comme valeur d'origine, versions modifiées en base par-dessus, avec historique.

## Décision

Option 3.

- Le fichier du dépôt reste la valeur d'origine, relue et versionnée.
- Un administrateur modifie une règle depuis le portail (Administration, onglet Paramétrages). Chaque enregistrement ajoute une ligne à `parametrage_versions` (numéro, contenu, motif obligatoire, auteur, date) et une entrée au journal d'accès. Aucune version n'est effacée.
- La version la plus récente s'applique aussitôt à tout le service ; une instance du serveur relit les versions chaque minute.
- Avant tout enregistrement, le contenu est essayé par les fonctions mêmes qui lisent la règle en service (`essai_de_contenu`) : un contenu qu'elles refusent n'est jamais enregistré. La structure (clés de premier niveau) est figée ; seules les valeurs changent.
- Toute version antérieure peut être rétablie, ainsi que la valeur d'origine du fichier.
- Lecture : administrateurs et autorités. Modification et rétablissement : administrateurs seulement.
- États des alertes : ajout, renommage, retrait (sauf l'état initial), alerte ouverte ou close, rubrique de comptage, passages permis. Contrôles en plus de la lecture : au moins un état ouvert et un état clos, état initial ouvert, chaque état avec au moins une issue. Une alerte dans un état retiré reste lisible et peut revenir à l'état initial (comportement existant du lot 9).

## Conséquences

- Positives : les règles validées s'ajustent sans développement ; chaque changement est motivé, daté, attribué et réversible.
- Négatives : la valeur en vigueur peut différer du fichier ; le portail l'indique (« Modifié en ligne, version N »). Une nouvelle clé de paramétrage passe toujours par le code.
- Suivi : le paramétrage de la source satellitaire reste en essai (ADR-011) ; l'interrupteur et le jeton demeurent dans l'environnement.
