"""Schémas des paramétrages modifiables depuis le portail (ADR-017)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ParametrageResume(BaseModel):
    nom: str
    titre: str
    note: str
    statut: str
    version: str
    valideurs: list[str]
    # « fichier » : valeur d'origine du dépôt ; « portail » : version modifiée en ligne
    origine: Literal["fichier", "portail"]
    numero: int
    modifie_le: datetime | None
    modifie_par: str | None


class VersionHistorique(BaseModel):
    numero: int
    date: datetime
    auteur: str | None
    motif: str
    retablit_numero: int | None
    # Retour à la valeur d'origine du dépôt
    origine_fichier: bool


class ParametrageDetail(ParametrageResume):
    contenu: dict[str, Any]
    contenu_origine: dict[str, Any]
    historique: list[VersionHistorique]


class ModificationParametrage(BaseModel):
    contenu: dict[str, Any]
    motif: str = Field(..., min_length=5, max_length=1000)


class RetablissementParametrage(BaseModel):
    # 0 : valeur d'origine du dépôt
    numero: int = Field(..., ge=0)
    motif: str = Field(..., min_length=5, max_length=1000)
