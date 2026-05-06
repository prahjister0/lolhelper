export default function Enemies({ gameData }) {
  const enemies = gameData?.enemies ?? [];
  if (!enemies.length) return null;

  return (
    <section className="panel">
      <div className="panel__title">ENEMIES</div>
      <div className="enemies">
        <div className="enemies__header">
          <span>Champion</span>
          <span>Lv</span>
          <span>KDA</span>
        </div>
        {enemies.map((e, i) => {
          // enemies from gameData.summary are just names — richer data comes via full gamestate
          // For now show name + placeholder until we enrich the summary payload
          const name = typeof e === 'string' ? e : e.champion;
          const level = e.level ?? '—';
          const kda   = e.kda   ?? '—';

          return (
            <div key={i} className="enemy-row">
              <span className="enemy-row__name">{name}</span>
              <span className="enemy-row__level">{level}</span>
              <span className="enemy-row__kda">{kda}</span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
