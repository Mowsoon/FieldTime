import React, { useState } from 'react';
import { TimesheetEntry } from '../../types';
import useTimesheetForm from '../../hooks/useTimesheetForm';
import useInterventionForm from '../../hooks/useInterventionForm';
import useRemoveInterventionForm from '../../hooks/useRemoveInterventionForm';
import { useValidateTimesheetEvents } from '../../hooks/useTimesheetEvent';
import ReadOnlyRow from './ReadOnlyRow';
import EditModal from './EditModal';
import AddInterventionModal from './AddInterventionModal';
import RemoveInterventionModal from './RemoveInterventionModal';
import ValidateConfirmModal from './ValidateConfirmModal';

interface TimesheetEventDisplayProps {
  entries: TimesheetEntry[];
  techId: string;
}

export default function TimesheetEventDisplay({ entries, techId }: TimesheetEventDisplayProps) {
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [isAdding, setIsAdding] = useState<boolean>(false);
  const [isValidating, setIsValidating] = useState<boolean>(false);
  const [removingEntry, setRemovingEntry] = useState<TimesheetEntry | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [validateErrorMsg, setValidateErrorMsg] = useState<string | null>(null);
  const [removeErrorMsg, setRemoveErrorMsg] = useState<string | null>(null);

  const isValidated = entries.every((entry) => entry.status === 'VALIDATED');

  const { boundaries, changeBoundary, save, isPending } = useTimesheetForm(
    entries,
    techId,
    isEditing,
    () => setIsEditing(false),
    setErrorMsg
  );

  const {
    form,
    updateField,
    preview,
    save: saveIntervention,
    isPending: isAddPending,
  } = useInterventionForm(entries, techId, isAdding, () => setIsAdding(false), setErrorMsg);

  const {
    preview: removePreview,
    save: confirmRemoval,
    isPending: isRemovePending,
  } = useRemoveInterventionForm(
    entries,
    techId,
    removingEntry,
    () => setRemovingEntry(null),
    setRemoveErrorMsg
  );

  const validateMutation = useValidateTimesheetEvents(techId);

  const handleConfirmValidation = () => {
    setValidateErrorMsg(null);
    validateMutation.mutate(
      entries.map((entry) => entry.id),
      {
        onSuccess: () => setIsValidating(false),
        onError: (err: Error) => setValidateErrorMsg(err.message),
      }
    );
  };

  if (entries.length === 0) return null;

  return (
    <div
      className="dc"
      style={{ marginTop: '16px', borderColor: isValidated ? 'var(--green)' : 'var(--blue)' }}
    >
      <div
        className="dch"
        style={{
          background: isValidated ? 'rgba(34, 197, 94, 0.1)' : 'rgba(59, 130, 246, 0.1)',
          color: isValidated ? 'var(--green)' : 'var(--blue)',
        }}
      >
        <span>Événement Journalier</span>
        {isValidated ? (
          <span className="badge bk">&#10004; VALIDÉ</span>
        ) : (
          <div style={{ display: 'flex', gap: '8px' }}>
            <button type="button" className="btn bts sm" onClick={() => setIsAdding(true)}>
              + AJOUTER INTERVENTION
            </button>
            <button type="button" className="btn bts sm" onClick={() => setIsEditing(true)}>
              MODIFIER
            </button>
            <button
              type="button"
              className="btn btb sm"
              style={{ margin: 0 }}
              onClick={() => setIsValidating(true)}
            >
              VALIDER
            </button>
          </div>
        )}
      </div>
      <div className="dci" style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {entries.map((entry) => (
          <div key={entry.id} style={{ display: 'flex', alignItems: 'stretch', gap: '8px' }}>
            <div style={{ flex: 1 }}>
              <ReadOnlyRow entry={entry} />
            </div>
            {!isValidated && entry.action_type === 'INTERVENTION' && (
              <button
                type="button"
                className="btn btr sm"
                style={{ margin: 0, alignSelf: 'center', padding: '6px 10px' }}
                onClick={() => {
                  setRemoveErrorMsg(null);
                  setRemovingEntry(entry);
                }}
              >
                &#10005;
              </button>
            )}
          </div>
        ))}
      </div>
      {isEditing && (
        <EditModal
          entries={entries}
          boundaries={boundaries}
          errorMsg={errorMsg}
          isPending={isPending}
          onClose={() => setIsEditing(false)}
          onSave={save}
          onBoundaryChange={changeBoundary}
        />
      )}
      {isAdding && (
        <AddInterventionModal
          form={form}
          preview={preview}
          errorMsg={errorMsg}
          isPending={isAddPending}
          onClose={() => setIsAdding(false)}
          onSave={saveIntervention}
          onFieldChange={updateField}
        />
      )}
      {removingEntry && (
        <RemoveInterventionModal
          targetEntry={removingEntry}
          preview={removePreview}
          errorMsg={removeErrorMsg}
          isPending={isRemovePending}
          onClose={() => setRemovingEntry(null)}
          onConfirm={confirmRemoval}
        />
      )}
      {isValidating && (
        <ValidateConfirmModal
          entryCount={entries.length}
          errorMsg={validateErrorMsg}
          isPending={validateMutation.isPending}
          onClose={() => setIsValidating(false)}
          onConfirm={handleConfirmValidation}
        />
      )}
    </div>
  );
}
