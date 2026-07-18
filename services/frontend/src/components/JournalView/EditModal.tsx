import React from 'react';
import { TimesheetEntry } from '../../types';
import TimelineList from './TimelineList';

interface EditModalProps {
  entries: TimesheetEntry[];
  boundaries: string[];
  errorMsg: string | null;
  isPending: boolean;
  onClose: () => void;
  onSave: () => void;
  onBoundaryChange: (idx: number, val: string) => void;
}

export default function EditModal({
  entries,
  boundaries,
  errorMsg,
  isPending,
  onClose,
  onSave,
  onBoundaryChange,
}: EditModalProps) {
  return (
    <div className="mo on">
      <div className="modal" style={{ maxWidth: '440px' }}>
        <h3 className="mtit">Ajustement Chronologie</h3>

        {errorMsg && <div className="aw al">{errorMsg}</div>}

        <div style={{ marginBottom: '20px' }}>
          <TimelineList entries={entries} boundaries={boundaries} onChange={onBoundaryChange} />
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
