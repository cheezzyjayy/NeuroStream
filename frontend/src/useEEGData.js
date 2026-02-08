import { useState, useEffect } from 'react';

export function useEEGData() {
  const [data, setData] = useState({ channels: [0, 0, 0, 0, 0, 0, 0, 0], avg: 0 });

  useEffect(() => {
    const socket = new WebSocket('ws://localhost:8000/ws/eeg');
    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      setData(payload);
    };
    return () => socket.close();
  }, []);

  return data;
}