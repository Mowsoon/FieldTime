import { useState, useEffect } from 'react';

export default function useClock(): string {
  const [timeStr, setTimeStr] = useState<string>('--:--:--');

  useEffect(() => {
    const pad = (num: number): string => String(num).padStart(2, '0');

    const updateTime = () => {
      const now = new Date();
      setTimeStr(`${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`);
    };

    const intervalId = setInterval(updateTime, 1000);
    updateTime();

    return () => clearInterval(intervalId);
  }, []);

  return timeStr;
}
