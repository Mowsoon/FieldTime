import React, { ChangeEvent } from 'react';
import { Technician } from '../types';
import useManagement from '../hooks/useManagement';
import useTimesheetExport from '../hooks/useTimesheetExport';

interface ManagementViewProps {
  technicians: Technician[];
  isActive: boolean;
  onAdd: (data: Omit<Technician, 'id'>) => Promise<void>;
  onUpdate: (id: string, data: Omit<Technician, 'id'>) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export default function ManagementView({
  technicians,
  isActive,
  onAdd,
  onUpdate,
  onDelete,
}: ManagementViewProps) {
  const { state, actions, handlers } = useManagement({ onAdd, onUpdate, onDelete });
  const { state: exportState, handlers: exportHandlers } = useTimesheetExport({ technicians });

  return (
    <div className={`view ${isActive ? 'on' : ''}`}>
      <div className="card" style={{ marginBottom: '20px' }}>
        <div className="lbl">
          {state.editingTechId ? 'Modifier le Technicien' : 'Nouveau Technicien'}
        </div>
        <form onSubmit={handlers.handleFormSubmit} style={{ marginTop: '10px' }}>
          <div className="fg" style={{ marginBottom: '10px' }}>
            <input
              type="text"
              placeholder="Nom complet"
              value={state.name}
              onChange={(e: ChangeEvent<HTMLInputElement>) => actions.setName(e.target.value)}
              required
            />
          </div>
          <div className="fg" style={{ marginBottom: '10px' }}>
            <input
              type="email"
              placeholder="Email corporatif (@example.com)"
              value={state.email}
              onChange={(e: ChangeEvent<HTMLInputElement>) => actions.setEmail(e.target.value)}
              required
              style={{
                width: '100%',
                background: 'var(--surface2)',
                border: '1px solid var(--border)',
                color: 'var(--text)',
                padding: '12px 14px',
                borderRadius: '8px',
                fontFamily: 'var(--fb)',
                fontSize: '15px',
                outline: 'none',
              }}
            />
          </div>
          <div className="er" style={{ marginBottom: '10px' }}>
            <div>
              <input
                type="text"
                placeholder="Latitude (-90.0 à 90.0)"
                value={state.baseLat}
                onChange={(e: ChangeEvent<HTMLInputElement>) => actions.setBaseLat(e.target.value)}
                required
              />
            </div>
            <div>
              <input
                type="text"
                placeholder="Longitude (-180.0 à 180.0)"
                value={state.baseLong}
                onChange={(e: ChangeEvent<HTMLInputElement>) => actions.setBaseLong(e.target.value)}
                required
              />
            </div>
          </div>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button type="submit" className="btn btp sm" style={{ flex: 1 }}>
              {state.editingTechId ? 'METTRE À JOUR' : 'ENREGISTRER'}
            </button>
            {state.editingTechId && (
              <button
                type="button"
                className="btn bts sm"
                onClick={handlers.resetForm}
                style={{ flex: 1 }}
              >
                ANNULER
              </button>
            )}
          </div>
        </form>

        {state.statusMessage && (
          <div
            className={`al ${state.statusMessage.type === 'success' ? 'as' : 'aw'}`}
            style={{ marginTop: '10px', fontSize: '13px' }}
          >
            {state.statusMessage.text}
          </div>
        )}
      </div>

      <div className="card" style={{ marginBottom: '20px' }}>
        <div className="lbl" style={{ marginBottom: '12px' }}>
          Liste des Techniciens
        </div>
        {technicians.length === 0 ? (
          <div
            style={{
              fontSize: '14px',
              color: 'var(--muted)',
              textAlign: 'center',
              padding: '10px',
            }}
          >
            Aucun technicien enregistré.
          </div>
        ) : (
          <table className="rt">
            <thead>
              <tr>
                <th>Nom</th>
                <th>Email</th>
                <th>Base Lat / Long</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {technicians.map((tech) => (
                <tr key={tech.id}>
                  <td>{tech.name}</td>
                  <td>{tech.email}</td>
                  <td style={{ fontFamily: 'var(--fd)' }}>
                    {tech.base_latitude.toFixed(4)} / {tech.base_longitude.toFixed(4)}
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '6px', justifyContent: 'flex-end' }}>
                      <button
                        type="button"
                        className="btn sm btg"
                        onClick={() => handlers.handleEditClick(tech)}
                      >
                        Modifier
                      </button>
                      <button
                        type="button"
                        className="btn sm btr"
                        onClick={() => handlers.handleDelete(tech.id)}
                      >
                        Supprimer
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card" style={{ marginBottom: '20px' }}>
        <div className="lbl" style={{ marginBottom: '12px' }}>
          Export Feuille de Temps
        </div>
        <div className="fg" style={{ marginBottom: '10px' }}>
          <select
            value={exportState.selectedEmail}
            onChange={exportHandlers.handleEmailChange}
            style={{
              width: '100%',
              background: 'var(--surface2)',
              border: '1px solid var(--border)',
              color: exportState.selectedEmail ? 'var(--text)' : 'var(--muted)',
              padding: '12px 14px',
              borderRadius: '8px',
              fontFamily: 'var(--fb)',
              fontSize: '15px',
              outline: 'none',
            }}
          >
            <option value="" disabled>
              Sélectionner un technicien
            </option>
            {technicians.map((tech) => (
              <option key={tech.id} value={tech.email}>
                {tech.name} — {tech.email}
              </option>
            ))}
          </select>
        </div>
        <div className="er" style={{ marginBottom: '10px' }}>
          <div>
            <input
              type="date"
              value={exportState.startDate}
              onChange={exportHandlers.handleStartDateChange}
            />
          </div>
          <div>
            <input
              type="date"
              value={exportState.endDate}
              onChange={exportHandlers.handleEndDateChange}
            />
          </div>
        </div>
        {exportState.error && (
          <div className="al aw" style={{ marginBottom: '10px', fontSize: '13px' }}>
            {exportState.error}
          </div>
        )}
        <button
          type="button"
          className="btn btp sm"
          disabled={exportState.isLoading}
          onClick={exportHandlers.handleExport}
          style={{ width: '100%' }}
        >
          {exportState.isLoading ? 'TÉLÉCHARGEMENT...' : 'EXPORTER EN EXCEL'}
        </button>
      </div>

      <div style={{ marginTop: '40px', paddingTop: '20px', borderTop: '1px dashed var(--border)' }}>
        <div className="lbl" style={{ color: 'var(--red)', marginBottom: '12px' }}>
          Purge des Timesheets
        </div>
        <div className="fg" style={{ marginBottom: '10px' }}>
          <label
            htmlFor="purge-all-techs"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              fontSize: '14px',
              color: 'var(--text)',
              cursor: 'pointer',
            }}
          >
            <input
              id="purge-all-techs"
              type="checkbox"
              checked={state.purgeAllTechs}
              onChange={handlers.togglePurgeAllTechs}
            />
            Tous les techniciens
          </label>
        </div>
        {!state.purgeAllTechs && (
          <div
            style={{
              maxHeight: '160px',
              overflowY: 'auto',
              border: '1px solid var(--border)',
              borderRadius: '8px',
              padding: '10px',
              marginBottom: '10px',
              background: 'var(--surface2)',
            }}
          >
            {technicians.length === 0 ? (
              <div style={{ fontSize: '13px', color: 'var(--muted)' }}>
                Aucun technicien enregistré.
              </div>
            ) : (
              technicians.map((tech) => (
                <label
                  key={tech.id}
                  htmlFor={`purge-tech-${tech.id}`}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    fontSize: '14px',
                    color: 'var(--text)',
                    cursor: 'pointer',
                    padding: '4px 0',
                  }}
                >
                  <input
                    id={`purge-tech-${tech.id}`}
                    type="checkbox"
                    checked={state.purgeTechIds.includes(tech.id)}
                    onChange={() => handlers.togglePurgeTech(tech.id)}
                  />
                  {tech.name} — {tech.email}
                </label>
              ))
            )}
          </div>
        )}
        <div className="er" style={{ marginBottom: '10px' }}>
          <div>
            <input
              type="date"
              value={state.purgeStartDate}
              onChange={(e: ChangeEvent<HTMLInputElement>) =>
                actions.setPurgeStartDate(e.target.value)
              }
            />
          </div>
          <div>
            <input
              type="date"
              value={state.purgeEndDate}
              onChange={(e: ChangeEvent<HTMLInputElement>) =>
                actions.setPurgeEndDate(e.target.value)
              }
            />
          </div>
        </div>
        {state.purgeError && (
          <div className="al aw" style={{ marginBottom: '10px', fontSize: '13px' }}>
            {state.purgeError}
          </div>
        )}
        {!state.isPurgeConfirmVisible && (
          <button
            type="button"
            className="btn btr"
            onClick={handlers.requestPurgeConfirmation}
            style={{ width: '100%', padding: '12px', fontSize: '14px' }}
          >
            DEMANDER LA PURGE DES TIMESHEETS
          </button>
        )}
        {state.isPurgeConfirmVisible && (
          <div
            className="card"
            style={{
              background: 'var(--surface2)',
              padding: '16px',
              marginTop: '10px',
              border: '1px solid var(--red)',
            }}
          >
            <div
              style={{
                fontSize: '13px',
                color: 'var(--text)',
                marginBottom: '12px',
                fontWeight: 700,
              }}
            >
              ATTENTION : Confirmez-vous la suppression des entrées timesheet de{' '}
              {state.purgeAllTechs
                ? 'tous les techniciens'
                : `${state.purgeTechIds.length} technicien(s) sélectionné(s)`}{' '}
              sur la période du {state.purgeStartDate} au {state.purgeEndDate} ?
            </div>
            <div style={{ display: 'flex', gap: '10px' }}>
              <button
                type="button"
                className="btn bts sm"
                disabled={state.isPurgeProcessing}
                onClick={() => actions.setIsPurgeConfirmVisible(false)}
                style={{ flex: 1 }}
              >
                ANNULER
              </button>
              <button
                type="button"
                className="btn btr sm"
                disabled={state.isPurgeProcessing}
                onClick={handlers.executeTimesheetPurge}
                style={{ flex: 1, background: 'var(--red)', color: '#fff' }}
              >
                {state.isPurgeProcessing ? 'PURGE EN COURS...' : 'CONFIRMER LA PURGE'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
