import React from 'react';
import { ManualIntervention } from '../../types';
import useFieldForm from '../../hooks/useFieldForm';

interface FieldInterventionModalProps {
  formHandler: ReturnType<typeof useFieldForm>;
  isGlobalOubliCase: boolean;
  isSubmittingAdjustment: boolean;
  onSubmitAdjustment: (
    date: string,
    dep: string,
    arr: string,
    interventions: ManualIntervention[]
  ) => void;
}

export default function FieldInterventionModal({
  formHandler,
  isGlobalOubliCase,
  isSubmittingAdjustment,
  onSubmitAdjustment,
}: FieldInterventionModalProps) {
  const { state, actions } = formHandler;

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    actions.setFormError(null);
    try {
      await onSubmitAdjustment(
        state.formDate,
        state.homeDepartureHour,
        state.homeArrivalHour,
        state.manualInterventions
      );
      actions.closeModal();
    } catch (err: unknown) {
      if (err instanceof Error) {
        actions.setFormError(err.message || 'Erreur lors de la soumission.');
      } else {
        actions.setFormError('Erreur lors de la soumission.');
      }
    }
  };

  return (
    <div className={`mo ${state.isModalOpen ? 'on' : ''}`} role="dialog">
      <div className="modal">
        <div className="mtit">RATTRAPAGE DE POINTAGE</div>
        {state.formError && <div className="al aw">{state.formError}</div>}
        <form onSubmit={handleManualSubmit}>
          <div className="fg">
            <div className="lbl">Jour de l&apos;intervention</div>
            <input
              type="date"
              value={state.formDate}
              onChange={(e) => actions.setFormDate(e.target.value)}
              required
            />
          </div>
          {isGlobalOubliCase ? (
            <>
              <div className="fg">
                <div className="lbl">Horaire Départ Domicile</div>
                <input
                  type="time"
                  value={state.homeDepartureHour}
                  onChange={(e) => actions.setHomeDepartureHour(e.target.value)}
                  required
                />
              </div>
              <div className="hr" />
              <div className="lbl" style={{ color: 'var(--orange)' }}>
                Interventions du Jour
              </div>
            </>
          ) : (
            <div className="al ai" style={{ fontSize: '12px', marginBottom: '16px' }}>
              Journée pointée. Renseignez uniquement le projet manquant de PlanningPME.
            </div>
          )}
          {state.manualInterventions.map((item: ManualIntervention, idx: number) => (
            <div
              key={item.id || `manual-${idx}`}
              className="card"
              style={{ padding: '12px', marginBottom: '8px' }}
            >
              <div className="fg">
                <div className="lbl">
                  Numéro du Projet {isGlobalOubliCase ? '/ PO' : 'Manquant'}
                </div>
                <input
                  type="text"
                  value={item.projectId}
                  placeholder="Ex: PO_12345"
                  onChange={(e) => actions.updateIntervention(idx, 'projectId', e.target.value)}
                  required
                />
              </div>
              <div className="er">
                <div>
                  <div className="lbl">Arrivée Site</div>
                  <input
                    type="time"
                    value={item.arrivalHour}
                    onChange={(e) => actions.updateIntervention(idx, 'arrivalHour', e.target.value)}
                    required
                  />
                </div>
                <div>
                  <div className="lbl">Départ Site</div>
                  <input
                    type="time"
                    value={item.departureHour}
                    onChange={(e) =>
                      actions.updateIntervention(idx, 'departureHour', e.target.value)
                    }
                    required
                  />
                </div>
              </div>
            </div>
          ))}
          <button
            type="button"
            className="btn bts sm"
            onClick={actions.addInterventionBlock}
            style={{ marginBottom: '16px' }}
          >
            + AJOUTER UN PROJET {isGlobalOubliCase ? '' : 'MANQUANT'}
          </button>
          {isGlobalOubliCase && (
            <>
              <div className="hr" />
              <div className="fg">
                <div className="lbl">Horaire Arrivée Domicile</div>
                <input
                  type="time"
                  value={state.homeArrivalHour}
                  onChange={(e) => actions.setHomeArrivalHour(e.target.value)}
                  required
                />
              </div>
            </>
          )}
          <div className="hr" />
          <div className="er">
            <button
              type="button"
              className="btn bts"
              onClick={actions.closeModal}
              disabled={isSubmittingAdjustment}
            >
              ANNULER
            </button>
            <button type="submit" className="btn btp" disabled={isSubmittingAdjustment}>
              {isSubmittingAdjustment ? 'EN COURS...' : 'VALIDER'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
