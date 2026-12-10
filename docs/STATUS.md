# STATUS — CBM-PIGAP

> Source de vérité de l'avancement. À mettre à jour à chaque début/fin de module ou changement de phase.
> Cahier : [`../cdc-mvp-pigap.md`](../cdc-mvp-pigap.md) · Journal : [`JOURNAL.md`](JOURNAL.md)

## État actuel

| Champ | Valeur |
|-------|--------|
| **Phase** | Phase 2 — Prototype (clôturée) · préparation Phase 3 |
| **Module courant** | M7 — Alertes intelligentes |
| **Statut module** | ✅ done |
| **Branche active** | `chore/dettes-regles-signature` (règles validées, paramétrages en ligne, signature, dettes) · `chore/lot11-mise-en-ligne-apk` fusionné (PR #2) |
| **Dernière mise à jour** | 2026-12-11 |
| **Prochain jalon** | Essai sur téléphone réel puis APK signée de diffusion → Phase 3 terrain |
| **Bloqueurs** | Aucun |
| **Chantier en cours** | Portail sur le nouveau lien Vercel `cbmpigap` (`docs/mise-en-ligne-portail-cbmpigap.md`) : serveur basculé, `cbm-pigap-web` supprimé, APK 0.3.1 publiée (`v0.3.1-mobile`), accueil du portail à remettre en ligne ; règles validées le 2026-12-11 et modifiables depuis le portail. |
| **Note récente** | 2026-12-08 : portail en ligne sur `https://cbmpigap.vercel.app`, serveur basculé sur cette origine, ancien projet Vercel supprimé ; APK 0.3.1 (code 7) publiée en version `v0.3.1-mobile` avec la nouvelle adresse du portail dans le QR ; remise en ligne de l'accueil (0.3.1) à faire par Christian |
| **Dernière validation humaine** | Phase 1 validée + M1 livré |

## Tableau des modules (Phase 2)

| Module | Nom | Statut | Tests acceptation | Journal |
|--------|-----|--------|-------------------|---------|
| M1 | Enregistrement pêcheurs & embarcations | ✅ done | OK (§5.1) | 2026-07-27 |
| M2 | Géolocalisation & suivi GPS | ✅ done | OK (§5.2) | 2026-07-27 |
| M3 | Cartographie des zones réglementées | ✅ done | OK (§5.3) | 2026-07-27 |
| M4 | Déclaration & suivi des captures | ✅ done | OK (§5.4) | 2026-07-28 |
| M5 | Gestion des quotas | ✅ done | OK (§5.5) | 2026-07-28 |
| M6 | Tableau de bord de pilotage | ✅ done | OK (§5.6) | 2026-07-28 |
| M7 | Alertes intelligentes | ✅ done | OK (§5.7) | 2026-07-28 |

Légende : ⬜ todo · 🔄 en cours · ✅ done · ⛔ bloqué

## Gate multi-experts M1–M4 (2026-07-28)

| Expert | Verdict | Go M5 |
|--------|---------|-------|
| Sécurité | RÉSERVES → **Haute corrigées** (IDOR, dossier, DELETE GPS) | Go après correctifs |
| Mobile offline | RÉSERVES (cache embarcations → **corrigé**) | Go conditionnel |
| Halieutique | RÉSERVES (espèces côtières) | Go |
| Maritime | RÉSERVES | Go |
| Design | RÉSERVES | Go |

**Décision :** **Go M5** avec dettes documentées (espèces pilote, LogAcces, CORS, buffer fluvial).

## Gate multi-experts M1–M7 (2026-07-28) — entrée Phase 3

| Expert | Verdict | Go Phase 3 |
|--------|---------|------------|
| Sécurité | **GO réserves** (~~CORS~~ fermé 2026-10-01, JWT, vue agent, batch GPS) | Conditionnel |
| Backend / PostGIS | **GO réserves** (LogAcces, GIST, format 401) | Conditionnel |
| Web / UX | **GO démo** (logout mobile, a11y, popups carte) | Oui démo |
| Mobile offline | **GO réserves** (~~GPS online~~ file hors-ligne 2026-10-01, sync manuelle, Jest) | Conditionnel |
| Maritime | **RÉSERVES** (buffer, Ogooué densifié) | Oui |
| Halieutique | **GO conditionnel** (espèces / seuils pilote) | Conditionnel |
| Architecte | **GO réserves** (E2E §9, staging, §10) | Conditionnel |

**Décision :** **GO Phase 3 avec réserves** — pas de données réelles avant correctifs Haute + validation espèces zone pilote. Canvas : `gate-experts-phase2`.

## Phases

| Phase | Statut |
|-------|--------|
| 0 — Amorçage | ✅ done |
| 1 — Étude & conception | ✅ done (validée 2026-07-27) |
| 2 — Prototype M1→M7 | ✅ done (M1–M7) |
| 3 — Expérimentation terrain | ⬜ |
| 4 — Déploiement & formation | ⬜ |

## Décisions ouvertes

- Liste fermée espèces/méthodes MVP à valider zone pilote (avant quotas réalistes)
- Agrégateur Mobile Money live (SingPay/PViT) + calendrier `ABONNEMENT_ENFORCE=true`
- _(ADR-001…008 acceptés ; ADR-009 proposé : suivi temps réel, triangulation GSM/GPS écartée ; ingestion `source=balise` livrée avec données fictives ; ADR-010 accepté : fonds de carte sans clé)_
- ~~Commandes~~ : ADR-014 accepté (client → pêcheur, prix facultatif, double validation, sans paiement)
- ~~Règles « Proposé »~~ : validées le 2026-12-11 (sorties et zones favorables, appareils R2 à R6, prix et valeur estimée, carte et alertes AIS, profil et inscription) et modifiables depuis le portail (ADR-017) ; restent « Proposé » : heures d'activité par zone, connexion prolongée de l'application, source satellitaire (essai) ; formule de rentabilité non définie (aucune charge calculée)
- Comptes de démonstration en ligne : mots de passe sortis du code le 2026-12-08 et changés en production le 2026-12-11 (trousseau macOS de Christian, `docs/acces-connexion-besoins.md` section 6) ; connexion à l'écran à faire par Christian · imagerie satellitaire sans clé, accès Skylight et station AIS : décisions du porteur
- Décidé le 2026-12-08 : comptes autorité et chercheur créés par l'administrateur (présent en code, non mis en ligne)
- Global Fishing Watch (ADR-011) : activation locale et production via `GFW_ENABLED` / `GFW_API_TOKEN` (env seulement) ; accord éditeur reste à la charge du porteur
- ~~ADR-013~~ (base de test dédiée) : accepté le 2026-12-11
- ~~Lot 8~~ : ADR-015 accepté (admin seul ; désactivation masque l'historique)
- ~~Lot 9~~ (alertes) : états de traitement confirmés le 2026-12-11, éditables depuis le portail (ajout, libellé, ouverture, passages permis)
- Lot 10, un appareil, un seul compte pêcheur (ADR-012) : R1 à R6 décidées ou validées ; clé de signature fixée le 2026-12-11 (ADR-018, présent en code) ; mise en service après publication d'une APK signée et réinstallation des téléphones
- Nouveau lien du portail (2026-12-08) : serveur basculé, `cbm-pigap-web` supprimé et application Android 0.3.1 publiée pour l'adresse du QR (accueil du portail à remettre en ligne) ; cartes professionnelles émises par la 0.3.0 à réimprimer
- Lot 11 (ADR-016) : sorties, lieu de pêche, zones favorables : en production le 2026-11-27 et dans l'APK 0.3.0 ; seuils validés le 2026-12-11, à calibrer au pilote
- Décidé le 2026-11-24 : commandes sans paiement en ligne (réservation gratuite indiquant le montant prévu), page de profil visible des comptes connectés et ouvrable au public par l'acteur, bannières du portail conservées · restent « Proposé » : informations d'inscription à ajouter, espèces du profil tirées des captures

## Comment mettre à jour

Utiliser le skill `update-journal` / sous-agent `journal-keeper`, ou le skill `finish-module` en fin de module.
