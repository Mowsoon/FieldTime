import React from 'react';
import useClock from '../hooks/useClock';

export default function Header() {
  const timeStr = useClock();

  return (
    <div className="topbar">
      <div className="logo">
        CHRONO<span>TERRAIN</span>
      </div>
      <div className="clock" id="clock">
        {timeStr}
      </div>
    </div>
  );
}
