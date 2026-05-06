import { useState } from 'react';

function SkipConfirm({ item, onConfirm, onCancel }) {
  return (
    <div className="skip-confirm skip-confirm--inline">
      <span className="skip-confirm__label">Skip <strong>{item.name}</strong>?</span>
      <div className="skip-confirm__actions">
        <button className="skip-confirm__btn" onClick={() => onConfirm(false)}>This game</button>
        <button className="skip-confirm__btn skip-confirm__btn--perm" onClick={() => onConfirm(true)}>Always</button>
        <button className="skip-confirm__btn skip-confirm__btn--cancel" onClick={onCancel}>✕</button>
      </div>
    </div>
  );
}

export default function BuildPath({ advice, onSkip, onReorder }) {
  const [confirming, setConfirming] = useState(null);

  if (!advice?.full_build_path?.length) return null;

  const path    = advice.full_build_path;
  const owned   = path.filter(i => i.owned);
  const pending = path.filter(i => !i.owned);
  const next    = pending[0];

  const handleSkip = (item, permanent) => {
    setConfirming(null);
    onSkip(item.id, permanent);
    if (permanent) {
      fetch('http://localhost:8000/advisor/skip-item', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_id: item.id, name: item.name }),
      }).catch(() => {});
    }
  };

  return (
    <section className="panel">
      <div className="panel__title">
        BUILD PATH
        <span className="panel__title__sub">{owned.length}/{path.length}</span>
      </div>

      <div className="build-path">
        {path.map((item, idx) => {
          const isNext    = !item.owned && item.id === next?.id;
          const pendingIdx = pending.indexOf(item);   // -1 if owned

          if (confirming === item.id && !item.owned) {
            return (
              <SkipConfirm key={idx} item={item}
                onConfirm={(permanent) => handleSkip(item, permanent)}
                onCancel={() => setConfirming(null)}
              />
            );
          }

          return (
            <div key={idx} className={`build-item ${item.owned ? 'build-item--owned' : ''} ${isNext ? 'build-item--next' : ''}`}>
              <span className="build-item__check">{item.owned ? '✓' : isNext ? '→' : '○'}</span>
              <span className="build-item__name">{item.name}</span>
              {!item.owned && (
                <>
                  <span className="build-item__cost">{item.cost.toLocaleString()}g</span>
                  <div className="build-item__actions">
                    <button
                      className="reorder-btn"
                      disabled={pendingIdx === 0}
                      title="Move up"
                      onClick={() => onReorder?.(item.id, 'up')}
                    >↑</button>
                    <button
                      className="reorder-btn"
                      disabled={pendingIdx === pending.length - 1}
                      title="Move down"
                      onClick={() => onReorder?.(item.id, 'down')}
                    >↓</button>
                    <button className="skip-btn skip-btn--sm" title="Skip this item" onClick={() => setConfirming(item.id)}>✕</button>
                  </div>
                </>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
