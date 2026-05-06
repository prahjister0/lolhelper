import { useState } from 'react';

function SkipConfirm({ item, onConfirm, onCancel }) {
  return (
    <div className="skip-confirm">
      <span className="skip-confirm__label">Skip <strong>{item.name}</strong>?</span>
      <div className="skip-confirm__actions">
        <button className="skip-confirm__btn" onClick={() => onConfirm(false)}>
          This game
        </button>
        <button className="skip-confirm__btn skip-confirm__btn--perm" onClick={() => onConfirm(true)}>
          Always
        </button>
        <button className="skip-confirm__btn skip-confirm__btn--cancel" onClick={onCancel}>
          ✕
        </button>
      </div>
    </div>
  );
}

function ItemRow({ item, isTop, onSkip }) {
  const [confirming, setConfirming] = useState(false);

  if (confirming) {
    return (
      <SkipConfirm
        item={item}
        onConfirm={(permanent) => { setConfirming(false); onSkip(item.id, item.name, permanent); }}
        onCancel={() => setConfirming(false)}
      />
    );
  }

  if (isTop) {
    const pct      = item.progress_pct ?? 0;
    const canAfford = item.can_afford;
    const barColor  = canAfford ? '#66bb6a' : pct > 66 ? '#ffb74d' : '#4fc3f7';
    return (
      <>
        <div className={`next-item ${canAfford ? 'next-item--ready' : ''}`}>
          <div className="next-item__name">{item.name}</div>
          <div className="next-item__cost">{item.cost.toLocaleString()}g</div>
          <button className="skip-btn" title="Skip this item" onClick={() => setConfirming(true)}>✕</button>
        </div>
        <div className="progress-wrap">
          <div className="progress-bar" style={{ width: `${pct}%`, background: barColor }} />
        </div>
        <div className="next-item__status">
          {canAfford
            ? <span className="badge badge--green">BUY NOW</span>
            : <span className="badge badge--blue">Need {Math.ceil(item.gold_needed).toLocaleString()}g more</span>
          }
          <span className="next-item__pct">{pct.toFixed(0)}%</span>
        </div>
      </>
    );
  }

  return (
    <div className="next-item__queued">
      <span>{item.name}</span>
      <span>{item.cost.toLocaleString()}g</span>
      <button className="skip-btn skip-btn--sm" title="Skip this item" onClick={() => setConfirming(true)}>✕</button>
    </div>
  );
}

export default function NextItem({ advice, onSkip }) {
  if (!advice?.items?.length) {
    return (
      <section className="panel">
        <div className="panel__title">NEXT ITEM</div>
        <div className="panel__empty">No item data yet</div>
      </section>
    );
  }

  const handleSkip = (id, name, permanent) => {
    onSkip(id, permanent);
    // Also POST the name so backend stores it for the skipped-items list
    if (permanent) {
      fetch('http://localhost:8000/advisor/skip-item', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ item_id: id, name }),
      }).catch(() => {});
    }
  };

  const [top, ...rest] = advice.items;

  return (
    <section className="panel">
      <div className="panel__title">NEXT ITEM</div>
      <ItemRow item={top} isTop={true} onSkip={handleSkip} />
      {rest.map((item, i) => (
        <ItemRow key={i} item={item} isTop={false} onSkip={handleSkip} />
      ))}
    </section>
  );
}
