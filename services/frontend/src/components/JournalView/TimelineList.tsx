import React from 'react';
import { TimesheetEntry } from '../../types';

interface TimelineInputProps {
  id: string;
  label: string;
  value: string;
  onChange: (val: string) => void;
}

function TimelineInput({ id, label, value, onChange }: TimelineInputProps) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
      <label htmlFor={id} className="lbl" style={{ margin: 0 }}>
        {label}
      </label>
      <input
        id={id}
        type="time"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        style={{ width: '130px', textAlign: 'center' }}
      />
    </div>
  );
}

interface TimelineListProps {
  entries: TimesheetEntry[];
  boundaries: string[];
  onChange: (idx: number, val: string) => void;
}

export default function TimelineList({ entries, boundaries, onChange }: TimelineListProps) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
      <TimelineInput
        id="bound-0"
        label="DÉBUT INITIAL"
        value={boundaries[0] || ''}
        onChange={(val) => onChange(0, val)}
      />
      {entries.map((entry, idx) => (
        <React.Fragment key={entry.id}>
          <div style={{ paddingLeft: '8px', marginTop: '2px', marginBottom: '2px' }}>
            <div
              style={{
                borderLeft: '2px solid var(--blue)',
                paddingLeft: '16px',
                color: 'var(--blue)',
                fontFamily: 'var(--fd)',
                fontWeight: 700,
                fontSize: '13px',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
              }}
            >
              {entry.action_type.replace(/_/g, ' ')}
            </div>
          </div>
          <TimelineInput
            id={`bound-${idx + 1}`}
            label={idx === entries.length - 1 ? 'FIN DE JOURNÉE' : 'TRANSITION / FIN'}
            value={boundaries[idx + 1] || ''}
            onChange={(val) => onChange(idx + 1, val)}
          />
        </React.Fragment>
      ))}
    </div>
  );
}
