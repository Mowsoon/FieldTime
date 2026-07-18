import React, { useState } from 'react';
import { usePlanning } from '../hooks/usePlanning';
import useFieldTelemetry from '../hooks/useFieldTelemetry';
import useFieldForm from '../hooks/useFieldForm';
import { getWeekDays, getWeekNumber, getTodayFormatted } from '../utils/date';
import { generateDateOptions, computeFieldLockState } from '../utils/fieldLogic';

import FieldTimelineDisplay from '../components/FieldView/FieldTimelineDisplay';
import FieldInterventionModal from '../components/FieldView/FieldInterventionModal';

interface FieldViewProps {
  userEmail: string;
  isActive: boolean;
}

export default function FieldView({ userEmail, isActive }: FieldViewProps) {
  const todayYMD = getTodayFormatted();
  const [selectedDate, setSelectedDate] = useState(todayYMD);

  const dateOptions = generateDateOptions();
  const weekNumber = getWeekNumber(getWeekDays(0)[0]);

  const { slots: dayEvents = [], loading: loadingPlanning } = usePlanning({
    email: userEmail,
    start: selectedDate,
    end: selectedDate,
  });

  const {
    aggregatedTelemetry,
    apiError,
    setApiError,
    sendPointageToBus,
    handleManualAdjustment,
    isSubmittingAdjustment,
  } = useFieldTelemetry(userEmail, selectedDate);

  const formHandler = useFieldForm();

  const { isLocked, isCanceled, finalDeparted } = computeFieldLockState(
    selectedDate,
    todayYMD,
    dayEvents,
    aggregatedTelemetry.departed,
    aggregatedTelemetry.arrivedHome
  );

  return (
    <div className={`view ${isActive ? 'on' : ''}`}>
      <div className="lbl" style={{ marginBottom: '4px' }}>
        Semaine
      </div>
      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
        <span style={{ fontFamily: 'var(--fd)', fontSize: '14px', fontWeight: 700 }}>
          S{weekNumber} — Suivi Journalier
        </span>
      </div>

      <div className="lbl" style={{ marginTop: '12px' }}>
        Technicien
      </div>
      <div style={{ fontFamily: 'var(--fd)', fontSize: '14px', fontWeight: 700 }}>{userEmail}</div>

      <div className="lbl">Date</div>
      <div className="sw">
        <select value={selectedDate} onChange={(e) => setSelectedDate(e.target.value)}>
          {dateOptions.map((opt) => (
            <option key={opt.ymd} value={opt.ymd}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <div>
        {loadingPlanning && (
          <div style={{ fontSize: '12px', color: 'var(--muted)', marginBottom: '10px' }}>
            Synchronisation en cours...
          </div>
        )}

        <FieldTimelineDisplay
          dayEvents={dayEvents}
          telemetry={aggregatedTelemetry}
          lockState={{ isLocked, isCanceled, finalDeparted }}
          apiError={apiError}
          onClearError={() => setApiError(null)}
          onSendTelemetry={sendPointageToBus}
        />

        <button
          type="button"
          className="btn bts"
          onClick={formHandler.actions.openModal}
          style={{ marginTop: '24px', borderColor: 'var(--orange)', color: 'var(--orange)' }}
        >
          &#9998; RATTRAPAGE OUBLI POINTAGE / PROJET
        </button>
      </div>

      <FieldInterventionModal
        formHandler={formHandler}
        isGlobalOubliCase={aggregatedTelemetry.isGlobalOubliCase}
        isSubmittingAdjustment={isSubmittingAdjustment}
        onSubmitAdjustment={handleManualAdjustment}
      />
    </div>
  );
}
