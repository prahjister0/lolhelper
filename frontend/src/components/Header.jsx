export default function Header({ gameData, advice, connected }) {
  if (!connected) {
    return (
      <div className="header header--offline">
        <span className="dot dot--red" />
        Connecting to backend...
      </div>
    );
  }

  if (!gameData) {
    return (
      <div className="header header--waiting">
        <span className="dot dot--yellow" />
        Waiting for game to start...
      </div>
    );
  }

  const phase = gameData.game_phase;
  const phaseColor = phase === 'early' ? '#4fc3f7' : phase === 'mid' ? '#ffb74d' : '#ef5350';

  return (
    <div className="header">
      <div className="header__left">
        <span className="dot dot--green" />
        <span className="header__champion">{advice?.champion || '—'}</span>
        <span className="header__role">{advice?.role || ''}</span>
      </div>
      <div className="header__right">
        <span className="header__time">{gameData.game_time}</span>
        <span className="header__phase" style={{ color: phaseColor }}>{phase}</span>
      </div>
    </div>
  );
}
