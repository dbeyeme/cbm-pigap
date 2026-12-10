/**
 * Signature de diffusion de l'application Android (ADR-018).
 *
 * `expo prebuild --clean` régénère `android/` : ce greffon y réinscrit à chaque
 * fois la signature de diffusion, pour qu'aucune version publiée ne parte signée
 * avec la clé de débogage commune.
 *
 * La clé et ses mots de passe ne sont jamais dans le dépôt : Gradle les lit dans
 * `~/.gradle/gradle.properties` (PIGAP_DIFFUSION_STORE_FILE, _KEY_ALIAS,
 * _STORE_PASSWORD, _KEY_PASSWORD). Échec fermé : sans elles, la construction de
 * diffusion s'arrête. Pour un essai local non diffusé seulement :
 * `./gradlew assembleRelease -PpigapSignatureEssai=true` (clé de débogage).
 */
const { withAppBuildGradle } = require('expo/config-plugins');

const MARQUE = '// pigap:signature-diffusion';

const BLOC_SIGNATURE = `
        ${MARQUE}
        diffusion {
            if (findProperty('PIGAP_DIFFUSION_STORE_FILE')) {
                storeFile file(findProperty('PIGAP_DIFFUSION_STORE_FILE'))
                storePassword findProperty('PIGAP_DIFFUSION_STORE_PASSWORD')
                keyAlias findProperty('PIGAP_DIFFUSION_KEY_ALIAS')
                keyPassword findProperty('PIGAP_DIFFUSION_KEY_PASSWORD')
            }
        }`;

const SIGNATURE_RELEASE = `
            ${MARQUE}
            if (findProperty('pigapSignatureEssai') == 'true') {
                signingConfig signingConfigs.debug
            } else if (findProperty('PIGAP_DIFFUSION_STORE_FILE')) {
                signingConfig signingConfigs.diffusion
            } else {
                gradle.taskGraph.whenReady { graph ->
                    if (graph.allTasks.any { it.name.toLowerCase().contains('release') }) {
                        throw new GradleException(
                            "Signature de diffusion absente : renseignez PIGAP_DIFFUSION_* dans ~/.gradle/gradle.properties (mobile/README.md), " +
                            "ou ajoutez -PpigapSignatureEssai=true pour un essai local non diffusé."
                        )
                    }
                }
            }`;

function inscrireSignature(gradle) {
  if (gradle.includes(MARQUE)) return gradle;
  const avecBloc = gradle.replace(/signingConfigs \{\n/, (m) => `${m}${BLOC_SIGNATURE}\n`);
  const release = /(release \{\n)([\s\S]*?)signingConfig signingConfigs\.debug\n/;
  if (avecBloc === gradle || !release.test(avecBloc)) {
    throw new Error('signature-diffusion : structure de android/app/build.gradle inattendue');
  }
  return avecBloc.replace(release, (_m, entete, avant) => `${entete}${avant}${SIGNATURE_RELEASE.trimStart()}\n`);
}

module.exports = function withSignatureDiffusion(config) {
  return withAppBuildGradle(config, (cfg) => {
    cfg.modResults.contents = inscrireSignature(cfg.modResults.contents);
    return cfg;
  });
};

module.exports.inscrireSignature = inscrireSignature;
