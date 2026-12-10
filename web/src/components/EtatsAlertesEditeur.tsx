import { useState } from 'react';

import { codeDepuisLibelle, type Contenu } from '../lib/parametrages';
import HelpTip from './HelpTip';
import { IconPlus, IconTrash } from './Icons';

/**
 * Éditeur des états de traitement des alertes (lot 9, ADR-017) : libellé, alerte
 * ouverte ou close, correspondance pour les compteurs, passages permis.
 * Les contrôles de cohérence sont refaits par le serveur avant enregistrement.
 */

type Etat = { code: string; libelle: string; ouvert: boolean; statut_historique: string };
type Traitement = { etat_initial: string; etats: Etat[]; transitions: Record<string, string[]> };

const COMPTEURS: { valeur: string; libelle: string }[] = [
  { valeur: 'nouvelle', libelle: 'À traiter' },
  { valeur: 'traitee', libelle: 'Traitée' },
  { valeur: 'ignoree', libelle: 'Sans suite' },
];

type Props = {
  contenu: Contenu;
  lectureSeule: boolean;
  onChange: (contenu: Contenu) => void;
};

export default function EtatsAlertesEditeur({ contenu, lectureSeule, onChange }: Props) {
  const traitement = contenu.traitement as unknown as Traitement;
  const [nouveau, setNouveau] = useState('');

  function maj(t: Traitement) {
    onChange({ ...contenu, traitement: { ...(contenu.traitement as object), ...t } as never });
  }

  function majEtat(code: string, champ: Partial<Etat>) {
    maj({ ...traitement, etats: traitement.etats.map((e) => (e.code === code ? { ...e, ...champ } : e)) });
  }

  function basculerPassage(depart: string, arrivee: string) {
    const actuels = traitement.transitions[depart] ?? [];
    const suivants = actuels.includes(arrivee) ? actuels.filter((c) => c !== arrivee) : [...actuels, arrivee];
    maj({ ...traitement, transitions: { ...traitement.transitions, [depart]: suivants } });
  }

  function retirer(code: string) {
    const transitions: Record<string, string[]> = {};
    for (const [depart, arrivees] of Object.entries(traitement.transitions)) {
      if (depart !== code) transitions[depart] = arrivees.filter((c) => c !== code);
    }
    maj({ ...traitement, etats: traitement.etats.filter((e) => e.code !== code), transitions });
  }

  const codeNouveau = codeDepuisLibelle(nouveau);
  const nouveauValide =
    nouveau.trim().length > 1 && codeNouveau.length > 0 && !traitement.etats.some((e) => e.code === codeNouveau);

  function ajouter() {
    if (!nouveauValide) return;
    maj({
      ...traitement,
      etats: [...traitement.etats, { code: codeNouveau, libelle: nouveau.trim(), ouvert: true, statut_historique: 'nouvelle' }],
      transitions: { ...traitement.transitions, [codeNouveau]: [traitement.etat_initial] },
    });
    setNouveau('');
  }

  return (
    <div className="param-etats">
      <label className="field param-etat-initial">
        <span>
          État d’une nouvelle alerte{' '}
          <HelpTip title="État initial">Toute alerte créée commence dans cet état. Il doit laisser l’alerte ouverte.</HelpTip>
        </span>
        <select
          value={traitement.etat_initial}
          disabled={lectureSeule}
          onChange={(e) => maj({ ...traitement, etat_initial: e.target.value })}
        >
          {traitement.etats.map((e) => (
            <option key={e.code} value={e.code}>
              {e.libelle}
            </option>
          ))}
        </select>
      </label>

      <ul className="param-etats-liste">
        {traitement.etats.map((etat) => (
          <li key={etat.code} className="param-etat">
            <div className="param-etat-ligne">
              <label className="field param-etat-libelle">
                <span>Libellé</span>
                <input
                  className="param-input"
                  value={etat.libelle}
                  disabled={lectureSeule}
                  aria-label={`Libellé de l’état ${etat.libelle}`}
                  onChange={(e) => majEtat(etat.code, { libelle: e.target.value })}
                />
              </label>
              <label className="field">
                <span>
                  Compté comme{' '}
                  <HelpTip title="Compteurs">Rubrique du tableau de bord et des anciens écrans dans laquelle l’alerte est comptée.</HelpTip>
                </span>
                <select
                  value={etat.statut_historique}
                  disabled={lectureSeule}
                  aria-label={`Rubrique de comptage de ${etat.libelle}`}
                  onChange={(e) => majEtat(etat.code, { statut_historique: e.target.value })}
                >
                  {COMPTEURS.map((c) => (
                    <option key={c.valeur} value={c.valeur}>
                      {c.libelle}
                    </option>
                  ))}
                </select>
              </label>
              <label className="param-case param-etat-ouvert">
                <input
                  type="checkbox"
                  checked={etat.ouvert}
                  disabled={lectureSeule}
                  onChange={(e) => majEtat(etat.code, { ouvert: e.target.checked })}
                />
                <span>
                  Alerte ouverte{' '}
                  <HelpTip title="Alerte ouverte">Décoché : l’alerte est close dans cet état et sort de la liste à traiter.</HelpTip>
                </span>
              </label>
              {lectureSeule ? null : (
                <button
                  type="button"
                  className="btn ghost compact param-etat-retirer"
                  disabled={etat.code === traitement.etat_initial}
                  title={
                    etat.code === traitement.etat_initial
                      ? 'L’état initial ne peut pas être retiré'
                      : 'Retirer cet état ; les alertes qui y sont restent lisibles et peuvent revenir à l’état initial'
                  }
                  onClick={() => retirer(etat.code)}
                >
                  <IconTrash size={14} /> Retirer
                </button>
              )}
            </div>
            <div className="param-etat-passages">
              <span className="param-etiquette">
                Peut passer à
                <HelpTip title="Passages permis">États que l’agent peut choisir ensuite. Tout autre passage est refusé.</HelpTip>
              </span>
              <div className="param-passages">
                {traitement.etats
                  .filter((autre) => autre.code !== etat.code)
                  .map((autre) => {
                    const permis = (traitement.transitions[etat.code] ?? []).includes(autre.code);
                    return (
                      <button
                        key={autre.code}
                        type="button"
                        className={`param-chip${permis ? ' param-chip-on' : ''}`}
                        aria-pressed={permis}
                        disabled={lectureSeule}
                        onClick={() => basculerPassage(etat.code, autre.code)}
                      >
                        {autre.libelle}
                      </button>
                    );
                  })}
              </div>
            </div>
          </li>
        ))}
      </ul>

      {lectureSeule ? null : (
        <div className="ds-toolbar param-ajout">
          <label className="field">
            <span>Nouvel état</span>
            <input
              value={nouveau}
              placeholder="Par exemple : Transmise au parquet"
              onChange={(e) => setNouveau(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  ajouter();
                }
              }}
            />
          </label>
          <button type="button" className="btn" disabled={!nouveauValide} onClick={ajouter}>
            <IconPlus size={16} /> Ajouter l’état
          </button>
        </div>
      )}
    </div>
  );
}
