"""Routes des paramétrages métier (ADR-017).

Lecture : administrateurs et autorités. Modification et rétablissement :
administrateurs seulement, avec un motif conservé dans l'historique.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import DbSession, require_role
from app.db.enums import RoleUtilisateur
from app.db.models import Utilisateur
from app.modules.parametrages import service
from app.modules.parametrages.schemas import (
    ModificationParametrage,
    ParametrageDetail,
    ParametrageResume,
    RetablissementParametrage,
)

router = APIRouter(prefix="/parametrages", tags=["parametrages"])

Lecteur = Annotated[
    Utilisateur, Depends(require_role(RoleUtilisateur.admin, RoleUtilisateur.autorite))
]
Administrateur = Annotated[Utilisateur, Depends(require_role(RoleUtilisateur.admin))]


@router.get("", response_model=list[ParametrageResume])
async def lister_parametrages(db: DbSession, _: Lecteur) -> list[ParametrageResume]:
    """Paramétrages métier, leur statut et leur dernière modification."""
    return await service.lister(db)


@router.get("/{nom}", response_model=ParametrageDetail)
async def lire_parametrage(nom: str, db: DbSession, _: Lecteur) -> ParametrageDetail:
    """Valeurs en vigueur, valeurs d'origine et historique des modifications."""
    return await service.detail(db, nom)


@router.put("/{nom}", response_model=ParametrageDetail)
async def modifier_parametrage(
    nom: str, payload: ModificationParametrage, db: DbSession, acteur: Administrateur
) -> ParametrageDetail:
    """Enregistre de nouvelles valeurs, vérifiées avant de s'appliquer."""
    return await service.modifier(db, acteur, nom, payload.contenu, payload.motif)


@router.post("/{nom}/retablissement", response_model=ParametrageDetail)
async def retablir_parametrage(
    nom: str, payload: RetablissementParametrage, db: DbSession, acteur: Administrateur
) -> ParametrageDetail:
    """Rétablit une version antérieure (0 : valeur d'origine du dépôt)."""
    return await service.retablir(db, acteur, nom, payload.numero, payload.motif)
