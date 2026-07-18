import React from 'react';
import { TimesheetEntry } from '../../types';
import { RemovalComputation } from '../../core/domain/timesheetIntervention';
import { extractTimeFromISO } from '../../utils/timesheetLogic';
import ReadOnlyRow from './ReadOnlyRow';

interface RemoveInterventionModalProps {
  targetEntry: TimesheetEntry;
  preview: RemovalComputation;
  errorMsg: string | null;
  isPending: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export default function RemoveInterventionModal({
  targetEntry,
  preview,
  errorMsg,
  isPending,
  onClose,
  onConfirm,
}: RemoveInterventionModalProps) {
  const startStr = extractTimeFromISO(targetEntry.start_time);
  const endStr = targetEntry.end_time ? extractTimeFromISO(targetEntry.end_time) : '...';
  const projectId = targetEntry.payload?.project_id as string | undefined;

  return (
    <div className="mo on">
      <div className="modal" style={{ maxWidth: '440px', borderTopColor: 'var(--red)' }}>
        <h3 className="mtit">Supprimer l&apos;Intervention</h3>

        {errorMsg && <div className="aw al">{errorMsg}</div>}

        <div className="aw al">
          {preview.isFullDeletion
            ? 'Cette intervention est la seule de la journée. Sa suppression effacera la totalité de la déclaration.'
            : `Suppression de l'intervention${projectId ? ` ${projectId}` : ''} (${startStr} – ${endStr}).`}
        </div>

        {!preview.isFullDeletion && (
          <>
            <div className="hr" style={{ marginTop: '16px' }} />
            <div className="lbl" style={{ marginTop: '12px' }}>
              Aperçu de la chronologie
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '8px' }}>
              {preview.entries.map((entry) => (
                <ReadOnlyRow key={entry.id} entry={entry} />
              ))}
            </div>
          </>
        )}

        <div className="hr" style={{ marginTop: '24px' }} />

        <div style={{ display: 'flex', gap: '12px', marginTop: '16px' }}>
          <button
            type="button"
            className="btn bts"
            onClick={onClose}
            disabled={isPending}
            style={{ margin: 0, flex: 1 }}
          >
            ANNULER
          </button>
          <button
            type="button"
            className="btn btr"
            onClick={onConfirm}
            disabled={isPending}
            style={{ margin: 0, flex: 1 }}
          >
            {isPending ? 'SUPPRESSION...' : 'CONFIRMER'}
          </button>
        </div>
      </div>
    </div>
  );
}
