/**
 * useAdvisor — WebSocket hook
 * Connects to ws://localhost:8000/ws and keeps the latest
 * game state + advice in React state.
 * Auto-reconnects every 3s if the connection drops.
 */
import { useState, useEffect, useRef, useCallback } from 'react';

const WS_URL = 'ws://localhost:8000/ws';
const RECONNECT_MS = 3000;

export default function useAdvisor() {
  const [connected, setConnected]   = useState(false);
  const [gameRunning, setGameRunning] = useState(false);
  const [gameData, setGameData]     = useState(null);   // state.summary
  const [advice, setAdvice]         = useState(null);   // advisor output
  const [lastEvent, setLastEvent]   = useState(null);   // timestamp of last message
  const wsRef = useRef(null);
  const reconnectRef = useRef(null);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      clearTimeout(reconnectRef.current);
      // Heartbeat ping every 25s
      ws._ping = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send('ping');
      }, 25000);
    };

    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        setLastEvent(Date.now());

        switch (msg.type) {
          case 'initial_state':
          case 'state_update':
            setGameRunning(true);
            setGameData(msg.data);
            if (msg.advice) setAdvice(msg.advice);
            break;
          case 'game_start':
            setGameRunning(true);
            break;
          case 'game_end':
            setGameRunning(false);
            setGameData(null);
            setAdvice(null);
            break;
          case 'no_game':
            setGameRunning(false);
            break;
          default:
            break;
        }
      } catch {
        // ignore parse errors
      }
    };

    ws.onerror = () => {
      setConnected(false);
    };

    ws.onclose = () => {
      setConnected(false);
      clearInterval(ws._ping);
      reconnectRef.current = setTimeout(connect, RECONNECT_MS);
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectRef.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return { connected, gameRunning, gameData, advice, lastEvent };
}
