"""Mots de passe de démonstration hors du code (dépôt public) et remise sans réensemencement."""

from __future__ import annotations

import hashlib
import re
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from scripts import demo_identifiants
from scripts.demo_identifiants import IdentifiantManquant, mot_de_passe_demo
from scripts.remise_mots_de_passe_demo import (
    comptes_demo,
    remettre_mots_de_passe,
    verifier_mots_de_passe,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.db.enums import RoleUtilisateur
from app.db.models import JetonRenouvellement, Utilisateur

RACINE = Path(__file__).resolve().parents[3]

# Anciens mots de passe de démonstration publiés dans l'historique du dépôt :
# ils ne doivent plus apparaître dans les scripts, le portail ni l'application.
ANCIENS = re.compile(r"(Admin|Agent|Autorite)Pass123!|PecheurPass1!")


@pytest.fixture(autouse=True)
def _tirages_neufs(monkeypatch):
    for variable in demo_identifiants.VARIABLES.values():
        monkeypatch.delenv(variable, raising=False)
    demo_identifiants.oublier_tirages()
    yield
    demo_identifiants.oublier_tirages()


def test_variable_fournie_est_utilisee(monkeypatch):
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "valeur-fournie-1")
    assert mot_de_passe_demo("admin") == "valeur-fournie-1"


def test_valeur_trop_courte_refusee(monkeypatch):
    monkeypatch.setenv("DEMO_AGENT_PASSWORD", "court")
    with pytest.raises(IdentifiantManquant):
        mot_de_passe_demo("agent")


def test_production_sans_variable_refusee(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(IdentifiantManquant):
        mot_de_passe_demo("autorite")


def test_hors_production_tirage_stable_pour_le_passage(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "development")
    premier = mot_de_passe_demo("pecheur")
    assert len(premier) >= demo_identifiants.LONGUEUR_MIN
    assert mot_de_passe_demo("pecheur") == premier
    assert mot_de_passe_demo("admin") != premier


@pytest.mark.parametrize(
    "dossier",
    ["backend/scripts", "web/src", "mobile/src"],
)
def test_aucun_ancien_mot_de_passe_dans_les_sources(dossier):
    fautifs = [
        str(f.relative_to(RACINE))
        for f in (RACINE / dossier).rglob("*")
        if f.is_file()
        and f.suffix in {".py", ".ts", ".tsx", ".js", ".json", ".md"}
        and ANCIENS.search(f.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert fautifs == []


async def _compte(session: AsyncSession, email: str) -> Utilisateur:
    user = (
        await session.execute(select(Utilisateur).where(Utilisateur.email == email))
    ).scalar_one_or_none()
    if user is None:
        user = Utilisateur(
            nom="Démo test",
            role=RoleUtilisateur.admin,
            email=email,
            mot_de_passe_hash=hash_password("ancienne-valeur"),
        )
        session.add(user)
    else:
        user.mot_de_passe_hash = hash_password("ancienne-valeur")
    await session.flush()
    return user


async def test_remise_controle_puis_application(engine, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    for profil, variable in demo_identifiants.VARIABLES.items():
        monkeypatch.setenv(variable, f"nouvelle-{profil}-1")

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    email_admin = comptes_demo()[0][0]
    async with factory() as session:
        admin = await _compte(session, email_admin)
        jeton = JetonRenouvellement(
            utilisateur_id=admin.id,
            famille=uuid.uuid4(),
            empreinte=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
            expire_a=datetime.now(UTC) + timedelta(days=1),
        )
        session.add(jeton)
        await session.commit()
        admin_id, jeton_id = admin.id, jeton.id

    # Contrôle seul : rien n'est écrit.
    async with factory() as session:
        resultats = await remettre_mots_de_passe(session, appliquer=False)
    assert len(resultats) == 8
    async with factory() as session:
        admin = await session.get(Utilisateur, admin_id)
        assert verify_password("ancienne-valeur", admin.mot_de_passe_hash)

    # Application : nouveau mot de passe, session mobile fermée.
    async with factory() as session:
        resultats = await remettre_mots_de_passe(session, appliquer=True)
    remis = {r.email: r for r in resultats}
    assert remis[email_admin].trouve and remis[email_admin].sessions_fermees >= 1
    async with factory() as session:
        admin = await session.get(Utilisateur, admin_id)
        assert verify_password("nouvelle-admin-1", admin.mot_de_passe_hash)
        assert not verify_password("ancienne-valeur", admin.mot_de_passe_hash)
        jeton = await session.get(JetonRenouvellement, jeton_id)
        assert jeton.revoque_a is not None

    # Recette sans connexion : empreinte conforme au mot de passe fourni.
    async with factory() as session:
        verifs = {v.email: v for v in await verifier_mots_de_passe(session)}
    assert verifs[email_admin].conforme
    assert verifs[email_admin].sessions_actives == 0
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "autre-valeur-1")
    async with factory() as session:
        verifs = {v.email: v for v in await verifier_mots_de_passe(session)}
    assert not verifs[email_admin].conforme


async def test_remise_production_sans_variable_n_ecrit_rien(engine, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "nouvelle-admin-2")  # les autres manquent
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    email_admin = comptes_demo()[0][0]
    async with factory() as session:
        admin = await _compte(session, email_admin)
        await session.commit()
        admin_id = admin.id
    async with factory() as session:
        with pytest.raises(IdentifiantManquant):
            await remettre_mots_de_passe(session, appliquer=True)
    async with factory() as session:
        admin = await session.get(Utilisateur, admin_id)
        assert verify_password("ancienne-valeur", admin.mot_de_passe_hash)
