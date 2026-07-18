import React from 'react';
import { TimelineComputation } from '../../core/domain/timesheetIntervention';
import { InterventionFormState } from '../../hooks/useInterventionForm';
import ReadOnlyRow from './ReadOnlyRow';

interface AddInterventionModalProps {
  form: InterventionFormState;
  preview: TimelineComputation;
  errorMsg: string | null;
  isPending: boolean;
  onClose: () => void;
  onSave: () => void;
  onFieldChange: (field: keyof InterventionFormState, value: string) => void;
}

export default function AddInterventionModal({
  form,
  preview,
  errorMsg,
  isPending,
  onClose,
  onSave,
  onFieldChange,
}: AddInterventionModalProps) {
  return (
    <div className="mo on">
      <div className="modal" style={{ maxWidth: '440px' }}>
        <h3 className="mtit">Nouvelle Intervention</h3>

        {errorMsg && <div className="aw al">{errorMsg}</div>}

        <div className="fg">
          <div className="lbl">Numéro de Projet</div>
          <input
            type="text"
            value={form.projectId}
            placeholder="Ex: PO_12345"
            onChange={(e) => onFieldChange('projectId', e.target.value)}
          />
        </div>

        <div className="er">
          <div>
            <div className="lbl">Arrivée Site</div>
            <input
              type="time"
              value={form.startHour}
              onChange={(e) => onFieldChange('startHour', e.target.value)}
            />
          </div>
          <div>
            <div className="lbl">Départ Site</div>
            <input
              type="time"
              value={form.endHour}
              onChange={(e) => onFieldChange('endHour', e.target.value)}
            />
          </div>
        </div>

        <div className="hr" style={{ marginTop: '20px' }} />

        <div className="lbl" style={{ marginTop: '12px' }}>
          Aperçu de la chronologie
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '8px' }}>
          {preview.entries.map((entry) => (
            <ReadOnlyRow key={entry.id} entry={entry} />
          ))}
        </div>

        <div className="hr" style={{ marginTop: '24px' }} />

        <div style={{ display: 'flex', gap: '12px', marginTop: '16px' }}>
          <button
            type="button"
            className="btn bts"
            onClick={onClose}
            style={{ margin: 0, flex: 1 }}
          >
            ANNULER
          </button>
          <button
            type="button"
            className="btn btb"
            onClick={onSave}
            disabled={isPending}
            style={{ margin: 0, flex: 1 }}
          >
            {isPending ? 'SAUVEGARDE...' : 'ENREGISTRER'}
          </button>
        </div>
      </div>
    </div>
  );
}
