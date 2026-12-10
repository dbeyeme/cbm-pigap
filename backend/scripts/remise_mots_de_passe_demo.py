"""Remise des mots de passe des comptes de démonstration, sans toucher au jeu de données.

Ne crée, ne supprime et ne modifie rien d'autre que le mot de passe des huit comptes
de démonstration (administrateur, agent, autorité, cinq pêcheurs), puis ferme leurs
sessions mobiles ouvertes (jetons de renouvellement révoqués). Les jetons d'accès
déjà émis expirent d'eux-mêmes (JWT_EXPIRE_MINUTES).

Usage, depuis backend/ :
  python scripts/remise_mots_de_passe_demo.py              # contrôle seul, aucune écriture
  python scripts/remise_mots_de_passe_demo.py --appliquer  # écrit les nouveaux mots de passe
  python scripts/remise_mots_de_passe_demo.py --verifier   # recette sans connexion

Les mots de passe sont lus dans DEMO_ADMIN_PASSWORD, DEMO_AGENT_PASSWORD,
DEMO_AUTORITE_PASSWORD et DEMO_PECHEUR_PASSWORD (voir scripts/demo_identifiants.py) ;
en production, une variable absente arrête le script avant toute écriture.
"""

from __future__ import annotations

import asyncio
import os
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password, verify_password
from app.db.models import JetonRenouvellement, Utilisateur
from scripts.demo_identifiants import VARIABLES, mot_de_passe_demo
from scripts.seed_production_demo import DEMO_PECHEURS, STAFF
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession


def comptes_demo() -> list[tuple[str, str]]:
    """(courriel, profil de mot de passe) des huit comptes de démonstration."""
    comptes = [(email, profil) for email, _nom, _role, _tel, profil in STAFF]
    comptes += [(p[5], "pecheur") for p in DEMO_PECHEURS]
    return comptes


@dataclass
class Resultat:
    email: str
    trouve: bool
    sessions_fermees: int = 0


async def remettre_mots_de_passe(session: AsyncSession, *, appliquer: bool) -> list[Resultat]:
    """Contrôle (appliquer=False) ou remise (appliquer=True) des mots de passe de démonstration."""
    comptes = comptes_demo()
    # Tous les mots de passe sont obtenus avant la moindre écriture : échec fermé.
    empreintes = (
        {profil: hash_password(mot_de_passe_demo(profil)) for _e, profil in comptes}
        if appliquer
        else {}
    )
    maintenant = datetime.now(UTC)
    resultats: list[Resultat] = []
    for email, profil in comptes:
        user = (
            await session.execute(select(Utilisateur).where(Utilisateur.email == email))
        ).scalar_one_or_none()
        if user is None:
            resultats.append(Resultat(email, trouve=False))
            continue
        fermees = 0
        if appliquer:
            user.mot_de_passe_hash = empreintes[profil]
            res = await session.execute(
                update(JetonRenouvellement)
                .where(
                    JetonRenouvellement.utilisateur_id == user.id,
                    JetonRenouvellement.revoque_a.is_(None),
                )
                .values(revoque_a=maintenant)
            )
            fermees = res.rowcount or 0
        resultats.append(Resultat(email, trouve=True, sessions_fermees=fermees))
    if appliquer:
        await session.commit()
    return resultats


@dataclass
class Verification:
    email: str
    trouve: bool
    conforme: bool = False
    sessions_actives: int = 0


async def verifier_mots_de_passe(session: AsyncSession) -> list[Verification]:
    """Recette sans connexion : l'empreinte enregistrée correspond-elle au mot de passe fourni ?"""
    attendus = {profil: mot_de_passe_demo(profil) for _e, profil in comptes_demo()}
    resultats: list[Verification] = []
    for email, profil in comptes_demo():
        user = (
            await session.execute(select(Utilisateur).where(Utilisateur.email == email))
        ).scalar_one_or_none()
        if user is None:
            resultats.append(Verification(email, trouve=False))
            continue
        actives = (
            await session.execute(
                select(func.count())
                .select_from(JetonRenouvellement)
                .where(
                    JetonRenouvellement.utilisateur_id == user.id,
                    JetonRenouvellement.revoque_a.is_(None),
                )
            )
        ).scalar_one()
        resultats.append(
            Verification(
                email,
                trouve=True,
                conforme=verify_password(attendus[profil], user.mot_de_passe_hash),
                sessions_actives=actives,
            )
        )
    return resultats


async def main() -> None:
    from app.db.session import AsyncSessionLocal

    appliquer = "--appliquer" in sys.argv
    print("Variables :")
    for profil, variable in VARIABLES.items():
        etat = "fournie" if os.environ.get(variable, "").strip() else "absente"
        print(f"  {variable} : {etat} ({profil})")
    if "--verifier" in sys.argv:
        async with AsyncSessionLocal() as session:
            verifications = await verifier_mots_de_passe(session)
        print("Recette :")
        for v in verifications:
            if not v.trouve:
                print(f"  {v.email} : introuvable")
            else:
                etat = "conforme" if v.conforme else "NON CONFORME"
                print(f"  {v.email} : {etat}, {v.sessions_actives} session(s) mobile(s) active(s)")
        ok = all(v.trouve and v.conforme for v in verifications)
        print("Recette réussie." if ok else "Recette en échec.")
        sys.exit(0 if ok else 1)
    async with AsyncSessionLocal() as session:
        resultats = await remettre_mots_de_passe(session, appliquer=appliquer)
    print("Comptes :")
    for r in resultats:
        if not r.trouve:
            print(f"  {r.email} : introuvable, non créé")
        elif appliquer:
            print(f"  {r.email} : mot de passe remis, {r.sessions_fermees} session(s) fermée(s)")
        else:
            print(f"  {r.email} : présent")
    if not appliquer:
        print("Contrôle seul : rien n'a été écrit. Relancer avec --appliquer pour remettre.")


if __name__ == "__main__":
    asyncio.run(main())
