import { useState, useEffect, useRef } from 'react';

const ICONS = {
  warning: '⚠',
  info:    '●',
  good:    '▲',
};

const COLORS = {
  warning: '#ef5350',
  info:    '#4fc3f7',
  good:    '#66bb6a',
};

const SEVERITY_ORDER = { warning: 0, good: 1, info: 2 };

// ── Neural TTS audio queue ────────────────────────────────────────────────────
// Fetches MP3 from the backend (/tts) which uses Microsoft Edge neural voices.
// Falls back to Web Speech API if the backend is unreachable or offline.

const API = 'http://localhost:8000';

// Module-level queue so it survives re-renders
const _queue   = [];
let _playing   = false;
let _backendOk = true;    // flips false after first backend failure, resets on success
let _volume    = parseFloat(localStorage.getItem('tts_volume') ?? '1');

export function setTTSVolume(v) {
  _volume = v;
  localStorage.setItem('tts_volume', v);
}

async function _playNext() {
  if (_queue.length === 0) { _playing = false; return; }
  _playing = true;
  const text = _queue.shift();

  if (_backendOk) {
    try {
      const url = `${API}/tts?text=${encodeURIComponent(text)}`;
      const res = await fetch(url);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const objUrl = URL.createObjectURL(blob);
      const audio  = new Audio(objUrl);
      audio.volume = _volume;
      await new Promise((resolve) => {
        audio.onended = () => { URL.revokeObjectURL(objUrl); resolve(); };
        audio.onerror = () => { URL.revokeObjectURL(objUrl); resolve(); };
        audio.play().catch(resolve);
      });
      _backendOk = true;
      _playNext();
      return;
    } catch {
      _backendOk = false;   // mark backend as down, use fallback for this session
    }
  }

  // ── Web Speech API fallback ───────────────────────────────────────────────
  if (!window.speechSynthesis) { _playNext(); return; }

  const clean = _preprocessForFallback(text);
  const utt   = new SpeechSynthesisUtterance(clean);

  // Pick the best available English voice
  const voices  = window.speechSynthesis.getVoices();
  const PREFER  = [
    'Microsoft Aria Online (Natural)',
    'Microsoft Guy Online (Natural)',
    'Microsoft Zira Online (Natural)',
    'Microsoft David Online (Natural)',
    'Google US English',
    'Microsoft Aria',
    'Microsoft Zira',
    'Microsoft David',
  ];
  for (const name of PREFER) {
    const v = voices.find(v => v.name.includes(name) && v.lang.startsWith('en'));
    if (v) { utt.voice = v; break; }
  }
  if (!utt.voice) {
    utt.voice = voices.find(v => v.lang.startsWith('en-')) || null;
  }

  utt.rate   = 1.05;
  utt.pitch  = 1.0;
  utt.volume = _volume;

  utt.onend   = _playNext;
  utt.onerror = _playNext;
  window.speechSynthesis.cancel();   // clear any stuck queue
  window.speechSynthesis.speak(utt);
}

function _preprocessForFallback(text) {
  // Minimal cleanup for Web Speech API (neural backend does its own preprocessing)
  return text
    .replace(/—/g, ', ')
    .replace(/(\d+)\/(\d+)\/(\d+)/g, '$1 $2 $3')
    .replace(/(\d+)\/(\d+)/g, '$1 to $2')
    .replace(/(\d+)g\b/g, '$1 gold')
    .replace(/%/g, ' percent')
    .replace(/[▲●⚠⚔✓✕#]/g, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

function enqueue(text) {
  // Don't pile up duplicate messages while one is still waiting to play
  if (!_queue.includes(text)) {
    _queue.push(text);
  }
  if (!_playing) _playNext();
}

function dequeue(text) {
  // Remove a specific message from the pending queue (called when alert clears)
  const idx = _queue.indexOf(text);
  if (idx !== -1) _queue.splice(idx, 1);
}

// ── Component ─────────────────────────────────────────────────────────────────

export default function Alerts({ advice }) {
  const alerts     = advice?.alerts ?? [];
  const abilityTip = advice?.ability_tip;

  const allItems = [
    ...alerts,
    ...(abilityTip
      ? [{ severity: 'info', message: `${abilityTip.ability}: ${abilityTip.reason}` }]
      : []),
  ];

  // Track which messages have been spoken — reset when they disappear
  const spokenRef = useRef(new Set());

  const msgKey = allItems.map(a => a.message).join('|');

  useEffect(() => {
    if (!allItems.length) return;

    const newItems = allItems.filter(a => !spokenRef.current.has(a.message));
    if (!newItems.length) return;

    newItems.forEach(a => spokenRef.current.add(a.message));

    // Warnings first, then good, then info
    const sorted = [...newItems].sort(
      (a, b) => (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9)
    );

    sorted.forEach(a => enqueue(a.message));
  }, [msgKey]);

  // Remove spoken messages that are no longer present —
  // also evict them from the pending TTS queue so stale alerts
  // (e.g. "Low HP" after you've healed) don't play after you're fine.
  useEffect(() => {
    const current = new Set(allItems.map(a => a.message));
    for (const msg of spokenRef.current) {
      if (!current.has(msg)) {
        spokenRef.current.delete(msg);
        dequeue(msg);   // cancel any pending TTS for this alert
      }
    }
  }, [msgKey]);

  if (!allItems.length) return null;

  return (
    <section className="panel">
      <div className="panel__title">ALERTS</div>
      <div className="alerts">
        {allItems.map((a, i) => (
          <AlertRow key={i} severity={a.severity} message={a.message} />
        ))}
      </div>
    </section>
  );
}

function AlertRow({ severity, message }) {
  const color = COLORS[severity] ?? '#aaa';
  const icon  = ICONS[severity]  ?? '•';
  const [fresh, setFresh] = useState(true);
  const timer = useRef(null);

  useEffect(() => {
    setFresh(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setFresh(false), 4000);
    return () => clearTimeout(timer.current);
  }, [message]);

  return (
    <div className={`alert-row ${fresh ? 'alert-row--fresh' : ''}`} style={{ borderLeftColor: color }}>
      <span className="alert-row__icon" style={{ color }}>{icon}</span>
      <span className="alert-row__msg">{message}</span>
    </div>
  );
}
