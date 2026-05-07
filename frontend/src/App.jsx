import { useState, useEffect, useCallback } from 'react';
import useAdvisor from './hooks/useAdvisor';
import Header     from './components/Header';
import StatsBar   from './components/StatsBar';
import NextItem   from './components/NextItem';
import BuildPath  from './components/BuildPath';
import Alerts     from './components/Alerts';
import Enemies    from './components/Enemies';
import BuildLookup      from './components/BuildLookup';
import Dashboard        from './components/Dashboard';
import StrategyStudio   from './components/StrategyStudio';

const API = 'http://localhost:8000';

export default function App() {
  const { connected, gameRunning, gameData, advice, lastEvent } = useAdvisor();

  // ── Item skips ─────────────────────────────────────────────────────────────
  // sessionSkips  : cleared each new game, never persisted
  // permanentSkips: loaded from DB, persisted until nuked
  const [sessionSkips,   setSessionSkips]   = useState(new Set());
  const [permanentSkips, setPermanentSkips] = useState(new Set());

  // Load permanent skips from backend on mount
  useEffect(() => {
    fetch(`${API}/advisor/skipped-items`)
      .then(r => r.json())
      .then(rows => setPermanentSkips(new Set(rows.map(r => r.item_id))))
      .catch(() => {});
  }, []);

  // Clear session skips whenever a new game starts
  useEffect(() => {
    if (gameRunning) setSessionSkips(new Set());
  }, [gameRunning]);

  const allSkips = new Set([...sessionSkips, ...permanentSkips]);

  const skipItem = useCallback((itemId, permanent) => {
    setSessionSkips(prev => new Set([...prev, itemId]));
    if (permanent) {
      setPermanentSkips(prev => new Set([...prev, itemId]));
      // We need the name too — grab it from current advice
      fetch(`${API}/advisor/skip-item`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ item_id: itemId }),
      }).catch(() => {});
    }
  }, []);

  const unskipItem = useCallback((itemId) => {
    setPermanentSkips(prev => { const s = new Set(prev); s.delete(itemId); return s; });
    setSessionSkips(prev  => { const s = new Set(prev);  s.delete(itemId); return s; });
    fetch(`${API}/advisor/skip-item/${itemId}`, { method: 'DELETE' }).catch(() => {});
  }, []);

  // Filter skipped items from advice before passing to components
  const filteredAdvice = advice ? {
    ...advice,
    items: (advice.items ?? []).filter(i => !allSkips.has(i.id)),
    full_build_path: (advice.full_build_path ?? []).filter(i => !allSkips.has(i.id)),
  } : advice;

  const reorderItem = useCallback(async (itemId, direction) => {
    if (!advice?.full_build_path || !advice.champion || !advice.role) return;

    const path = advice.full_build_path;
    const ownedIds   = path.filter(i => i.owned).map(i => i.id);
    const pendingIds = path.filter(i => !i.owned).map(i => i.id);

    const idx = pendingIds.indexOf(itemId);
    if (idx === -1) return;

    if (direction === 'up'   && idx === 0)                    return;
    if (direction === 'down' && idx === pendingIds.length - 1) return;

    const newPending = [...pendingIds];
    const swapWith = direction === 'up' ? idx - 1 : idx + 1;
    [newPending[idx], newPending[swapWith]] = [newPending[swapWith], newPending[idx]];

    const newOrder = [...ownedIds, ...newPending];
    const champion = encodeURIComponent(advice.champion);
    const role     = encodeURIComponent(advice.role);

    await fetch(`${API}/advisor/build-order/${champion}/${role}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ item_order: newOrder, source: 'manual' }),
    }).catch(() => {});
  }, [advice]);

  return (
    <div className="app">
      <Header gameData={gameData} advice={advice} connected={connected} />

      {gameRunning && gameData ? (
        <>
          <StatsBar  gameData={gameData} advice={filteredAdvice} />
          <Alerts    advice={filteredAdvice} />
          <NextItem  advice={filteredAdvice} onSkip={skipItem} />
          <BuildPath advice={filteredAdvice} onSkip={skipItem} onReorder={reorderItem} />
          <Enemies   gameData={gameData} />
        </>
      ) : (
        <div className="waiting-screen">
          <div className="waiting-screen__icon">&#9876;</div>
          <div className="waiting-screen__text">
            {connected ? 'Waiting for a game...' : 'Connecting to backend...'}
          </div>
          {connected && (
            <>
              <div className="waiting-screen__sub">
                Start a game and this window will update automatically
              </div>
              <BuildLookup />
              <Dashboard onUnskip={unskipItem} permanentSkips={permanentSkips} />
              <StrategyStudio />
            </>
          )}
        </div>
      )}
    </div>
  );
}
