import React, { useEffect } from 'react';
import { useMachine } from '@xstate/react';
import { authMachine } from './core/authMachine';
import Header from './components/Header';
import Dashboard from './components/Dashboard';
import './index.css';

export default function App() {
  const [state, send] = useMachine(authMachine);

  useEffect(() => {
    if (state.matches('UNAUTHENTICATED')) {
      if (window.location.pathname.startsWith('/.auth')) {
        return;
      }
      const currentPath = encodeURIComponent(window.location.pathname);
      window.location.assign(`/.auth/login/aad?post_login_redirect_uri=${currentPath}`);
    }
  }, [state]);

  if (state.matches('CHECKING_SESSION') || state.matches('CHECKING_TECH')) {
    return (
      <div className="al ai" style={{ margin: '16px' }}>
        Vérification de la session en cours...
      </div>
    );
  }

  if (state.matches('FATAL_ERROR')) {
    return (
      <div className="al aw" style={{ margin: '16px' }}>
        <strong>Erreur Système :</strong> Impossible de joindre le service d&apos;authentification.
        <br />
        <button
          type="button"
          onClick={() => send({ type: 'RETRY' })}
          className="btn bts sm"
          style={{ marginTop: '12px' }}
        >
          Réessayer
        </button>
      </div>
    );
  }

  // SÉCURITÉ : Message opaque conforme aux exigences de durcissement (Hardening)
  if (state.matches('UNAUTHORIZED')) {
    return (
      <div className="al aw" style={{ margin: '16px' }}>
        <strong>Accès refusé.</strong> Vous ne disposez pas des autorisations nécessaires.
      </div>
    );
  }

  if (state.matches('AUTHORIZED')) {
    return (
      <>
        <Header />
        <Dashboard viewMode="hr" userEmail={state.context.session?.userDetails ?? ''} />
      </>
    );
  }

  if (state.matches('AUTHORIZED_TECH')) {
    return (
      <>
        <Header />
        <Dashboard viewMode="tech" userEmail={state.context.session?.userDetails ?? ''} />
      </>
    );
  }

  return null;
}
