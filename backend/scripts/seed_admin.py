"""Seed / reset d'un administrateur fictif (dev / staging).

  python scripts/seed_admin.py
  python scripts/seed_admin.py --reset   # remet le mot de passe lu dans DEMO_ADMIN_PASSWORD
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password
from app.db.enums import RoleUtilisateur
from app.db.models import Utilisateur
from app.db.session import AsyncSessionLocal
from scripts.demo_identifiants import mot_de_passe_demo
from sqlalchemy import select

EMAIL = "admin@example.com"


async def main() -> None:
    reset = "--reset" in sys.argv
    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(Utilisateur).where(Utilisateur.email == EMAIL))
        admin = existing.scalar_one_or_none()
        if admin is not None:
            if reset:
                admin.mot_de_passe_hash = hash_password(mot_de_passe_demo("admin"))
                admin.role = RoleUtilisateur.admin
                await session.commit()
                print(f"Admin réinitialisé : {EMAIL}")
            else:
                print(f"Admin déjà présent : {EMAIL} (--reset pour remettre le mot de passe)")
            return
        admin = Utilisateur(
            nom="Admin Démo",
            role=RoleUtilisateur.admin,
            email=EMAIL,
            telephone="+24106000000",
            mot_de_passe_hash=hash_password(mot_de_passe_demo("admin")),
        )
        session.add(admin)
        await session.commit()
        print(f"Admin créé : {EMAIL}")


if __name__ == "__main__":
    asyncio.run(main())
