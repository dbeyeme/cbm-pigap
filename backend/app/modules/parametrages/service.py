"""Consultation, modification et rétablissement des paramétrages métier (ADR-017).

Le fichier du dépôt reste la valeur d'origine. Une modification faite depuis le
portail ajoute une version en base, qui s'applique aussitôt à tout le serveur ;
aucune version n'est effacée, et chacune peut être rétablie. Toute modification
est vérifiée par les lecteurs du service, motivée, et inscrite au journal d'accès.
"""

from __future__ import annotations

import asyncio
import copy
import uuid
from datetime import UTC, datetime
from typing import Any

import structlog
from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError, not_found
from app.core.regles import (
    charger_regles,
    charger_regles_fichier,
    entete_regle,
    essai_de_contenu,
    refus_de_l_essai,
    remplacer_surcharges,
    surcharge,
)
from app.db.models import LogAcces, ParametrageVersion, Utilisateur
from app.modules.parametrages.catalogue import CATALOGUE
from app.modules.parametrages.schemas import (
    ParametrageDetail,
    ParametrageResume,
    VersionHistorique,
)

logger = structlog.get_logger(__name__)

# Clés tenues par le serveur : la version est renumérotée à chaque enregistrement
_CLE_VERSION = "version"
_INTERVALLE_RAFRAICHISSEMENT_S = 60
_tache: asyncio.Task[None] | None = None


def _fiche(nom: str):
    fiche = CATALOGUE.get(nom)
    if fiche is None:
        raise not_found("Paramétrage introuvable.", "PARAMETRAGE_INTROUVABLE")
    return fiche


def _refus(message: str) -> ApiError:
    return ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, message, "PARAMETRAGE_INVALIDE")


# --------------------------------------------------------------------------- #
# Versions en vigueur, chargées en mémoire
# --------------------------------------------------------------------------- #


async def _dernieres_versions(db: AsyncSession) -> dict[str, ParametrageVersion]:
    recentes = (
        select(ParametrageVersion.nom, func.max(ParametrageVersion.numero).label("numero"))
        .group_by(ParametrageVersion.nom)
        .subquery()
    )
    lignes = await db.execute(
        select(ParametrageVersion).join(
            recentes,
            (ParametrageVersion.nom == recentes.c.nom)
            & (ParametrageVersion.numero == recentes.c.numero),
        )
    )
    return {v.nom: v for v in lignes.scalars()}


async def recharger(db: AsyncSession) -> None:
    """Met en mémoire la version en vigueur de chaque paramétrage modifié.

    Une version rétablie à l'origine (contenu vide) rend la main au fichier.
    """
    versions = await _dernieres_versions(db)
    remplacer_surcharges(
        {nom: v.contenu for nom, v in versions.items() if v.contenu and nom in CATALOGUE}
    )


async def _boucle_rafraichissement() -> None:
    from app.db.session import AsyncSessionLocal

    while True:
        try:
            async with AsyncSessionLocal() as db:
                await recharger(db)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 : le service continue sur les versions connues
            logger.warning("parametrages_rafraichissement_echec", cause=type(exc).__name__)
        await asyncio.sleep(_INTERVALLE_RAFRAICHISSEMENT_S)


def start_parametrages_background() -> None:
    """Charge les versions modifiées au démarrage puis les relit chaque minute,
    pour qu'une modification faite sur une autre instance du serveur s'applique ici."""
    global _tache
    if _tache is None:
        _tache = asyncio.create_task(_boucle_rafraichissement())


async def stop_parametrages_background() -> None:
    global _tache
    if _tache is not None:
        _tache.cancel()
        try:
            await _tache
        except asyncio.CancelledError:
            pass
        _tache = None


# --------------------------------------------------------------------------- #
# Lecture
# --------------------------------------------------------------------------- #


async def _auteurs(db: AsyncSession, ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not ids:
        return {}
    lignes = await db.execute(
        select(Utilisateur.id, Utilisateur.nom).where(Utilisateur.id.in_(ids))
    )
    return {i: n for i, n in lignes.all()}


def _resume(nom: str, version: ParametrageVersion | None, auteurs: dict) -> ParametrageResume:
    contenu = charger_regles(nom)
    entete = entete_regle(contenu)
    portail = version is not None and bool(version.contenu)
    return ParametrageResume(
        nom=nom,
        titre=CATALOGUE[nom].titre,
        note=str(contenu.get("note") or ""),
        statut=entete["statut"],
        version=entete["version"],
        valideurs=entete["valideurs"],
        origine="portail" if portail else "fichier",
        numero=version.numero if version is not None else 0,
        modifie_le=version.date_creation if version is not None else None,
        modifie_par=auteurs.get(version.auteur_id) if version is not None else None,
    )


async def lister(db: AsyncSession) -> list[ParametrageResume]:
    await recharger(db)
    versions = await _dernieres_versions(db)
    auteurs = await _auteurs(db, {v.auteur_id for v in versions.values() if v.auteur_id})
    return [_resume(nom, versions.get(nom), auteurs) for nom in CATALOGUE]


async def detail(db: AsyncSession, nom: str) -> ParametrageDetail:
    _fiche(nom)
    await recharger(db)
    lignes = (
        (
            await db.execute(
                select(ParametrageVersion)
                .where(ParametrageVersion.nom == nom)
                .order_by(ParametrageVersion.numero.desc())
            )
        )
        .scalars()
        .all()
    )
    auteurs = await _auteurs(db, {v.auteur_id for v in lignes if v.auteur_id})
    resume = _resume(nom, lignes[0] if lignes else None, auteurs)
    return ParametrageDetail(
        **resume.model_dump(),
        contenu=charger_regles(nom),
        contenu_origine=charger_regles_fichier(nom),
        historique=[
            VersionHistorique(
                numero=v.numero,
                date=v.date_creation,
                auteur=auteurs.get(v.auteur_id) if v.auteur_id else None,
                motif=v.motif,
                retablit_numero=v.retablit_numero,
                origine_fichier=not v.contenu,
            )
            for v in lignes
        ],
    )


# --------------------------------------------------------------------------- #
# Écriture
# --------------------------------------------------------------------------- #


def verifier(nom: str, contenu: dict[str, Any]) -> None:
    """Essaie `contenu` avec les lecteurs du service ; refuse ce qu'ils refusent."""
    actuel = charger_regles(nom)
    if set(contenu) != set(actuel):
        raise _refus(
            "La structure du paramétrage ne peut pas changer depuis le portail : "
            "seules les valeurs sont modifiables."
        )
    if not str(contenu.get("statut") or "").strip():
        raise _refus("Le statut du paramétrage est obligatoire.")
    with essai_de_contenu(nom, contenu):
        for lecteur in CATALOGUE[nom].lecteurs():
            try:
                lecteur()
            except ApiError as exc:
                details = refus_de_l_essai()
                if exc.code == "PARAMETRAGE_INVALIDE":
                    raise
                raise _refus(
                    "Ces valeurs ne peuvent pas s'appliquer. "
                    + (" ".join(details) if details else "Vérifiez les valeurs saisies.")
                ) from exc
            except (ValueError, TypeError, KeyError) as exc:
                raise _refus(
                    "Ces valeurs ne peuvent pas s'appliquer. Vérifiez les valeurs saisies."
                ) from exc


async def _prochain_numero(db: AsyncSession, nom: str) -> int:
    dernier = await db.scalar(
        select(func.max(ParametrageVersion.numero)).where(ParametrageVersion.nom == nom)
    )
    return int(dernier or 0) + 1


async def _enregistrer(
    db: AsyncSession,
    acteur: Utilisateur,
    nom: str,
    contenu: dict[str, Any],
    motif: str,
    retablit: int | None,
    action: str,
) -> ParametrageDetail:
    numero = await _prochain_numero(db, nom)
    db.add(
        ParametrageVersion(
            nom=nom,
            numero=numero,
            contenu=contenu,
            motif=motif,
            auteur_id=acteur.id,
            retablit_numero=retablit,
        )
    )
    db.add(
        LogAcces(
            utilisateur_id=acteur.id,
            ressource="parametrages",
            action=action,
            detail=f"{nom} n° {numero} : {motif}"[:1000],
        )
    )
    await db.commit()
    logger.info("parametrage_modifie", nom=nom, numero=numero, action=action)
    await recharger(db)
    return await detail(db, nom)


async def modifier(
    db: AsyncSession, acteur: Utilisateur, nom: str, contenu: dict[str, Any], motif: str
) -> ParametrageDetail:
    _fiche(nom)
    await recharger(db)
    nouveau = copy.deepcopy(contenu)
    numero = await _prochain_numero(db, nom)
    jour = datetime.now(UTC).date().isoformat()
    nouveau[_CLE_VERSION] = f"{jour} (portail n° {numero})"
    verifier(nom, nouveau)
    return await _enregistrer(db, acteur, nom, nouveau, motif, None, "modification")


async def retablir(
    db: AsyncSession, acteur: Utilisateur, nom: str, numero: int, motif: str
) -> ParametrageDetail:
    """Rétablit une version antérieure ; le numéro 0 rend la main au fichier d'origine."""
    _fiche(nom)
    await recharger(db)
    if numero == 0:
        if surcharge(nom) is None:
            raise ApiError(
                status.HTTP_409_CONFLICT,
                "Ce paramétrage applique déjà la valeur d'origine.",
                "PARAMETRAGE_DEJA_ORIGINE",
            )
        verifier(nom, charger_regles_fichier(nom))
        return await _enregistrer(db, acteur, nom, {}, motif, 0, "retablissement")
    ancienne = await db.scalar(
        select(ParametrageVersion).where(
            ParametrageVersion.nom == nom, ParametrageVersion.numero == numero
        )
    )
    if ancienne is None:
        raise not_found("Version introuvable.", "PARAMETRAGE_VERSION_INTROUVABLE")
    contenu = copy.deepcopy(ancienne.contenu) if ancienne.contenu else None
    if contenu is None:
        return await retablir(db, acteur, nom, 0, motif)
    nouveau_numero = await _prochain_numero(db, nom)
    jour = datetime.now(UTC).date().isoformat()
    contenu[_CLE_VERSION] = f"{jour} (portail n° {nouveau_numero}, reprise du n° {numero})"
    # La version rétablie est vérifiée à nouveau : le code a pu changer depuis
    verifier(nom, contenu)
    return await _enregistrer(db, acteur, nom, contenu, motif, numero, "retablissement")
