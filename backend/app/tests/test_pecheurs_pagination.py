"""Registre des pêcheurs paginé : plus de plafond silencieux à 200 (dette du 2026-12-11).

Le corps reste une liste (rétrocompatible avec le portail et l'application) ; le total
avant pagination est renvoyé dans l'en-tête `X-Total-Count`, comme pour les alertes.
Données fictives.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient

from app.tests.aides import creer_pecheur


@pytest.mark.asyncio
async def test_recherche_paginee_avec_total(client: AsyncClient, agent_headers: dict) -> None:
    marque = f"Pagine{uuid.uuid4().hex[:8]}"
    ids = set()
    for rang in range(3):
        p = await creer_pecheur(client, agent_headers, tag="PAG", nom=f"{marque}{rang}")
        ids.add(p["id"])

    page1 = await client.get(
        "/api/v1/pecheurs", headers=agent_headers, params={"q": marque, "limit": 2}
    )
    assert page1.status_code == 200, page1.text
    assert page1.headers["X-Total-Count"] == "3"
    assert len(page1.json()) == 2

    page2 = await client.get(
        "/api/v1/pecheurs",
        headers=agent_headers,
        params={"q": marque, "limit": 2, "offset": 2},
    )
    assert page2.status_code == 200, page2.text
    assert page2.headers["X-Total-Count"] == "3"
    assert len(page2.json()) == 1
    vus = {p["id"] for p in page1.json()} | {p["id"] for p in page2.json()}
    assert vus == ids


@pytest.mark.asyncio
async def test_registre_complet_au_dela_de_la_premiere_page(
    client: AsyncClient, agent_headers: dict
) -> None:
    for _ in range(3):
        await creer_pecheur(client, agent_headers, tag="PAG")

    defaut = await client.get("/api/v1/pecheurs", headers=agent_headers)
    assert defaut.status_code == 200, defaut.text
    total = int(defaut.headers["X-Total-Count"])
    assert total >= 3
    assert len(defaut.json()) == min(total, 200)

    # Parcours page par page : chaque pêcheur apparaît une fois, total respecté.
    vus: list[str] = []
    offset = 0
    while offset < total:
        page = await client.get(
            "/api/v1/pecheurs",
            headers=agent_headers,
            params={"limit": 7, "offset": offset},
        )
        assert page.status_code == 200, page.text
        vus.extend(p["id"] for p in page.json())
        offset += 7
    assert len(vus) == total
    assert len(set(vus)) == total


@pytest.mark.asyncio
async def test_parametres_de_pagination_bornes(client: AsyncClient, agent_headers: dict) -> None:
    for params in ({"limit": 0}, {"limit": 1001}, {"offset": -1}):
        resp = await client.get("/api/v1/pecheurs", headers=agent_headers, params=params)
        assert resp.status_code == 422, (params, resp.text)
