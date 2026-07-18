import React, { useState } from 'react';
import { useTechnicians } from '../hooks/useTechnicians';
import PlanningView from '../views/PlanningView';
import JournalView from '../views/JournalView';
import ManagementView from '../views/ManagementView';
import FieldView from '../views/FieldView';
import Tabs from './Tabs';

interface DashboardProps {
  viewMode: 'hr' | 'tech';
  userEmail: string;
}

export default function Dashboard({ viewMode, userEmail }: Readonly<DashboardProps>) {
  const { technicians, isLoading, error, addTechnician, updateTechnician, deleteTechnician } =
    useTechnicians(viewMode === 'hr');
  const [currentTab, setCurrentTab] = useState<string>(viewMode === 'tech' ? 'field' : 'planning');

  if (isLoading) {
    return (
      <div className="al ai" style={{ margin: '16px' }}>
        Chargement des données techniciens...
      </div>
    );
  }

  return (
    <>
      {error && (
        <div className="al aw" style={{ margin: '16px' }}>
          {error}
        </div>
      )}

      <Tabs currentTab={currentTab} onTabChange={setCurrentTab} viewMode={viewMode} />

      {viewMode === 'hr' ? (
        <>
          <PlanningView
            isActive={currentTab === 'planning'}
            technicians={technicians}
            lockedTechEmail=""
          />
          <JournalView isActive={currentTab === 'journal'} technicians={technicians} />
          <ManagementView
            isActive={currentTab === 'management'}
            technicians={technicians}
            onAdd={addTechnician}
            onUpdate={updateTechnician}
            onDelete={deleteTechnician}
          />
        </>
      ) : (
        <>
          <FieldView isActive={currentTab === 'field'} userEmail={userEmail} />
          <PlanningView
            isActive={currentTab === 'planning'}
            technicians={technicians}
            lockedTechEmail={userEmail}
          />
        </>
      )}
    </>
  );
}
