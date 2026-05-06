import { useState } from 'react';
import { setTTSVolume } from './Alerts';

export default function Header({ gameData, advice, connected }) {
  const [volume, setVolume] = useState(
    parseFloat(localStorage.getItem('tts_volume') ?? '1')
  );

  function handleVolume(e) {
    const v = parseFloat(e.target.value);
    setVolume(v);
    setTTSVolume(v);
  }

  const volIcon = volume === 0 ? '🔇' : volume < 0.5 ? '🔉' : '🔊';

  const volumeSlider = (
    <label className="vol-slider">
      <span className="vol-slider__icon">{volIcon}</span>
      <input
        type="range" min="0" max="1" step="0.05"
        value={volume}
        onChange={handleVolume}
        className="vol-slider__input"
      />
    </label>
  );

  if (!connected) {
    return (
      <div className="header header--offline">
        <span className="dot dot--red" />
        <span>Connecting to backend...</span>
        {volumeSlider}
      </div>
    );
  }

  if (!gameData) {
    return (
      <div className="header header--waiting">
        <span className="dot dot--yellow" />
        <span>Waiting for game to start...</span>
        {volumeSlider}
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
        {volumeSlider}
        <span className="header__time">{gameData.game_time}</span>
        <span className="header__phase" style={{ color: phaseColor }}>{phase}</span>
      </div>
    </div>
  );
}
