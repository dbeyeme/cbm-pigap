"""Paramétrages modifiables depuis le portail et lecteurs qui les vérifient (ADR-017).

Chaque paramétrage est vérifié, avant enregistrement, par les fonctions mêmes qui
le lisent en service : un contenu qu'elles refusent n'est jamais enregistré.
Les imports sont faits à l'appel, pour ne pas lier ce module à tous les autres.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Fiche:
    titre: str
    lecteurs: Callable[[], list[Callable[[], Any]]]


def _activite() -> list[Callable[[], Any]]:
    from app.modules.activite.regles import regle_activite

    return [regle_activite]


def _alertes() -> list[Callable[[], Any]]:
    from app.modules.alertes.traitement import regle_traitement

    return [regle_traitement, _controle_etats_alertes]


def _controle_etats_alertes() -> None:
    """Contrôles propres aux états de traitement, au-delà de la lecture en service."""
    from app.core.errors import ApiError
    from app.modules.alertes.traitement import regle_traitement

    regle, _descriptions, _entete = regle_traitement()
    if not any(e.ouvert for e in regle.etats) or all(e.ouvert for e in regle.etats):
        raise ApiError(
            422,
            "Il faut au moins un état qui laisse l'alerte ouverte et un état qui la clôture.",
            "PARAMETRAGE_INVALIDE",
        )
    etat_initial = regle.etat(regle.etat_initial)
    if etat_initial is None or not etat_initial.ouvert:
        raise ApiError(422, "L'état initial doit laisser l'alerte ouverte.", "PARAMETRAGE_INVALIDE")
    for etat in regle.etats:
        if not regle.transitions.get(etat.code):
            raise ApiError(
                422,
                f"L'état « {etat.libelle} » doit permettre au moins un passage vers un autre état.",
                "PARAMETRAGE_INVALIDE",
            )


def _appareils() -> list[Callable[[], Any]]:
    from app.modules.appareils.regles import regle_appareils

    return [regle_appareils]


def _carte() -> list[Callable[[], Any]]:
    from app.modules.geolocalisation.regles_carte import regle_carte

    return [regle_carte]


def _satellite() -> list[Callable[[], Any]]:
    from app.modules.gfw.parametres import parametres_gfw

    return [parametres_gfw]


def _prix() -> list[Callable[[], Any]]:
    from app.modules.prix.regles import regles_prix

    return [regles_prix]


def _profil() -> list[Callable[[], Any]]:
    from app.modules.profils.regles import regle_profil

    return [regle_profil]


def _sessions() -> list[Callable[[], Any]]:
    from app.modules.sessions.service import regle_sessions

    return [regle_sessions]


def _sorties() -> list[Callable[[], Any]]:
    from app.modules.sorties.regles import regle_lieu, regle_sorties

    return [regle_sorties, regle_lieu]


def _zones_favorables() -> list[Callable[[], Any]]:
    from app.modules.meteo_marine.oceano import regle_zones_favorables

    return [regle_zones_favorables]


CATALOGUE: dict[str, Fiche] = {
    "alertes_traitement": Fiche("Traitement des alertes", _alertes),
    "appareils": Fiche("Un téléphone, un pêcheur", _appareils),
    "sorties": Fiche("Sorties en mer et lieu de pêche", _sorties),
    "zones_favorables": Fiche("Secteurs favorables", _zones_favorables),
    "activite_zones": Fiche("Heures d'activité par zone", _activite),
    "carte_suivi": Fiche("Carte de suivi et navires signalés", _carte),
    "prix_marche": Fiche("Prix de vente et valeur des captures", _prix),
    "profil_acteur": Fiche("Profils et inscription des embarcations", _profil),
    "sessions": Fiche("Connexion prolongée de l'application", _sessions),
    "gfw_source": Fiche("Données satellitaires (essai)", _satellite),
}
