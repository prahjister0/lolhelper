import { useState, useEffect, useRef, useCallback } from 'react';

const API = 'http://localhost:8000';
const ROLES = ['TOP', 'JUNGLE', 'MIDDLE', 'BOTTOM', 'UTILITY'];
const TIERS = ['S', 'A', 'B', 'C', 'D'];
const POLL_INTERVAL = 5000;

export default function StrategyStudio() {
  const [tab, setTab] = useState('build');   // 'build' | 'coverage' | 'editor' | 'sources'

  return (
    <div className="strategy-studio">
      <div className="strategy-studio__header">
        <h2>Strategy Studio</h2>
        <p className="strategy-studio__sub">
          Build an offline AI strategy database. During gameplay, zero GPU is used.
        </p>
      </div>

      <div className="strategy-studio__tabs">
        {[
          { id: 'build',    label: '⚙ Build Pipeline' },
          { id: 'coverage', label: '📊 Coverage Map' },
          { id: 'editor',   label: '✏ Strategy Editor' },
          { id: 'sources',  label: '🔗 Custom Sources' },
        ].map(t => (
          <button
            key={t.id}
            className={`strategy-studio__tab${tab === t.id ? ' strategy-studio__tab--active' : ''}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="strategy-studio__body">
        {tab === 'build'    && <BuildPanel />}
        {tab === 'coverage' && <CoveragePanel onEditChampion={() => setTab('editor')} />}
        {tab === 'editor'   && <EditorPanel />}
        {tab === 'sources'  && <SourcesPanel />}
      </div>
    </div>
  );
}

// ── Build Panel ───────────────────────────────────────────────────────────────

function BuildPanel() {
  const [mode, setMode] = useState('tier');
  const [champion, setChampion] = useState('');
  const [selectedRoles, setSelectedRoles] = useState([]);
  const [selectedTiers, setSelectedTiers] = useState(['S']);
  const [patch, setPatch] = useState('');
  const [dryRun, setDryRun] = useState(false);
  const [status, setStatus] = useState(null);
  const [runs, setRuns] = useState([]);
  const [allChamps, setAllChamps] = useState([]);
  const pollRef = useRef(null);

  useEffect(() => {
    fetch(`${API}/champions`)
      .then(r => r.json())
      .then(data => setAllChamps((data.champions || []).map(c => c.champion_id || c.name).sort()))
      .catch(() => {});

    fetchStatus();
    fetchRuns();
    pollRef.current = setInterval(() => {
      fetchStatus();
      fetchRuns();
    }, POLL_INTERVAL);
    return () => clearInterval(pollRef.current);
  }, []);

  const fetchStatus = () =>
    fetch(`${API}/pipeline/status`).then(r => r.json()).then(setStatus).catch(() => {});

  const fetchRuns = () =>
    fetch(`${API}/pipeline/runs`).then(r => r.json()).then(setRuns).catch(() => {});

  const startPipeline = async () => {
    let value = '';
    if (mode === 'champion') value = champion;
    else if (mode === 'role') value = selectedRoles.join(',');
    else if (mode === 'tier') value = selectedTiers.join(',');

    const body = { mode, value, patch, dry_run: dryRun };
    const r = await fetch(`${API}/pipeline/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const result = await r.json();
    if (result.started) {
      setTimeout(fetchStatus, 1000);
    } else {
      alert(result.reason || 'Failed to start pipeline');
    }
  };

  const stopPipeline = () =>
    fetch(`${API}/pipeline/stop`, { method: 'POST' }).then(fetchStatus);

  const syncCommunity = () =>
    fetch(`${API}/pipeline/sync-community`, { method: 'POST' })
      .then(r => r.json())
      .then(res => alert(`Synced ${res.loaded} community strategies.`));

  const isRunning = status?.status === 'running';
  const run = status?.run;
  const progress = run?.progress_pct ?? 0;

  const toggleMulti = (value, list, setList) => {
    setList(prev => prev.includes(value) ? prev.filter(x => x !== value) : [...prev, value]);
  };

  return (
    <div className="build-panel">
      {/* Mode selector */}
      <div className="build-panel__modes">
        {[
          { id: 'champion', label: 'Single Champion' },
          { id: 'role',     label: 'By Role' },
          { id: 'tier',     label: 'By Tier' },
          { id: 'all',      label: 'All Champions' },
          { id: 'resume',   label: 'Resume' },
        ].map(m => (
          <button
            key={m.id}
            className={`build-panel__mode-btn${mode === m.id ? ' build-panel__mode-btn--active' : ''}`}
            onClick={() => setMode(m.id)}
          >
            {m.label}
          </button>
        ))}
      </div>

      {/* Mode-specific options */}
      <div className="build-panel__options">
        {mode === 'champion' && (
          <div className="build-panel__field">
            <label>Champion</label>
            <input
              list="champ-list"
              value={champion}
              onChange={e => setChampion(e.target.value)}
              placeholder="e.g. Jinx"
            />
            <datalist id="champ-list">
              {allChamps.map(c => <option key={c} value={c} />)}
            </datalist>
          </div>
        )}

        {mode === 'role' && (
          <div className="build-panel__field">
            <label>Roles</label>
            <div className="build-panel__chips">
              {ROLES.map(r => (
                <button
                  key={r}
                  className={`chip${selectedRoles.includes(r) ? ' chip--active' : ''}`}
                  onClick={() => toggleMulti(r, selectedRoles, setSelectedRoles)}
                >{r}</button>
              ))}
            </div>
          </div>
        )}

        {mode === 'tier' && (
          <div className="build-panel__field">
            <label>Tiers (from U.GG live tier list)</label>
            <div className="build-panel__chips">
              {TIERS.map(t => (
                <button
                  key={t}
                  className={`chip${selectedTiers.includes(t) ? ' chip--active' : ''}`}
                  onClick={() => toggleMulti(t, selectedTiers, setSelectedTiers)}
                >{t}-Tier</button>
              ))}
            </div>
          </div>
        )}

        {mode === 'all' && (
          <div className="build-panel__warning">
            ⚠ Building all 160+ champions takes 4-5 hours. Consider running overnight.
          </div>
        )}
      </div>

      {/* Common options */}
      <div className="build-panel__common">
        <div className="build-panel__field">
          <label>Patch (optional)</label>
          <input
            value={patch}
            onChange={e => setPatch(e.target.value)}
            placeholder="e.g. 16.9 (leave blank for current)"
            style={{ width: 180 }}
          />
        </div>
        <label className="build-panel__check">
          <input type="checkbox" checked={dryRun} onChange={e => setDryRun(e.target.checked)} />
          Dry run (scrape only, skip LLM + DB writes)
        </label>
      </div>

      {/* Action buttons */}
      <div className="build-panel__actions">
        <button
          className="btn btn--primary"
          onClick={startPipeline}
          disabled={isRunning}
        >
          {isRunning ? 'Running...' : '▶ Start Pipeline'}
        </button>
        {isRunning && (
          <button className="btn btn--danger" onClick={stopPipeline}>
            ■ Stop
          </button>
        )}
        <button className="btn" onClick={syncCommunity} disabled={isRunning}>
          ↓ Sync Community Strategies
        </button>
      </div>

      {/* Live progress */}
      {run && (
        <div className="build-panel__progress">
          <div className="build-panel__progress-bar">
            <div
              className="build-panel__progress-fill"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="build-panel__progress-text">
            {run.current_champion
              ? `Processing: ${run.current_champion} (${run.champions_processed}/${run.total_champions})`
              : run.status === 'complete'
                ? `Complete — ${run.champions_processed} champions processed`
                : `${run.champions_processed} / ${run.total_champions}`}
          </div>
          {(run.errors?.length > 0) && (
            <div className="build-panel__errors">
              {run.errors.length} errors — check terminal for details
            </div>
          )}
        </div>
      )}

      {/* Run history */}
      {runs.length > 0 && (
        <div className="build-panel__history">
          <h4>Recent Runs</h4>
          <table className="run-table">
            <thead>
              <tr><th>Selection</th><th>Patch</th><th>Status</th><th>Champions</th><th>Errors</th></tr>
            </thead>
            <tbody>
              {runs.map(r => (
                <tr key={r.id}>
                  <td>{r.selection_mode}: {r.selection_value}</td>
                  <td>{r.patch}</td>
                  <td className={`run-status run-status--${r.status}`}>{r.status}</td>
                  <td>{r.champions_processed}/{r.total_champions}</td>
                  <td>{r.error_count || 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// ── Coverage Panel ────────────────────────────────────────────────────────────

function CoveragePanel({ onEditChampion }) {
  const [coverage, setCoverage] = useState([]);
  const [filter, setFilter] = useState('');

  useEffect(() => {
    fetch(`${API}/pipeline/strategies/coverage`)
      .then(r => r.json())
      .then(data => setCoverage(data.champions || []))
      .catch(() => {});
  }, []);

  const filtered = coverage.filter(c =>
    !filter || c.name?.toLowerCase().includes(filter.toLowerCase())
  );

  const getCellClass = (champ, role) => {
    const r = champ.roles?.[role];
    if (!r) return 'coverage-cell--none';
    if (r.verified) return 'coverage-cell--verified';
    return 'coverage-cell--ai';
  };

  return (
    <div className="coverage-panel">
      <div className="coverage-panel__legend">
        <span className="coverage-cell coverage-cell--verified">■ Community-verified</span>
        <span className="coverage-cell coverage-cell--ai">■ AI-scraped</span>
        <span className="coverage-cell coverage-cell--none">■ No data</span>
      </div>
      <input
        className="coverage-panel__search"
        value={filter}
        onChange={e => setFilter(e.target.value)}
        placeholder="Search champions..."
      />
      <div className="coverage-grid">
        <div className="coverage-grid__header">
          <span>Champion</span>
          {ROLES.map(r => <span key={r}>{r.slice(0, 3)}</span>)}
        </div>
        {filtered.map(champ => (
          <div key={champ.id} className="coverage-grid__row">
            <span className="coverage-grid__name">{champ.name}</span>
            {ROLES.map(role => (
              <button
                key={role}
                className={`coverage-cell ${getCellClass(champ, role)}`}
                title={`${champ.name} ${role}`}
                onClick={() => onEditChampion(champ.id, role)}
              />
            ))}
          </div>
        ))}
      </div>
      {coverage.length === 0 && (
        <p className="coverage-panel__empty">
          No strategy data yet. Use the Build Pipeline tab to generate strategies.
        </p>
      )}
    </div>
  );
}

// ── Editor Panel ──────────────────────────────────────────────────────────────

function EditorPanel() {
  const [champion, setChampion] = useState('');
  const [role, setRole] = useState('BOTTOM');
  const [strategy, setStrategy] = useState(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');
  const [allChamps, setAllChamps] = useState([]);

  useEffect(() => {
    fetch(`${API}/champions`)
      .then(r => r.json())
      .then(data => setAllChamps((data.champions || []).map(c => c.champion_id || c.name).sort()))
      .catch(() => {});
  }, []);

  const load = () => {
    if (!champion) return;
    fetch(`${API}/pipeline/strategies/${encodeURIComponent(champion)}/${role}`)
      .then(r => r.json())
      .then(data => {
        if (data.found) setStrategy(data.strategy);
        else { setStrategy(null); setMsg('No strategy found for this champion/role.'); }
      })
      .catch(() => setMsg('Failed to load strategy.'));
  };

  const save = async () => {
    if (!strategy) return;
    setSaving(true);
    setMsg('');
    try {
      const r = await fetch(`${API}/pipeline/strategies/${strategy.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(strategy),
      });
      const result = await r.json();
      if (result.updated) setMsg('Saved!');
      else setMsg('Save failed.');
    } catch {
      setMsg('Save failed.');
    }
    setSaving(false);
  };

  const setField = (key, value) => setStrategy(prev => ({ ...prev, [key]: value }));

  const TEXT_FIELDS = [
    { key: 'playstyle_summary', label: 'Playstyle Summary' },
    { key: 'early_game_plan',   label: 'Early Game Plan' },
    { key: 'mid_game_plan',     label: 'Mid Game Plan' },
    { key: 'late_game_plan',    label: 'Late Game Plan' },
    { key: 'win_condition',     label: 'Win Condition' },
    { key: 'ability_priority',  label: 'Ability Priority (e.g. R > Q > E > W)' },
    { key: 'avoid_tips',        label: 'Avoid Tips' },
    { key: 'keystone_note',     label: 'Keystone Note' },
  ];

  return (
    <div className="editor-panel">
      <div className="editor-panel__search">
        <input
          list="editor-champ-list"
          value={champion}
          onChange={e => setChampion(e.target.value)}
          placeholder="Champion name..."
        />
        <datalist id="editor-champ-list">
          {allChamps.map(c => <option key={c} value={c} />)}
        </datalist>
        <select value={role} onChange={e => setRole(e.target.value)}>
          {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
        </select>
        <button className="btn btn--primary" onClick={load}>Load</button>
      </div>

      {strategy && (
        <div className="editor-panel__form">
          <div className="editor-panel__meta">
            Source: <strong>{strategy.source}</strong> |
            Confidence: <strong>{(strategy.confidence_score * 100).toFixed(0)}%</strong> |
            <label className="editor-panel__verified">
              <input
                type="checkbox"
                checked={strategy.community_verified || false}
                onChange={e => setField('community_verified', e.target.checked)}
              />
              Mark as community-verified
            </label>
          </div>

          {TEXT_FIELDS.map(({ key, label }) => (
            <div key={key} className="editor-panel__field">
              <label>{label}</label>
              <textarea
                value={strategy[key] || ''}
                onChange={e => setField(key, e.target.value)}
                rows={2}
              />
            </div>
          ))}

          <div className="editor-panel__actions">
            <button className="btn btn--primary" onClick={save} disabled={saving}>
              {saving ? 'Saving...' : '💾 Save'}
            </button>
            {msg && <span className="editor-panel__msg">{msg}</span>}
          </div>
        </div>
      )}

      {!strategy && msg && <p className="editor-panel__empty">{msg}</p>}
      {!strategy && !msg && (
        <p className="editor-panel__empty">Select a champion and role above to load its strategy.</p>
      )}
    </div>
  );
}

// ── Sources Panel ─────────────────────────────────────────────────────────────

function SourcesPanel() {
  const [sources, setSources] = useState([]);
  const [newName, setNewName] = useState('');
  const [newUrl, setNewUrl] = useState('');
  const [newType, setNewType] = useState('prose');

  const load = () =>
    fetch(`${API}/pipeline/sources`).then(r => r.json()).then(setSources).catch(() => {});

  useEffect(() => { load(); }, []);

  const add = async () => {
    if (!newName || !newUrl) return;
    await fetch(`${API}/pipeline/sources`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: newName, url_template: newUrl, source_type: newType }),
    });
    setNewName(''); setNewUrl('');
    load();
  };

  const toggle = async (id, enabled) => {
    await fetch(`${API}/pipeline/sources/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
    load();
  };

  const del = async (id) => {
    if (!confirm('Delete this source?')) return;
    await fetch(`${API}/pipeline/sources/${id}`, { method: 'DELETE' });
    load();
  };

  return (
    <div className="sources-panel">
      <p className="sources-panel__info">
        Add custom scrape sources using a URL template with <code>{'{champion}'}</code> placeholder.
        Prose sources are processed by the local LLM. Structured JSON sources are parsed directly.
      </p>

      {/* Existing sources */}
      {sources.length > 0 ? (
        <table className="sources-table">
          <thead>
            <tr><th>Name</th><th>URL Template</th><th>Type</th><th>Enabled</th><th></th></tr>
          </thead>
          <tbody>
            {sources.map(s => (
              <tr key={s.id}>
                <td>{s.name}</td>
                <td className="sources-table__url">{s.url_template}</td>
                <td>{s.source_type}</td>
                <td>
                  <input
                    type="checkbox"
                    checked={s.enabled}
                    onChange={e => toggle(s.id, e.target.checked)}
                  />
                </td>
                <td>
                  <button className="btn btn--danger btn--sm" onClick={() => del(s.id)}>✕</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="sources-panel__empty">No custom sources added yet.</p>
      )}

      {/* Add new source */}
      <div className="sources-panel__add">
        <h4>Add Source</h4>
        <div className="sources-panel__row">
          <input
            value={newName}
            onChange={e => setNewName(e.target.value)}
            placeholder="Name (e.g. ProBuilds)"
          />
          <input
            value={newUrl}
            onChange={e => setNewUrl(e.target.value)}
            placeholder="https://example.com/{champion}/build"
            style={{ flex: 2 }}
          />
          <select value={newType} onChange={e => setNewType(e.target.value)}>
            <option value="prose">Prose (LLM)</option>
            <option value="structured_json">Structured JSON</option>
          </select>
          <button className="btn btn--primary" onClick={add}>Add</button>
        </div>
      </div>
    </div>
  );
}
