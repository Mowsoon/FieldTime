import React, { useState } from 'react';
import { Technician } from '../hooks/useTechnicians';
import { getTodayFormatted } from '../utils/date';
import useTimesheetEvent from '../hooks/useTimesheetEvent';
import TimesheetEventDisplay from '../components/JournalView/TimesheetEventDisplay';

interface JournalViewProps {
  technicians: Technician[];
  isActive: boolean;
}

export default function JournalView({ technicians, isActive }: JournalViewProps) {
  const [selectedTech, setSelectedTech] = useState<string>('');
  const [journalDate, setJournalDate] = useState<string>(getTodayFormatted());

  const { data: timesheetEntries = [], isLoading } = useTimesheetEvent(
    selectedTech !== '' ? selectedTech : undefined,
    journalDate
  );

  const renderContent = () => {
    if (!selectedTech || !journalDate) {
      return (
        <div className="nd">
          <div className="ic">&#128203;</div>
          Selectionnez un technicien et une date
        </div>
      );
    }

    if (isLoading) {
      return <div className="nd">Chargement des pointages...</div>;
    }

    if (timesheetEntries.length > 0) {
      return <TimesheetEventDisplay entries={timesheetEntries} techId={selectedTech} />;
    }

    return (
      <div className="nd">
        <div className="ic">&#9201;</div>
        Aucun enregistrement
      </div>
    );
  };

  return (
    <div className={`view ${isActive ? 'on' : ''}`}>
      <div className="lbl">Technicien</div>
      <div className="sw">
        <select value={selectedTech} onChange={(e) => setSelectedTech(e.target.value)}>
          <option value="">-- Selectionner --</option>
          {technicians.map((tech) => (
            <option key={tech.id} value={tech.id}>
              {tech.name}
            </option>
          ))}
        </select>
      </div>

      <div className="lbl">Date</div>
      <input
        type="date"
        value={journalDate}
        onChange={(e) => setJournalDate(e.target.value)}
        style={{ marginBottom: '12px' }}
      />

      <div>{renderContent()}</div>
    </div>
  );
}
