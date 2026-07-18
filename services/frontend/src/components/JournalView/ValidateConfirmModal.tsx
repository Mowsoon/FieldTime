import React, { useState } from 'react';

interface ValidateConfirmModalProps {
  entryCount: number;
  errorMsg: string | null;
  isPending: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export default function ValidateConfirmModal({
  entryCount,
  errorMsg,
  isPending,
  onClose,
  onConfirm,
}: ValidateConfirmModalProps) {
  const [isAcknowledged, setIsAcknowledged] = useState(false);

  return (
    <div className="mo on">
      <div className="modal" style={{ maxWidth: '440px', borderTopColor: 'var(--red)' }}>
        <h3 className="mtit">Valider la Journée</h3>

        {errorMsg && <div className="aw al">{errorMsg}</div>}

        <div className="al aw" style={{ fontWeight: 700 }}>
          &#9888; Action définitive et irréversible. Une fois validés, ces {entryCount} événement(s)
          ne pourront plus être modifiés, ni par le technicien depuis le terrain, ni depuis ce
          journal.
        </div>

        <label
          htmlFor="validate-ack-checkbox"
          style={{
            display: 'flex',
            alignItems: 'flex-start',
            gap: '10px',
            marginTop: '16px',
            cursor: 'pointer',
          }}
        >
          <input
            id="validate-ack-checkbox"
            type="checkbox"
            checked={isAcknowledged}
            onChange={(e) => setIsAcknowledged(e.target.checked)}
            style={{ width: 'auto', marginTop: '3px' }}
          />
          <span style={{ fontSize: '13px', color: 'var(--text)' }}>
            Je confirme avoir vérifié les horaires et je comprends que cette validation est
            définitive et irréversible.
          </span>
        </label>

        <div className="hr" style={{ marginTop: '20px' }} />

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
            disabled={isPending || !isAcknowledged}
            style={{ margin: 0, flex: 1 }}
          >
            {isPending ? 'VALIDATION...' : 'CONFIRMER LA VALIDATION'}
          </button>
        </div>
      </div>
    </div>
  );
}
