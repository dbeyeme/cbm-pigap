import { useCallback, useEffect, useMemo, useState } from 'react';

import EtatsAlertesEditeur from '../components/EtatsAlertesEditeur';
import HelpTip from '../components/HelpTip';
import HubTabs from '../components/HubTabs';
import { IconAlert, IconClipboard, IconEdit, IconRefresh, IconSave, IconSettings } from '../components/Icons';
import Modal from '../components/Modal';
import PageBanner from '../components/PageBanner';
import StatusPill from '../components/StatusPill';
import {
  type Contenu,
  type ParametrageDetail,
  type ParametrageResume,
  type Valeur,
  lireParametrage,
  listerParametrages,
  modifierParametrage,
  retablirParametrage,
} from '../lib/parametrages';

/**
 * Paramétrages métier (ADR-017) : chaque règle validée reste modifiable par un
 * administrateur, avec motif obligatoire et historique ; toute version peut être
 * rétablie, y compris la valeur d'origine.
 */

type Props = {
  token: string;
  role: string | null;
  onError: (msg: string | null) => void;
};

// Métadonnées tenues à part : jamais présentées comme valeurs à saisir
const CLES_META = new Set(['version', 'valideurs', 'note', 'explications', 'statut']);
// Champs des états de traitement, édités dans l'onglet dédié
const CLES_ETATS = new Set(['etats', 'transitions', 'etat_initial']);

const UNITES: [string, string][] = [
  ['_minutes', 'minutes'],
  ['_heures', 'heures'],
  ['_jours', 'jours'],
  ['_secondes', 'secondes'],
  ['_s', 'secondes'],
  ['_km', 'km'],
  ['_kg', 'kg'],
  ['_noeuds', 'nœuds'],
  ['_deg', 'degrés'],
  ['_mg_m3', 'mg/m³'],
  ['_fcfa_kg', 'FCFA/kg'],
  ['_fcfa', 'FCFA'],
  ['_c', '°C'],
  ['_cv', 'ch'],
];

// Mots des noms internes, rendus avec leurs accents dans les libellés
const ACCENTS: Record<string, string> = {
  acces: 'accès',
  ais: 'AIS',
  alertes: 'alertes',
  annee: 'année',
  anonymat: 'anonymat',
  caracteres: 'caractères',
  categorie: 'catégorie',
  controle: 'contrôle',
  coordonnees: 'coordonnées',
  declaration: 'déclaration',
  declarations: 'déclarations',
  defaut: 'par défaut',
  delai: 'délai',
  depart: 'départ',
  derniere: 'dernière',
  donnees: 'données',
  duree: 'durée',
  ecran: 'écran',
  enregistre: 'enregistré',
  entete: 'en-tête',
  especes: 'espèces',
  etat: 'état',
  etats: 'états',
  exclusivite: 'exclusivité',
  exemptes: 'exemptés',
  fenetre: 'fenêtre',
  fraiche: 'fraîche',
  frequence: 'fréquence',
  gravite: 'gravité',
  interdite: 'interdite',
  libelles: 'libellés',
  masquees: 'masquées',
  max: 'maximum',
  min: 'minimum',
  modele: 'modèle',
  numero: 'numéro',
  peche: 'pêche',
  perimee: 'périmée',
  periode: 'période',
  periodes: 'périodes',
  precision: 'précision',
  premiere: 'première',
  presence: 'présence',
  presentation: 'présentation',
  procedure: 'procédure',
  proprietaire: 'propriétaire',
  protegees: 'protégées',
  publique: 'publique',
  reference: 'référence',
  regle: 'règle',
  regles: 'règles',
  regularite: 'régularité',
  releve: 'relevé',
  releves: 'relevés',
  reponse: 'réponse',
  requetes: 'requêtes',
  roles: 'rôles',
  securite: 'sécurité',
  temperature: 'température',
  tolerance: 'tolérance',
  unites: 'unités',
  verification: 'vérification',
  visibilite: 'visibilité',
  vitrine: 'vitrine',
  zee: 'ZEE',
};

function libelleCle(cle: string): string {
  let base = cle;
  let unite = '';
  for (const [suffixe, u] of UNITES) {
    if (cle.endsWith(suffixe) && cle.length > suffixe.length) {
      base = cle.slice(0, -suffixe.length);
      unite = u;
      break;
    }
  }
  const texte = base
    .split('_')
    .filter(Boolean)
    .map((mot) => ACCENTS[mot] ?? mot)
    .join(' ');
  const phrase = texte.charAt(0).toUpperCase() + texte.slice(1);
  return unite ? `${phrase} (${unite})` : phrase;
}

/** Note sans références internes de projet (« lot 9 », « ADR-016 »). */
function noteLisible(note: string): string {
  return note.replace(/\s*\((?:lot|ADR)[^)]*\)/gi, '').replace(/\s+([.,:;])/g, '$1');
}

function dateCourte(iso: string | null): string {
  if (!iso) return '';
  return new Date(iso).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' });
}

function estObjet(v: Valeur | undefined): v is { [cle: string]: Valeur } {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function lireChemin(obj: Valeur | undefined, chemin: string[]): Valeur | undefined {
  let courant: Valeur | undefined = obj;
  for (const cle of chemin) {
    if (!estObjet(courant)) return undefined;
    courant = courant[cle];
  }
  return courant;
}

function ecrireChemin(obj: Contenu, chemin: string[], valeur: Valeur): Contenu {
  const [tete, ...reste] = chemin;
  if (reste.length === 0) return { ...obj, [tete]: valeur };
  const enfant = estObjet(obj[tete]) ? (obj[tete] as Contenu) : {};
  return { ...obj, [tete]: ecrireChemin(enfant, reste, valeur) };
}

function tonStatut(statut: string): 'ok' | 'warn' | 'info' {
  if (/^valid|^décid/i.test(statut)) return 'ok';
  if (/^propos/i.test(statut)) return 'warn';
  return 'info';
}

type ChampProps = {
  chemin: string[];
  valeur: Valeur;
  origine: Valeur | undefined;
  explications: Record<string, string>;
  lectureSeule: boolean;
  onChange: (chemin: string[], valeur: Valeur) => void;
};

/** Champ d'une valeur simple, ou groupe repliable d'un objet (récursif). */
function Champ({ chemin, valeur, origine, explications, lectureSeule, onChange }: ChampProps) {
  const cle = chemin[chemin.length - 1];
  const aide = explications[cle];
  const modifie = JSON.stringify(valeur) !== JSON.stringify(origine);

  if (estObjet(valeur)) {
    const cles = Object.keys(valeur).filter((k) => !(chemin.length === 1 && chemin[0] === 'traitement' && CLES_ETATS.has(k)));
    if (cles.length === 0) return null;
    return (
      <details className="param-groupe" open={chemin.length === 1}>
        <summary>
          {libelleCle(cle)}
          {aide ? <HelpTip title={libelleCle(cle)}>{aide}</HelpTip> : null}
        </summary>
        <div className="param-champs">
          {cles.map((k) => (
            <Champ
              key={k}
              chemin={[...chemin, k]}
              valeur={valeur[k]}
              origine={lireChemin(origine, [k])}
              explications={explications}
              lectureSeule={lectureSeule}
              onChange={onChange}
            />
          ))}
        </div>
      </details>
    );
  }

  const etiquette = (
    <span className="param-etiquette">
      {libelleCle(cle)}
      {aide ? <HelpTip title={libelleCle(cle)}>{aide}</HelpTip> : null}
      {modifie ? <StatusPill label="Modifié" tone="info" /> : null}
    </span>
  );

  if (Array.isArray(valeur)) {
    const simples = valeur.every((v) => typeof v !== 'object' || v === null);
    if (!simples) {
      return (
        <div className="field">
          {etiquette}
          <span className="muted">Liste détaillée : modification par l’équipe technique.</span>
        </div>
      );
    }
    const nombres = valeur.length > 0 && valeur.every((v) => typeof v === 'number');
    return (
      <label className="field">
        {etiquette}
        <input
          className="param-input"
          value={valeur.join(', ')}
          disabled={lectureSeule}
          onChange={(e) => {
            const morceaux = e.target.value.split(',').map((m) => m.trim()).filter(Boolean);
            onChange(chemin, nombres ? morceaux.map((m) => Number(m.replace(',', '.'))) : morceaux);
          }}
        />
        <small className="muted">Valeurs séparées par des virgules.</small>
      </label>
    );
  }

  if (typeof valeur === 'boolean') {
    return (
      <label className="field param-case">
        <input type="checkbox" checked={valeur} disabled={lectureSeule} onChange={(e) => onChange(chemin, e.target.checked)} />
        {etiquette}
      </label>
    );
  }

  const numerique = typeof valeur === 'number' || (valeur === null && (origine === null || typeof origine === 'number'));
  if (numerique) {
    return (
      <label className="field">
        {etiquette}
        <input
          className="param-input param-nombre"
          type="number"
          step="any"
          value={valeur === null ? '' : String(valeur)}
          placeholder="Vide : sans limite"
          disabled={lectureSeule}
          onChange={(e) => onChange(chemin, e.target.value === '' ? null : Number(e.target.value))}
        />
      </label>
    );
  }

  const texte = String(valeur ?? '');
  return (
    <label className="field">
      {etiquette}
      {texte.length > 80 ? (
        <textarea className="param-input" rows={3} value={texte} disabled={lectureSeule} onChange={(e) => onChange(chemin, e.target.value)} />
      ) : (
        <input className="param-input" value={texte} disabled={lectureSeule} onChange={(e) => onChange(chemin, e.target.value)} />
      )}
    </label>
  );
}

type Onglet = 'etats' | 'valeurs' | 'historique';

export default function ParametragesPage({ token, role, onError }: Props) {
  const [liste, setListe] = useState<ParametrageResume[]>([]);
  const [chargement, setChargement] = useState(false);
  const [detail, setDetail] = useState<ParametrageDetail | null>(null);
  const [brouillon, setBrouillon] = useState<Contenu | null>(null);
  const [onglet, setOnglet] = useState<Onglet>('valeurs');
  const [motif, setMotif] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [refus, setRefus] = useState<string | null>(null);
  const [aRetablir, setARetablir] = useState<number | null>(null);
  const lectureSeule = role !== 'admin';

  const actualiser = useCallback(async () => {
    setChargement(true);
    onError(null);
    try {
      setListe(await listerParametrages(token));
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Chargement des paramétrages impossible');
    } finally {
      setChargement(false);
    }
  }, [token, onError]);

  useEffect(() => {
    void actualiser();
  }, [actualiser]);

  function ouvrirDetail(d: ParametrageDetail, garderOnglet = false) {
    setDetail(d);
    setBrouillon(d.contenu);
    setMotif('');
    setRefus(null);
    if (!garderOnglet) setOnglet(d.nom === 'alertes_traitement' ? 'etats' : 'valeurs');
  }

  async function ouvrir(nom: string) {
    onError(null);
    try {
      ouvrirDetail(await lireParametrage(token, nom));
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Paramétrage introuvable');
    }
  }

  function fermer() {
    setDetail(null);
    setBrouillon(null);
    setARetablir(null);
  }

  const modifie = useMemo(
    () => detail !== null && brouillon !== null && JSON.stringify(brouillon) !== JSON.stringify(detail.contenu),
    [detail, brouillon],
  );

  async function enregistrer() {
    if (!detail || !brouillon) return;
    setEnvoi(true);
    setRefus(null);
    try {
      ouvrirDetail(await modifierParametrage(token, detail.nom, brouillon, motif.trim()), true);
      await actualiser();
    } catch (err) {
      setRefus(err instanceof Error ? err.message : 'Enregistrement impossible');
    } finally {
      setEnvoi(false);
    }
  }

  async function retablir() {
    if (!detail || aRetablir === null) return;
    setEnvoi(true);
    setRefus(null);
    try {
      ouvrirDetail(await retablirParametrage(token, detail.nom, aRetablir, motif.trim()), true);
      setARetablir(null);
      await actualiser();
    } catch (err) {
      setRefus(err instanceof Error ? err.message : 'Rétablissement impossible');
    } finally {
      setEnvoi(false);
    }
  }

  const explications = (detail?.contenu.explications ?? {}) as Record<string, string>;
  const motifValide = motif.trim().length >= 5;

  const onglets = [
    ...(detail?.nom === 'alertes_traitement'
      ? [{ id: 'etats' as const, label: 'États de traitement', icon: IconAlert, hint: 'États, passages permis et compteurs' }]
      : []),
    { id: 'valeurs' as const, label: 'Valeurs', icon: IconSettings, hint: 'Seuils et options appliqués' },
    {
      id: 'historique' as const,
      label: 'Historique',
      icon: IconClipboard,
      badge: detail?.historique.length,
      hint: 'Modifications, auteurs, motifs',
    },
  ];

  return (
    <section className="stage stage-wide">
      <PageBanner
        photo="peche"
        eyebrow="Administration"
        title="Paramétrages"
        aide={{
          titre: 'Règles modifiables',
          texte:
            'Chaque règle s’applique dès son enregistrement, à tout le service. Un motif est exigé, l’historique garde l’auteur et la date, et toute version antérieure peut être rétablie.',
        }}
      >
        <p>Seuils, options et états appliqués par la plateforme.</p>
      </PageBanner>

      <div className="ds-toolbar">
        <button type="button" className="btn ghost" onClick={() => void actualiser()} disabled={chargement}>
          <IconRefresh size={16} /> Actualiser
        </button>
      </div>

      <div className="table-defile">
        <table className="ds-table">
          <thead>
            <tr>
              <th>Paramétrage</th>
              <th>Statut</th>
              <th>Dernière modification</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {liste.map((p) => (
              <tr key={p.nom}>
                <td>
                  <strong>{p.titre}</strong>
                  <div className="muted param-version">{p.origine === 'portail' ? `Modifié en ligne, version ${p.numero}` : 'Valeur d’origine'}</div>
                </td>
                <td>
                  <StatusPill label={p.statut} tone={tonStatut(p.statut)} />
                </td>
                <td>{p.modifie_le ? `${dateCourte(p.modifie_le)}${p.modifie_par ? `, ${p.modifie_par}` : ''}` : <span className="muted">Aucune</span>}</td>
                <td>
                  <button type="button" className="btn compact" onClick={() => void ouvrir(p.nom)}>
                    <IconEdit size={14} /> {lectureSeule ? 'Consulter' : 'Ouvrir'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal
        open={detail !== null}
        wide
        title={detail?.titre ?? ''}
        onClose={fermer}
        footer={
          detail && !lectureSeule && (onglet !== 'historique' || aRetablir !== null) ? (
            <div className="param-pied">
              <label className="field param-motif">
                <span>Motif (obligatoire)</span>
                <input
                  value={motif}
                  placeholder="Par exemple : décision du comité du 11 décembre"
                  onChange={(e) => setMotif(e.target.value)}
                />
              </label>
              {aRetablir !== null ? (
                <>
                  <button type="button" className="btn ghost" onClick={() => setARetablir(null)} disabled={envoi}>
                    Annuler
                  </button>
                  <button type="button" className="btn" onClick={() => void retablir()} disabled={!motifValide || envoi}>
                    <IconRefresh size={16} /> {aRetablir === 0 ? 'Revenir à l’origine' : `Rétablir la version ${aRetablir}`}
                  </button>
                </>
              ) : (
                <>
                  <button type="button" className="btn ghost" onClick={() => setBrouillon(detail.contenu)} disabled={!modifie || envoi}>
                    Annuler les changements
                  </button>
                  <button type="button" className="btn" onClick={() => void enregistrer()} disabled={!modifie || !motifValide || envoi}>
                    <IconSave size={16} /> Enregistrer
                  </button>
                </>
              )}
            </div>
          ) : null
        }
      >
        {detail && brouillon ? (
          <div className="param-detail">
            {detail.note ? <p className="muted param-note">{noteLisible(detail.note)}</p> : null}
            {refus ? (
              <p className="error" role="alert">
                {refus}
              </p>
            ) : null}
            <HubTabs compact tabs={onglets} active={onglet} onChange={(id) => setOnglet(id)} />

            {onglet === 'etats' ? (
              <EtatsAlertesEditeur contenu={brouillon} lectureSeule={lectureSeule} onChange={setBrouillon} />
            ) : null}

            {onglet === 'valeurs' ? (
              <div className="param-champs">
                <label className="field">
                  <span className="param-etiquette">
                    Statut
                    <HelpTip title="Statut">Par exemple « Validé le 11/12/2026 » ou « Proposé ». Le statut est affiché avec la règle.</HelpTip>
                  </span>
                  <input
                    className="param-input"
                    value={String(brouillon.statut ?? '')}
                    disabled={lectureSeule}
                    onChange={(e) => setBrouillon({ ...brouillon, statut: e.target.value })}
                  />
                </label>
                {Object.keys(brouillon)
                  .filter((k) => !CLES_META.has(k))
                  .map((k) => (
                    <Champ
                      key={k}
                      chemin={[k]}
                      valeur={brouillon[k]}
                      origine={detail.contenu_origine[k]}
                      explications={explications}
                      lectureSeule={lectureSeule}
                      onChange={(chemin, valeur) => setBrouillon((b) => (b ? ecrireChemin(b, chemin, valeur) : b))}
                    />
                  ))}
              </div>
            ) : null}

            {onglet === 'historique' ? (
              <div className="table-defile">
                {detail.historique.length === 0 ? (
                  <p className="muted">Aucune modification : la valeur d’origine s’applique.</p>
                ) : (
                  <table className="ds-table">
                    <thead>
                      <tr>
                        <th>Version</th>
                        <th>Date</th>
                        <th>Auteur</th>
                        <th>Motif</th>
                        {lectureSeule ? null : <th>Action</th>}
                      </tr>
                    </thead>
                    <tbody>
                      {detail.historique.map((v, i) => (
                        <tr key={v.numero}>
                          <td>
                            {v.numero}
                            <div className="muted">
                              {v.origine_fichier
                                ? 'Retour à l’origine'
                                : v.retablit_numero
                                  ? `Reprise de la version ${v.retablit_numero}`
                                  : 'Modification'}
                            </div>
                          </td>
                          <td>{dateCourte(v.date)}</td>
                          <td>{v.auteur ?? 'Compte supprimé'}</td>
                          <td>{v.motif}</td>
                          {lectureSeule ? null : (
                            <td>
                              {i > 0 && !v.origine_fichier ? (
                                <button type="button" className="btn ghost compact" onClick={() => setARetablir(v.numero)}>
                                  <IconRefresh size={14} /> Rétablir
                                </button>
                              ) : null}
                            </td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {!lectureSeule && detail.origine === 'portail' ? (
                  <button type="button" className="btn ghost param-origine" onClick={() => setARetablir(0)}>
                    <IconRefresh size={16} /> Revenir à la valeur d’origine
                  </button>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : null}
      </Modal>
    </section>
  );
}
