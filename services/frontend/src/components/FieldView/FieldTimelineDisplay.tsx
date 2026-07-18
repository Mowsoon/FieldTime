import React, { useMemo } from 'react';
import { PlanningSlot } from '../../hooks/usePlanning';
import { getEventStyle } from '../../utils/fieldLogic';
import { AggregatedTelemetry } from '../../core/domain/telemetry';

interface FieldTimelineDisplayProps {
  dayEvents: PlanningSlot[];
  telemetry: AggregatedTelemetry;
  lockState: { isLocked: boolean; isCanceled: boolean; finalDeparted: boolean };
  apiError: string | null;
  onClearError: () => void;
  onSendTelemetry: (eventType: string, projectId: string | null) => void;
}

export default function FieldTimelineDisplay({
  dayEvents,
  telemetry,
  lockState,
  apiError,
  onClearError,
  onSendTelemetry,
}: FieldTimelineDisplayProps) {
  const { arrivedHome, activeSiteKey, completedEvents, skippedEvents } = telemetry;
  const { isLocked, isCanceled, finalDeparted } = lockState;

  const { structuredBlocks, allInterventionsFinished } = useMemo(() => {
    const blocks: React.ReactNode[] = [];
    let interventionCount = 0;
    const distinctTypes = Array.from(new Set(dayEvents.map((l) => l.type)));

    distinctTypes.forEach((type, index) => {
      const currentStyle = getEventStyle(type);
      const typeLeaves = dayEvents.filter((l) => l.type === type);
      const hasAm = typeLeaves.some((l) => l.period === 'AM' || l.period === 'DAY');
      const hasPm = typeLeaves.some((l) => l.period === 'PM' || l.period === 'DAY');
      const hasHno = typeLeaves.some((l) => l.period === 'HNO');

      const appendBlock = (timeLabel: string, blockKey: string, keyIdx: string) => {
        interventionCount += 1;
        const isFinished = !!completedEvents[blockKey];
        const isSkipped = !!skippedEvents[blockKey];
        const isCurrentlyOnThisSite = activeSiteKey === blockKey;

        let actionButtons: React.ReactNode = null;
        if (!isLocked && finalDeparted && !isFinished && !isSkipped) {
          if (activeSiteKey === null) {
            actionButtons = (
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  type="button"
                  className="btn bts sm"
                  onClick={() => onSendTelemetry('PASSER', blockKey)}
                >
                  PASSER
                </button>
                <button
                  type="button"
                  className="btn btp sm"
                  onClick={() => onSendTelemetry('ARRIVEE_SITE', blockKey)}
                >
                  ARRIVÉE SITE
                </button>
              </div>
            );
          } else if (isCurrentlyOnThisSite) {
            actionButtons = (
              <button
                type="button"
                className="btn btr sm"
                onClick={() => onSendTelemetry('DEPART_SITE', blockKey)}
              >
                DÉPART SITE
              </button>
            );
          }
        }

        let textStyle: React.CSSProperties = {
          opacity: 1,
          textDecoration: 'none',
          whiteSpace: 'pre-line',
        };
        let updatedTypeLabel = type;

        if (isFinished) {
          textStyle = { opacity: 0.6, textDecoration: 'line-through' };
        } else if (isSkipped) {
          textStyle = { opacity: 0.8, color: 'var(--orange)' };
          updatedTypeLabel = `${type} (Passé)`;
        }

        blocks.push(
          <div
            key={keyIdx}
            className="tc-card"
            style={{ borderLeftColor: currentStyle.borderLeftColor }}
          >
            <div className="tc-time" style={{ color: currentStyle.color }}>
              {timeLabel}
            </div>
            <div className="tc-type" style={textStyle}>
              {updatedTypeLabel}
            </div>
            {actionButtons && (
              <div style={{ marginTop: '8px', display: 'flex', justifyContent: 'flex-end' }}>
                {actionButtons}
              </div>
            )}
          </div>
        );
      };

      if (hasAm && hasPm) appendBlock('JOURNÉE (08:00 - 18:00)', type, `full-${index}`);
      else {
        if (hasAm) appendBlock('MATIN (08:00 - 12:00)', type, `am-${index}`);
        if (hasPm) appendBlock('APRÈS-MIDI (14:00 - 18:00)', type, `pm-${index}`);
      }
      if (hasHno) appendBlock('NUIT / HNO (22:00 - 06:00)', type, `hno-${index}`);
    });

    const activeCompletedCount =
      Object.keys(completedEvents).length + Object.keys(skippedEvents).length;
    return {
      structuredBlocks: blocks,
      allInterventionsFinished: interventionCount > 0 && activeCompletedCount === interventionCount,
    };
  }, [
    dayEvents,
    completedEvents,
    skippedEvents,
    activeSiteKey,
    isLocked,
    finalDeparted,
    onSendTelemetry,
  ]);

  if (dayEvents.length === 0) {
    return (
      <div className="nd">
        <div className="ic">&#128197;</div>Aucune intervention planifiée pour cette journée
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '12px' }}>
      {isCanceled && (
        <div className="aw al" style={{ marginBottom: '12px', fontSize: '13px' }}>
          Pointages expirés et annulés (journée non clôturée).
        </div>
      )}
      {apiError && (
        <div className="aw al">
          {apiError}
          <button
            type="button"
            onClick={onClearError}
            className="btn bts sm"
            style={{ marginTop: '8px' }}
          >
            Fermer
          </button>
        </div>
      )}
      {!isLocked && !finalDeparted && (
        <button
          type="button"
          className="btn btp"
          onClick={() => onSendTelemetry('DEPART_MAISON', null)}
          style={{ width: '100%', padding: '12px' }}
        >
          DEPART DOMICILE
        </button>
      )}
      <div className="tc-container" style={{ margin: 0 }}>
        {structuredBlocks}
      </div>
      {!isLocked && finalDeparted && allInterventionsFinished && !arrivedHome && (
        <button
          type="button"
          className="btn bts"
          onClick={() => onSendTelemetry('ARRIVEE_MAISON', null)}
          style={{
            width: '100%',
            padding: '12px',
            borderColor: 'var(--green)',
            color: 'var(--green)',
          }}
        >
          ARRIVEE DOMICILE
        </button>
      )}
      {arrivedHome && (
        <div
          style={{
            textAlign: 'center',
            fontSize: '13px',
            color: 'var(--green)',
            fontWeight: 600,
            padding: '8px',
          }}
        >
          &#10004; Journée de travail clôturée
        </div>
      )}
    </div>
  );
}
