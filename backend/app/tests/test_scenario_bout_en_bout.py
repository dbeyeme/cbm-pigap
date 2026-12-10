"""Scénario de bout en bout du cahier (§9 Phase 2, dernier jalon, et §13).

Un seul enchaînement, entièrement par l'API et sans intervention manuelle :

1. M1 : un agent inscrit un pêcheur et son embarcation, puis le retrouve par recherche.
2. M3 et M5 : l'agent publie une zone interdite et un quota d'espèce.
3. M2 : le pêcheur, connecté, envoie sa trajectoire ; elle se relit dans l'ordre.
4. M4 : les déclarations saisies hors ligne sont synchronisées ; le rejeu réseau
   ne crée ni doublon ni double comptage.
5. M5 et M7 : le contrôle zone et quota produit les alertes, chacune avec son
   champ `declencheur`.
6. M6 : le tableau de bord affiche les chiffres exacts et les alertes actives ;
   il reste fermé au pêcheur.

Données fictives. La période des captures est tirée au hasard dans un futur
lointain (années 2070 à 2094) pour ne croiser ni les autres tests ni les écrans du jour.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.tests.aides import MOT_DE_PASSE, connexion, instant_isole

ZONE_RING = [[9.18, 0.38], [9.22, 0.38], [9.22, 0.42], [9.18, 0.42], [9.18, 0.38]]
POINT_DANS_ZONE = [9.20, 0.40]
# Relevés en mer (estuaire), hors de la zone interdite ci-dessus.
TRAJECTOIRE = [[9.12, 0.38], [9.115, 0.375], [9.11, 0.37]]


def _periode() -> tuple[date, datetime]:
    jour = date(2070, 1, 1) + timedelta(days=uuid.uuid4().int % 9000)
    return jour, datetime(jour.year, jour.month, jour.day, 6, 30, tzinfo=UTC)


def _declaration(
    pecheur_id: str,
    embarcation_id: str,
    quand: datetime,
    *,
    espece: str,
    quantite_kg: float,
    position: list[float] | None = None,
) -> dict:
    corps: dict = {
        "id": str(uuid.uuid4()),  # identifiant attribué hors ligne par l'application
        "pecheur_id": pecheur_id,
        "embarcation_id": embarcation_id,
        "espece": espece,
        "quantite_kg": quantite_kg,
        "methode": "filet",
        "point_debarquement": "Owendo",
        "date_capture": quand.isoformat(),
    }
    if position is not None:
        corps["position_capture"] = {"type": "Point", "coordinates": position}
    return corps


@pytest.mark.asyncio
async def test_scenario_complet_declaration_a_tableau_de_bord(
    client: AsyncClient, agent_headers: dict, admin_headers: dict
) -> None:
    suffix = uuid.uuid4().hex[:8]
    licence = f"LIC-E2E-{suffix}"
    email = f"pecheur.e2e.{suffix}@example.com"

    # 1. M1 : inscription par l'agent, puis recherche par nom et par licence.
    pecheur = await client.post(
        "/api/v1/pecheurs",
        headers=agent_headers,
        json={
            "nom": f"Scenario{suffix}",
            "prenom": "Bout",
            "numero_licence": licence,
            "email": email,
            "mot_de_passe": MOT_DE_PASSE,
        },
    )
    assert pecheur.status_code == 201, pecheur.text
    pecheur_id = pecheur.json()["id"]
    embarcation = await client.post(
        "/api/v1/embarcations",
        headers=agent_headers,
        json={
            "pecheur_id": pecheur_id,
            "nom": f"Pirogue E2E {suffix}",
            "immatriculation": f"GA-E2E-{suffix}",
            "type": "pirogue",
        },
    )
    assert embarcation.status_code == 201, embarcation.text
    embarcation_id = embarcation.json()["id"]
    for terme in (f"Scenario{suffix}", licence):
        trouve = await client.get("/api/v1/pecheurs", headers=agent_headers, params={"q": terme})
        assert trouve.status_code == 200, trouve.text
        assert [p["id"] for p in trouve.json()] == [pecheur_id]

    # 2. M3 et M5 : zone interdite et quota de crevette (100 kg) sur la période.
    jour, quand = _periode()
    zone = await client.post(
        "/api/v1/zones",
        headers=agent_headers,
        json={
            "nom": f"Interdite E2E {suffix}",
            "type": "interdite",
            "geometrie": {"type": "Polygon", "coordinates": [ZONE_RING]},
            "actif": True,
        },
    )
    assert zone.status_code == 201, zone.text
    zone_id = zone.json()["id"]
    quota = await client.post(
        "/api/v1/quotas",
        headers=agent_headers,
        json={
            "espece": "crevette",
            "periode_debut": jour.isoformat(),
            "periode_fin": jour.isoformat(),
            "volume_autorise_kg": 100.0,
        },
    )
    assert quota.status_code == 201, quota.text
    quota_id = quota.json()["id"]

    # 3. M2 : le pêcheur se connecte et envoie sa trajectoire, dans le désordre.
    pecheur_headers = await connexion(client, email)
    depart = instant_isole()
    envoi = await client.post(
        "/api/v1/positions/batch",
        headers=pecheur_headers,
        json={
            "positions": [
                {
                    "embarcation_id": embarcation_id,
                    "position": {"type": "Point", "coordinates": TRAJECTOIRE[i]},
                    "horodatage": (depart + timedelta(minutes=10 * i)).isoformat(),
                    "source": "mobile",
                }
                for i in (2, 0, 1)
            ]
        },
    )
    assert envoi.status_code == 201, envoi.text
    trajectoire = await client.get(
        "/api/v1/positions/trajectory",
        headers=agent_headers,
        params={"embarcation_id": embarcation_id},
    )
    assert trajectoire.status_code == 200, trajectoire.text
    points = trajectoire.json()
    assert len(points) == 3
    assert [p["horodatage"] for p in points] == sorted(p["horodatage"] for p in points)
    for recu, attendu in zip(points, TRAJECTOIRE, strict=True):
        assert recu["position"]["coordinates"] == pytest.approx(attendu, abs=1e-6)

    # 4. M4 : déclarations saisies hors ligne, synchronisées au retour du réseau.
    declarations = [
        _declaration(pecheur_id, embarcation_id, quand, espece="crevette", quantite_kg=50.0),
        _declaration(pecheur_id, embarcation_id, quand, espece="crevette", quantite_kg=45.0),
        _declaration(
            pecheur_id,
            embarcation_id,
            quand,
            espece="capitaine",
            quantite_kg=7.5,
            position=POINT_DANS_ZONE,
        ),
    ]
    ids = {d["id"] for d in declarations}
    sync = await client.post(
        "/api/v1/captures/sync", headers=pecheur_headers, json={"captures": declarations}
    )
    assert sync.status_code == 200, sync.text
    assert {str(x) for x in sync.json()["accepts"]} == ids
    assert sync.json()["duplicates"] == []
    assert sync.json()["rejects"] == []

    # Rejeu (coupure pendant l'accusé de réception) : aucun doublon, aucun double comptage.
    rejeu = await client.post(
        "/api/v1/captures/sync", headers=pecheur_headers, json={"captures": declarations}
    )
    assert rejeu.status_code == 200, rejeu.text
    assert rejeu.json()["accepts"] == []
    assert {str(x) for x in rejeu.json()["duplicates"]} == ids

    en_base = await client.get(
        "/api/v1/captures", headers=agent_headers, params={"pecheur_id": pecheur_id}
    )
    assert en_base.status_code == 200, en_base.text
    assert sorted(c["id"] for c in en_base.json()) == sorted(ids)

    # 5. M5 et M7 : quota consommé à 95 %, alertes de quota et d'intrusion tracées.
    quota_lu = await client.get(f"/api/v1/quotas/{quota_id}", headers=agent_headers)
    assert quota_lu.status_code == 200, quota_lu.text
    assert quota_lu.json()["volume_consomme_kg"] == 95.0
    assert quota_lu.json()["taux_consommation"] == pytest.approx(0.95)

    alertes_quota = await client.get(
        "/api/v1/alertes", headers=agent_headers, params={"type": "depassement_quota"}
    )
    assert alertes_quota.status_code == 200, alertes_quota.text
    seuils = [
        a["declencheur"]["seuil"]
        for a in alertes_quota.json()
        if a["declencheur"].get("quota_id") == quota_id
    ]
    assert seuils == [0.9], seuils  # 90 % franchi, 100 % non atteint

    alertes_zone = await client.get(
        "/api/v1/alertes",
        headers=agent_headers,
        params={"type": "zone_interdite", "embarcation_id": embarcation_id},
    )
    assert alertes_zone.status_code == 200, alertes_zone.text
    intrusions = [a for a in alertes_zone.json() if a["declencheur"].get("zone_id") == zone_id]
    assert len(intrusions) == 1, alertes_zone.json()
    assert intrusions[0]["declencheur"]["regle"] == "intrusion_zone_interdite"

    # 6. M6 : chiffres exacts de la période et alertes actives au tableau de bord.
    tableau = await client.get(
        "/api/v1/dashboard",
        headers=admin_headers,
        params={"debut": f"{jour}T00:00:00Z", "fin": f"{jour}T23:59:59Z"},
    )
    assert tableau.status_code == 200, tableau.text
    corps = tableau.json()
    assert corps["volume_total_kg"] == 102.5
    repartition = {r["espece"]: r["volume_kg"] for r in corps["repartition_especes"]}
    assert repartition == {"crevette": 95.0, "capitaine": 7.5}
    actives = {a["id"] for a in corps["alertes_actives"]}
    quota_actives = [
        a["id"] for a in alertes_quota.json() if a["declencheur"].get("quota_id") == quota_id
    ]
    assert set(quota_actives) <= actives
    assert intrusions[0]["id"] in actives
    zones_actives = [z for z in corps["zones_forte_activite"] if z["label"] == zone.json()["nom"]]
    assert zones_actives and zones_actives[0]["volume_kg"] == 7.5

    # Le pêcheur ne voit pas le tableau de bord des autorités.
    refus = await client.get("/api/v1/dashboard", headers=pecheur_headers)
    assert refus.status_code == 403, refus.text
