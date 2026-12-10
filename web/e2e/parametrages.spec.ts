import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { expect, test, type Page } from '@playwright/test';

/**
 * Paramétrages (ADR-017) : écran d'administration servi par une API simulée,
 * à partir du paramétrage réel des états d'alerte. Aucun serveur ni secret.
 */

const ici = dirname(fileURLToPath(import.meta.url));
const ALERTES = JSON.parse(
  readFileSync(resolve(ici, '../../backend/app/data/regles/alertes_traitement.json'), 'utf-8'),
);

const RESUME = {
  nom: 'alertes_traitement',
  titre: 'Traitement des alertes',
  note: ALERTES.note,
  statut: ALERTES.statut,
  version: ALERTES.version,
  valideurs: ALERTES.valideurs,
  origine: 'fichier',
  numero: 0,
  modifie_le: null,
  modifie_par: null,
};

async function preparer(page: Page, envois: unknown[]) {
  await page.addInitScript(() => {
    window.sessionStorage.setItem('pigap.jeton', 'jeton-essai');
    window.sessionStorage.setItem('pigap.page', 'admin');
  });
  await page.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url());
    const chemin = url.pathname;
    const methode = route.request().method();
    if (chemin.endsWith('/auth/me')) {
      return route.fulfill({ json: { id: 'admin-essai', nom: 'Administratrice Essai', role: 'admin', email: null } });
    }
    if (chemin.endsWith('/parametrages')) return route.fulfill({ json: [RESUME] });
    if (chemin.endsWith('/parametrages/alertes_traitement')) {
      if (methode === 'PUT') {
        const corps = route.request().postDataJSON();
        envois.push(corps);
        return route.fulfill({
          json: {
            ...RESUME,
            origine: 'portail',
            numero: 1,
            contenu: corps.contenu,
            contenu_origine: ALERTES,
            historique: [
              { numero: 1, date: '2026-12-11T10:00:00Z', auteur: 'Administratrice Essai', motif: corps.motif, retablit_numero: null, origine_fichier: false },
            ],
          },
        });
      }
      return route.fulfill({ json: { ...RESUME, contenu: ALERTES, contenu_origine: ALERTES, historique: [] } });
    }
    return route.fulfill({ json: [] });
  });
}

test('états des alertes éditables avec motif', async ({ page }, info) => {
  const envois: { contenu: { traitement: { etats: { code: string }[] } }; motif: string }[] = [];
  await preparer(page, envois);
  await page.goto('/');
  await page.getByRole('tab', { name: 'Paramétrages' }).click();
  await expect(page.getByRole('cell', { name: /Traitement des alertes/ })).toBeVisible();
  await page.getByRole('button', { name: 'Ouvrir', exact: true }).click();
  await expect(page.getByRole('tab', { name: 'États de traitement' })).toBeVisible();
  await page.waitForTimeout(600);
  await page.screenshot({ path: `test-results/parametrages-ouvert-${info.project.name}.png` });
  await page.getByRole('tab', { name: 'Valeurs' }).click();
  await page.screenshot({ path: `test-results/parametrages-valeurs-${info.project.name}.png` });
  await page.getByRole('tab', { name: 'États de traitement' }).click();

  await page.getByPlaceholder('Par exemple : Transmise au parquet').fill('Transmise au parquet');
  await page.getByRole('button', { name: 'Ajouter l’état' }).click();
  await expect(page.getByLabel('Libellé de l’état Transmise au parquet')).toBeVisible();

  const enregistrer = page.getByRole('button', { name: 'Enregistrer' });
  await expect(enregistrer).toBeDisabled();
  await page.getByPlaceholder(/décision du comité/).fill('Décision du comité du 11 décembre.');
  await page.screenshot({ path: `test-results/parametrages-${info.project.name}.png`, fullPage: false });
  await enregistrer.click();

  expect(envois).toHaveLength(1);
  expect(envois[0].contenu.traitement.etats.map((e) => e.code)).toContain('transmise_au_parquet');
  await page.getByRole('tab', { name: /^Historique/ }).click();
  await expect(page.getByRole('cell', { name: 'Décision du comité du 11 décembre.' })).toBeVisible();
});
