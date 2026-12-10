"""Paramétrages modifiables depuis le portail (ADR-017).

Couvre : lecture réservée (admin, autorité), modification par l'administrateur
seul, vérification par les lecteurs du service, application immédiate, motif et
historique, rétablissement d'une version et de la valeur d'origine, journal
d'accès, édition des états de traitement des alertes.
"""

from __future__ import annotations

import copy

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.regles import charger_regles, remplacer_surcharges
from app.db.enums import RoleUtilisateur
from app.db.models import LogAcces, ParametrageVersion
from app.modules.alertes.traitement import regle_traitement
from app.modules.appareils.regles import regle_appareils
from app.modules.parametrages.catalogue import CATALOGUE
from app.tests.conftest import _headers_pour_role

URL = "/api/v1/parametrages"
MOTIF = "Ajustement demandé après la réunion du comité."


@pytest_asyncio.fixture(autouse=True)
async def _parametrages_propres(engine):
    """Chaque essai part des fichiers du dépôt et n'en laisse aucune trace."""
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def _vider() -> None:
        async with session_factory() as s:
            await s.execute(delete(ParametrageVersion))
            await s.commit()
        remplacer_surcharges({})

    await _vider()
    yield
    await _vider()


@pytest.mark.asyncio
async def test_lecture_reservee(client: AsyncClient, admin_headers, agent_headers, engine) -> None:
    assert (await client.get(URL)).status_code == 401
    assert (await client.get(URL, headers=agent_headers)).status_code == 403
    autorite = await _headers_pour_role(engine, RoleUtilisateur.autorite, "Autorité Test")
    liste = await client.get(URL, headers=autorite)
    assert liste.status_code == 200, liste.text
    noms = [p["nom"] for p in liste.json()]
    assert noms == list(CATALOGUE)
    assert all(p["origine"] == "fichier" and p["numero"] == 0 for p in liste.json())
    # L'autorité lit mais ne modifie pas
    detail = (await client.get(f"{URL}/appareils", headers=autorite)).json()
    refus = await client.put(
        f"{URL}/appareils", headers=autorite, json={"contenu": detail["contenu"], "motif": MOTIF}
    )
    assert refus.status_code == 403
    assert (await client.get(f"{URL}/inconnu", headers=admin_headers)).status_code == 404


@pytest.mark.asyncio
async def test_tous_les_parametrages_se_lisent(client: AsyncClient, admin_headers) -> None:
    for nom in CATALOGUE:
        r = await client.get(f"{URL}/{nom}", headers=admin_headers)
        assert r.status_code == 200, (nom, r.text)
        assert r.json()["contenu"] == r.json()["contenu_origine"]


@pytest.mark.asyncio
async def test_modification_appliquee_puis_retablie(
    client: AsyncClient, admin_headers, engine
) -> None:
    origine = regle_appareils().fenetre_exclusivite_minutes
    detail = (await client.get(f"{URL}/appareils", headers=admin_headers)).json()
    contenu = copy.deepcopy(detail["contenu"])
    contenu["appareils"]["fenetre_exclusivite_minutes"] = 45

    # Motif obligatoire
    sans_motif = await client.put(
        f"{URL}/appareils", headers=admin_headers, json={"contenu": contenu, "motif": ""}
    )
    assert sans_motif.status_code == 422

    r = await client.put(
        f"{URL}/appareils", headers=admin_headers, json={"contenu": contenu, "motif": MOTIF}
    )
    assert r.status_code == 200, r.text
    corps = r.json()
    assert corps["origine"] == "portail" and corps["numero"] == 1
    assert corps["modifie_par"] == "Admin Test"
    assert "portail n° 1" in corps["version"]
    assert corps["historique"][0]["motif"] == MOTIF
    # Appliqué aussitôt par le service, sans toucher au fichier
    assert regle_appareils().fenetre_exclusivite_minutes == 45
    assert corps["contenu_origine"]["appareils"]["fenetre_exclusivite_minutes"] == origine

    # Seconde modification puis rétablissement de la première
    contenu["appareils"]["fenetre_exclusivite_minutes"] = 50
    r2 = await client.put(
        f"{URL}/appareils", headers=admin_headers, json={"contenu": contenu, "motif": MOTIF}
    )
    assert r2.json()["numero"] == 2 and regle_appareils().fenetre_exclusivite_minutes == 50
    r3 = await client.post(
        f"{URL}/appareils/retablissement",
        headers=admin_headers,
        json={"numero": 1, "motif": "Retour à la valeur précédente."},
    )
    assert r3.status_code == 200, r3.text
    assert r3.json()["numero"] == 3 and r3.json()["historique"][0]["retablit_numero"] == 1
    assert regle_appareils().fenetre_exclusivite_minutes == 45

    # Retour à la valeur d'origine du dépôt
    r4 = await client.post(
        f"{URL}/appareils/retablissement",
        headers=admin_headers,
        json={"numero": 0, "motif": "Retour à la valeur d'origine."},
    )
    assert r4.status_code == 200, r4.text
    assert r4.json()["origine"] == "fichier" and r4.json()["historique"][0]["origine_fichier"]
    assert regle_appareils().fenetre_exclusivite_minutes == origine
    deja = await client.post(
        f"{URL}/appareils/retablissement",
        headers=admin_headers,
        json={"numero": 0, "motif": "Retour à la valeur d'origine."},
    )
    assert deja.status_code == 409

    # Chaque changement est inscrit au journal d'accès
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as s:
        actions = (
            (await s.execute(select(LogAcces.action).where(LogAcces.ressource == "parametrages")))
            .scalars()
            .all()
        )
    assert actions.count("modification") >= 2 and actions.count("retablissement") >= 2


@pytest.mark.asyncio
async def test_valeurs_refusees_jamais_enregistrees(client: AsyncClient, admin_headers) -> None:
    detail = (await client.get(f"{URL}/sorties", headers=admin_headers)).json()
    contenu = copy.deepcopy(detail["contenu"])
    contenu["sorties"]["tolerance_retard_minutes"] = -5
    r = await client.put(
        f"{URL}/sorties", headers=admin_headers, json={"contenu": contenu, "motif": MOTIF}
    )
    assert r.status_code == 422 and r.json()["code"] == "PARAMETRAGE_INVALIDE"
    assert "doit être" in r.json()["detail"]
    # Structure figée : une clé ajoutée ou retirée est refusée
    contenu = copy.deepcopy(detail["contenu"])
    contenu["inconnu"] = 1
    r = await client.put(
        f"{URL}/sorties", headers=admin_headers, json={"contenu": contenu, "motif": MOTIF}
    )
    assert r.status_code == 422
    assert charger_regles("sorties") == detail["contenu"]
    liste = (await client.get(URL, headers=admin_headers)).json()
    assert all(p["origine"] == "fichier" for p in liste)


@pytest.mark.asyncio
async def test_etats_des_alertes_editables(client: AsyncClient, admin_headers) -> None:
    detail = (await client.get(f"{URL}/alertes_traitement", headers=admin_headers)).json()
    contenu = copy.deepcopy(detail["contenu"])
    traitement = contenu["traitement"]

    # Nouvel état « Transmise au parquet », ouvert, accessible depuis la vérification
    traitement["etats"].insert(
        3,
        {
            "code": "transmise_parquet",
            "libelle": "Transmise au parquet",
            "ouvert": True,
            "statut_historique": "nouvelle",
        },
    )
    traitement["transitions"]["transmise_parquet"] = ["cloturee_fondee", "prise_en_charge"]
    traitement["transitions"]["en_verification"].append("transmise_parquet")
    traitement["etats"][0]["libelle"] = "Nouvelle, à traiter"
    r = await client.put(
        f"{URL}/alertes_traitement",
        headers=admin_headers,
        json={"contenu": contenu, "motif": MOTIF},
    )
    assert r.status_code == 200, r.text
    regle, _d, _e = regle_traitement()
    assert regle.etat("transmise_parquet") is not None
    assert regle.permis("en_verification", "transmise_parquet")
    assert regle.libelle("a_traiter") == "Nouvelle, à traiter"
    etats = (await client.get("/api/v1/alertes/etats", headers=admin_headers)).json()
    assert "transmise_parquet" in str(etats)

    # Un état sans issue est refusé
    casse = copy.deepcopy(contenu)
    casse["traitement"]["transitions"]["transmise_parquet"] = []
    r = await client.put(
        f"{URL}/alertes_traitement", headers=admin_headers, json={"contenu": casse, "motif": MOTIF}
    )
    assert r.status_code == 422 and "Transmise au parquet" in r.json()["detail"]

    # Sans état de clôture : refusé
    casse = copy.deepcopy(contenu)
    for e in casse["traitement"]["etats"]:
        e["ouvert"] = True
    r = await client.put(
        f"{URL}/alertes_traitement", headers=admin_headers, json={"contenu": casse, "motif": MOTIF}
    )
    assert r.status_code == 422

    # Transition vers un état inconnu : refusée par le lecteur du service
    casse = copy.deepcopy(contenu)
    casse["traitement"]["transitions"]["a_traiter"].append("fantome")
    r = await client.put(
        f"{URL}/alertes_traitement", headers=admin_headers, json={"contenu": casse, "motif": MOTIF}
    )
    assert r.status_code == 422
