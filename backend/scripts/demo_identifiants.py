"""Mots de passe des comptes de démonstration, lus hors du code.

Le dépôt étant public, aucun mot de passe de démonstration n'est écrit ici.
Chaque profil lit sa variable d'environnement :

  DEMO_ADMIN_PASSWORD     administrateur
  DEMO_AGENT_PASSWORD     agent de contrôle
  DEMO_AUTORITE_PASSWORD  autorité
  DEMO_PECHEUR_PASSWORD   les cinq pêcheurs

En production (`APP_ENV=production`), une variable absente arrête le script.
Ailleurs, un mot de passe est tiré au hasard pour la durée du passage et
affiché une seule fois dans la console.
"""

from __future__ import annotations

import os
import secrets

from app.core.config import settings

VARIABLES: dict[str, str] = {
    "admin": "DEMO_ADMIN_PASSWORD",
    "agent": "DEMO_AGENT_PASSWORD",
    "autorite": "DEMO_AUTORITE_PASSWORD",
    "pecheur": "DEMO_PECHEUR_PASSWORD",
}

# Même minimum que la création d'un compte dans l'application (schémas Pydantic).
LONGUEUR_MIN = 8

_tires: dict[str, str] = {}


class IdentifiantManquant(SystemExit):
    """Arrêt du script : variable absente en production ou valeur trop courte."""


def mot_de_passe_demo(profil: str) -> str:
    """Mot de passe du profil de démonstration `profil` (clé de `VARIABLES`)."""
    variable = VARIABLES[profil]
    valeur = os.environ.get(variable, "").strip()
    if valeur:
        if len(valeur) < LONGUEUR_MIN:
            raise IdentifiantManquant(
                f"{variable} : {LONGUEUR_MIN} caractères au moins sont attendus."
            )
        return valeur
    if settings.app_env == "production":
        raise IdentifiantManquant(
            f"{variable} absente : en production, chaque mot de passe de "
            "démonstration doit être fourni par une variable d'environnement."
        )
    if profil not in _tires:
        _tires[profil] = secrets.token_urlsafe(12)
        print(
            f"  {variable} absente : mot de passe tiré au hasard pour ce passage : {_tires[profil]}"
        )
    return _tires[profil]


def oublier_tirages() -> None:
    """Efface les mots de passe tirés au hasard (utilisé par les tests)."""
    _tires.clear()
