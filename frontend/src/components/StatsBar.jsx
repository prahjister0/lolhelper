export default function StatsBar({ gameData, advice }) {
  if (!gameData) return null;

  const hp = gameData.hp_percent ?? 100;
  const hpColor = hp > 60 ? '#66bb6a' : hp > 30 ? '#ffb74d' : '#ef5350';

  // Pull stats from the latest advice's raw items if available
  // gameData.summary carries: level, gold, hp_percent, items_owned
  return (
    <div className="stats-bar">
      <StatPill label="LV"  value={gameData.level} />
      <StatPill label="G"   value={`${Math.floor(gameData.gold).toLocaleString()}`} color="#ffd54f" />
      <StatPill label="HP"  value={`${hp.toFixed(0)}%`} color={hpColor} />
      <StatPill label="KDA" value={gameData.kda || '—'} />
    </div>
  );
}

function StatPill({ label, value, color }) {
  return (
    <div className="stat-pill">
      <span className="stat-pill__label">{label}</span>
      <span className="stat-pill__value" style={color ? { color } : {}}>{value}</span>
    </div>
  );
}
