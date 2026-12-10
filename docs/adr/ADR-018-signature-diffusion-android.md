# ADR-018 : signature de diffusion de l'application Android

- **Statut :** Accepté le 2026-12-11 (demande de Christian : « fixe la signature »)
- **Date :** 2026-12-11
- **Décideurs :** Christian BEYEME (+ agent)
- **Liens :** `mobile/plugins/signature-diffusion.js`, `mobile/README.md`, [ADR-012](ADR-012-un-appareil-un-pecheur.md)

## Contexte

Jusqu'à la version 0.3.1, l'application publiée était signée avec la clé de débogage commune à tous les projets Android, dont le mot de passe est public. N'importe qui pouvait donc produire une application se faisant passer pour une mise à jour de CBM-PIGAP. Le dossier `android/` étant régénéré à chaque `expo prebuild --clean`, une modification manuelle de `build.gradle` ne tient pas.

## Décision

- Une clé de diffusion propre au projet (RSA 4096, PKCS12, valable jusqu'en 2054) est créée hors du dépôt, sur le poste de construction : `~/.pigap/signature/cbm-pigap-diffusion.jks`.
- Son chemin, son alias et ses mots de passe sont lus par Gradle dans `~/.gradle/gradle.properties` (`PIGAP_DIFFUSION_*`), jamais commités ni affichés.
- Le greffon `mobile/plugins/signature-diffusion.js`, déclaré dans `app.json`, réinscrit la signature à chaque régénération.
- Échec fermé : sans ces propriétés, une construction de diffusion s'arrête. Un essai local non diffusé peut forcer la clé de débogage par `-PpigapSignatureEssai=true`.
- Empreinte SHA-256 du certificat : `17:A3:D2:8E:CB:88:1F:35:F0:1C:B6:09:64:D3:A7:BE:2F:D9:F5:52:06:34:E0:02:AC:99:97:84:FF:C8:97:66`.

## Conséquences

- Les téléphones qui ont la version 0.3.1 ou antérieure ne peuvent pas recevoir la suivante par-dessus : Android refuse une mise à jour signée d'une autre clé. Il faut désinstaller puis installer. Avant de désinstaller, les déclarations et positions en attente d'envoi doivent être synchronisées, sinon elles sont perdues.
- L'identifiant Android transmis au serveur (ADR-012) dépend de la clé de signature : après réinstallation, un pêcheur réel déjà rattaché apparaît sur un nouvel appareil et doit faire libérer l'ancien par un agent. Les comptes de démonstration sont exemptés ; les données restent fictives jusqu'à la phase pilote (cahier §7).
- La clé et son mot de passe doivent être sauvegardés hors du poste (coffre de mots de passe de la société). Perdus, ils interdisent toute mise à jour de l'application déjà installée.
- Une publication future sur une boutique d'applications pourra réutiliser cette clé comme clé de téléversement.
