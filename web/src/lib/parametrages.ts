/**
 * Paramétrages métier modifiables depuis le portail (ADR-017).
 * Lecture : administrateurs et autorités ; modification : administrateurs.
 */

const API = import.meta.env.VITE_API_URL ?? '';

export type Valeur = string | number | boolean | null | Valeur[] | { [cle: string]: Valeur };
export type Contenu = { [cle: string]: Valeur };

export type ParametrageResume = {
  nom: string;
  titre: string;
  note: string;
  statut: string;
  version: string;
  valideurs: string[];
  origine: 'fichier' | 'portail';
  numero: number;
  modifie_le: string | null;
  modifie_par: string | null;
};

export type VersionHistorique = {
  numero: number;
  date: string;
  auteur: string | null;
  motif: string;
  retablit_numero: number | null;
  origine_fichier: boolean;
};

export type ParametrageDetail = ParametrageResume & {
  contenu: Contenu;
  contenu_origine: Contenu;
  historique: VersionHistorique[];
};

async function appel<T>(chemin: string, token: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}/api/v1/parametrages${chemin}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...(init?.headers ?? {}),
    },
  });
  const texte = await res.text();
  if (!res.ok) {
    let message = 'L’opération n’a pas abouti.';
    try {
      const corps = JSON.parse(texte) as { detail?: unknown };
      if (typeof corps.detail === 'string') message = corps.detail;
    } catch {
      /* réponse non lisible : message générique */
    }
    throw new Error(message);
  }
  return JSON.parse(texte) as T;
}

export function listerParametrages(token: string) {
  return appel<ParametrageResume[]>('', token);
}

export function lireParametrage(token: string, nom: string) {
  return appel<ParametrageDetail>(`/${encodeURIComponent(nom)}`, token);
}

export function modifierParametrage(token: string, nom: string, contenu: Contenu, motif: string) {
  return appel<ParametrageDetail>(`/${encodeURIComponent(nom)}`, token, {
    method: 'PUT',
    body: JSON.stringify({ contenu, motif }),
  });
}

/** `numero` 0 : retour à la valeur d'origine. */
export function retablirParametrage(token: string, nom: string, numero: number, motif: string) {
  return appel<ParametrageDetail>(`/${encodeURIComponent(nom)}/retablissement`, token, {
    method: 'POST',
    body: JSON.stringify({ numero, motif }),
  });
}

/** Code d'état lisible par le serveur, tiré d'un libellé (« Transmise au parquet » → transmise_au_parquet). */
export function codeDepuisLibelle(libelle: string): string {
  return libelle
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 32);
}
