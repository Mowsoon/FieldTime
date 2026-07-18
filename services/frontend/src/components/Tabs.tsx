import React, { KeyboardEvent } from 'react';

interface TabsProps {
  currentTab: string;
  onTabChange: (tabName: string) => void;
  viewMode: 'hr' | 'tech';
}

function Tabs({ currentTab, onTabChange, viewMode }: TabsProps) {
  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>, tabName: string) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      onTabChange(tabName);
    }
  };

  const isHr = viewMode === 'hr';

  return (
    <div className="tabs" role="tablist">
      {viewMode === 'tech' && (
        <div
          className={`tab ${currentTab === 'field' ? 'on' : ''}`}
          onClick={() => onTabChange('field')}
          onKeyDown={(e) => handleKeyDown(e, 'field')}
          role="tab"
          tabIndex={0}
          aria-selected={currentTab === 'field'}
        >
          &#128667; TERRAIN
        </div>
      )}
      <div
        className={`tab ${currentTab === 'planning' ? 'on' : ''}`}
        onClick={() => onTabChange('planning')}
        onKeyDown={(e) => handleKeyDown(e, 'planning')}
        role="tab"
        tabIndex={0}
        aria-selected={currentTab === 'planning'}
      >
        &#128197; PLANNING
      </div>
      {isHr && (
        <div
          className={`tab ${currentTab === 'journal' ? 'on' : ''}`}
          onClick={() => onTabChange('journal')}
          onKeyDown={(e) => handleKeyDown(e, 'journal')}
          role="tab"
          tabIndex={0}
          aria-selected={currentTab === 'journal'}
        >
          &#128203; JOURNAL
        </div>
      )}
      {isHr && (
        <div
          className={`tab ${currentTab === 'management' ? 'on' : ''}`}
          onClick={() => onTabChange('management')}
          onKeyDown={(e) => handleKeyDown(e, 'management')}
          role="tab"
          tabIndex={0}
          aria-selected={currentTab === 'management'}
        >
          &#9881; GESTION
        </div>
      )}
    </div>
  );
}

export default Tabs;
