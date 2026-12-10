import { useEffect, useState } from 'react';

import HubTabs from '../components/HubTabs';
import { IconGlobe, IconSettings, IconUsers } from '../components/Icons';
import ParametragesPage from './ParametragesPage';
import PerimetrePage from './PerimetrePage';
import UsersPage from './UsersPage';

type Onglet = 'equipe' | 'perimetre' | 'parametrages';

type Props = {
  token: string;
  role: string | null;
  currentUserId: string | null;
  /** Onglet ouvert à l'arrivée (lien direct vers le périmètre, par exemple). */
  initial?: Onglet;
  onError: (msg: string | null) => void;
};

const ONGLETS = [
  { id: 'equipe' as const, label: 'Équipe', icon: IconUsers, hint: 'Comptes et rôles' },
  { id: 'perimetre' as const, label: 'Périmètre', icon: IconGlobe, hint: 'Pays et zones suivis' },
  { id: 'parametrages' as const, label: 'Paramétrages', icon: IconSettings, hint: 'Seuils, options et états des alertes' },
];

/** Administration en onglets : équipe, périmètre de suivi, paramétrages métier. */
export default function AdministrationHub({ token, role, currentUserId, initial = 'equipe', onError }: Props) {
  const [onglet, setOnglet] = useState<Onglet>(initial);
  useEffect(() => setOnglet(initial), [initial]);
  return (
    <>
      <div className="admin-hub-tabs">
        <HubTabs tabs={ONGLETS} active={onglet} onChange={(id) => { onError(null); setOnglet(id); }} />
      </div>
      {onglet === 'equipe' ? <UsersPage token={token} currentUserId={currentUserId} onError={onError} /> : null}
      {onglet === 'perimetre' ? <PerimetrePage token={token} role={role} onError={onError} /> : null}
      {onglet === 'parametrages' ? <ParametragesPage token={token} role={role} onError={onError} /> : null}
    </>
  );
}
