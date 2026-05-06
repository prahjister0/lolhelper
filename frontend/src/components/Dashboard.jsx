import { useState, useEffect, useCallback } from 'react';

const API = 'http://localhost:8000';

function useFetch(url, deps = []) {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  const load = useCallback(() => {
    setLoading(true);
    fetch(url)
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false); })
      .catch(e => { setError(e.message); setLoading(false); });
  }, [url]);

  useEffect(() => { load(); }, [load, ...deps]);

  return { data, loading, error, reload: load };
}

// ── Main Dashboard ────────────────────────────────────────────────────────────

export default function Dashboard({ onUnskip, permanentSkips }) {
  const { data: summary, loading: sumLoading, reload: reloadSum } =
    useFetch(`${API}/analytics/summary`);
  const { data: sessions, loading: sessLoading, reload: reloadSess } =
    useFetch(`${API}/analytics/sessions?limit=10`);
  const { data: dbStats, loading: dbLoading, reload: reloadDb } =
    useFetch(`${API}/admin/db/stats`);
  const { data: skippedItems, reload: reloadSkipped } =
    useFetch(`${API}/advisor/skipped-items`);

  const reload = () => { reloadSum(); reloadSess(); reloadDb(); reloadSkipped(); };

  const handleUnskip = (itemId) => {
    onUnskip?.(itemId);
    setTimeout(() => reloadSkipped(), 350);
  };

  return (
    <div className="dashboard">
      <SummaryPanel summary={summary} loading={sumLoading} />
      <RecentGamesPanel sessions={sessions} loading={sessLoading} />
      <DbPanel stats={dbStats} loading={dbLoading} onAction={reload} />
      {skippedItems?.length > 0 && (
        <SkippedItemsPanel items={skippedItems} onUnskip={handleUnskip} />
      )}
    </div>
  );
}

// ── Summary stats ─────────────────────────────────────────────────────────────

function SummaryPanel({ summary, loading }) {
  if (loading) return <DashPanel title="History"><Spinner /></DashPanel>;

  const noData = !summary || summary.total_games === 0;

  return (
    <DashPanel title="History">
      {noData ? (
        <p className="dash-empty">No games recorded yet — play a game to start building your history.</p>
      ) : (
        <>
          <div className="dash-stats">
            <StatCard label="Games" value={summary.total_games} />
            <StatCard label="Avg KDA"
              value={`${summary.avg_kills}/${summary.avg_deaths}/${summary.avg_assists}`}
              mono />
            <StatCard label="Hours played"
              value={summary.total_minutes >= 60
                ? `${(summary.total_minutes / 60).toFixed(1)}h`
                : `${summary.total_minutes}m`} />
          </div>
          {summary.most_played && (
            <div className="dash-most-played">
              Most played: <span className="dash-most-played__name">{summary.most_played}</span>
              <span className="dash-most-played__count"> ({summary.most_played_games} games)</span>
            </div>
          )}
        </>
      )}
    </DashPanel>
  );
}

function StatCard({ label, value, mono }) {
  return (
    <div className="dash-stat">
      <span className="dash-stat__label">{label}</span>
      <span className={`dash-stat__value${mono ? ' dash-stat__value--mono' : ''}`}>{value}</span>
    </div>
  );
}

// ── Recent games ──────────────────────────────────────────────────────────────

function RecentGamesPanel({ sessions, loading }) {
  if (loading) return <DashPanel title="Recent Games"><Spinner /></DashPanel>;

  const noData = !sessions || sessions.length === 0;

  return (
    <DashPanel title="Recent Games">
      {noData ? (
        <p className="dash-empty">No games recorded yet.</p>
      ) : (
        <div className="dash-games">
          <div className="dash-games__header">
            <span className="dash-games__col dash-games__col--champ">Champion</span>
            <span className="dash-games__col dash-games__col--outcome">Result</span>
            <span className="dash-games__col dash-games__col--kda">KDA</span>
            <span className="dash-games__col dash-games__col--dur">Duration</span>
            <span className="dash-games__col dash-games__col--date">Date</span>
            <span className="dash-games__col dash-games__col--chev" />
          </div>
          {sessions.map(s => <GameRow key={s.id} session={s} />)}
        </div>
      )}
    </DashPanel>
  );
}

function GameRow({ session: s }) {
  const [expanded, setExpanded]         = useState(false);
  const [detail, setDetail]             = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const kda  = s.kills != null ? `${s.kills}/${s.deaths}/${s.assists}` : '—/—/—';
  const dur  = s.duration_min != null ? `${s.duration_min}m` : '—';
  const date = s.date
    ? new Date(s.date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
    : '—';

  function toggle() {
    const next = !expanded;
    setExpanded(next);
    if (next && !detail && !detailLoading) {
      setDetailLoading(true);
      fetch(`${API}/analytics/sessions/${s.id}/detail`)
        .then(r => r.json())
        .then(d => { setDetail(d); setDetailLoading(false); })
        .catch(() => setDetailLoading(false));
    }
  }

  const outcomeCls =
    s.outcome === 'WIN'  ? 'game-row__outcome--win'  :
    s.outcome === 'LOSS' ? 'game-row__outcome--loss' :
                           'game-row__outcome--unknown';

  return (
    <div className="game-row">
      <button className="game-row__main" onClick={toggle}>
        <span className="game-row__champ">{s.champion || '?'}</span>
        <span className={`game-row__outcome ${s.outcome ? outcomeCls : 'game-row__outcome--hidden'}`}>
          {s.outcome || ''}
        </span>
        <span className="game-row__kda">{kda}</span>
        <span className="game-row__dur">{dur}</span>
        <span className="game-row__date">{date}</span>
        <span className="game-row__chevron">{expanded ? '▲' : '▼'}</span>
      </button>

      {expanded && (
        <div className="game-row__detail">
          {/* Pills: role, level, gold, snapshot count */}
          <div className="game-row__detail-pills">
            {s.role && <span className="game-row__pill">{s.role}</span>}
            {s.final_level != null && (
              <span className="game-row__pill">Lv {s.final_level}</span>
            )}
            {s.final_gold != null && (
              <span className="game-row__pill">
                ◈ {Math.round(s.final_gold).toLocaleString()}g
              </span>
            )}
            <span
              className="game-row__pill game-row__pill--snap"
              title="A snapshot is a recording taken every 60 seconds capturing your KDA, gold, items, and HP at that moment in the game."
            >
              {s.snapshots ?? 0} snapshot{s.snapshots !== 1 ? 's' : ''}
            </span>
          </div>

          {/* Allies */}
          {s.allies?.length > 0 && (
            <div className="game-row__player-line">
              <span className="game-row__player-label">Allies</span>
              <span className="game-row__player-names">{s.allies.join(', ')}</span>
            </div>
          )}

          {/* Enemies */}
          {s.enemies?.length > 0 && (
            <div className="game-row__player-line">
              <span className="game-row__player-label">Enemies</span>
              <span className="game-row__player-names">{s.enemies.join(', ')}</span>
            </div>
          )}

          {/* Final items with icons (loaded lazily from detail endpoint) */}
          <div className="game-row__items">
            {detailLoading && (
              <span className="game-row__items-hint">Loading items…</span>
            )}
            {!detailLoading && detail?.final_items?.length > 0 && (
              detail.final_items.map((item, i) => (
                <img
                  key={i}
                  className="game-row__item-icon"
                  src={item.image}
                  alt={item.name}
                  title={item.name}
                />
              ))
            )}
            {!detailLoading && detail && (detail.final_items ?? []).length === 0 && (
              <span className="game-row__items-hint">No items recorded</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ── DB management ─────────────────────────────────────────────────────────────

function DbPanel({ stats, loading, onAction }) {
  const [busy, setBusy]               = useState(false);
  const [message, setMessage]         = useState(null);
  const [confirmWipe, setConfirmWipe] = useState(false);
  const [confirmNuke, setConfirmNuke] = useState(false);

  function flash(msg, isError = false) {
    setMessage({ text: msg, error: isError });
    setTimeout(() => setMessage(null), 5000);
  }

  async function handleBackup() {
    setBusy(true);
    try {
      const r = await fetch(`${API}/admin/db/backup`, { method: 'POST' });
      const d = await r.json();
      if (d.ok) flash(`✓ Backup saved: ${d.file}`);
      else flash('Backup failed', true);
      onAction();
    } catch {
      flash('Backup failed — backend unreachable', true);
    } finally {
      setBusy(false);
    }
  }

  async function handleWipe() {
    setBusy(true);
    setConfirmWipe(false);
    try {
      const r = await fetch(`${API}/admin/db/wipe-history`, { method: 'POST' });
      const d = await r.json();
      if (d.ok) flash(`✓ Wiped ${d.sessions_deleted} sessions, ${d.snapshots_deleted} snapshots`);
      else flash('Wipe failed', true);
      onAction();
    } catch {
      flash('Wipe failed — backend unreachable', true);
    } finally {
      setBusy(false);
    }
  }

  async function handleRestore(filename) {
    setBusy(true);
    try {
      const r = await fetch(`${API}/admin/db/restore?filename=${encodeURIComponent(filename)}`, { method: 'POST' });
      const d = await r.json();
      if (d.ok) flash(`✓ Restored from ${filename}`);
      else flash('Restore failed', true);
      onAction();
    } catch {
      flash('Restore failed — backend unreachable', true);
    } finally {
      setBusy(false);
    }
  }

  async function handleNuke() {
    setBusy(true);
    setConfirmNuke(false);
    try {
      const r = await fetch(`${API}/admin/db/nuke`, { method: 'POST' });
      const d = await r.json();
      if (d.ok) flash(`✓ Nuked — ${d.sessions_deleted} sessions, ${d.skips_cleared} skipped items cleared`);
      else flash('Nuke failed', true);
      onAction();
    } catch {
      flash('Nuke failed — backend unreachable', true);
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteBackup(filename) {
    setBusy(true);
    try {
      const r = await fetch(`${API}/admin/db/backups/${encodeURIComponent(filename)}`, { method: 'DELETE' });
      const d = await r.json();
      if (d.ok) flash(`✓ Deleted ${filename}`);
      else flash('Delete failed', true);
      onAction();
    } catch {
      flash('Delete failed — backend unreachable', true);
    } finally {
      setBusy(false);
    }
  }

  const sizeMb      = stats ? (stats.db_size_bytes / 1_048_576).toFixed(2) : '—';
  const backupCount = stats?.backups?.length ?? 0;

  return (
    <DashPanel title="Data">
      {loading ? <Spinner /> : (
        <>
          {/* DB info */}
          <div className="db-meta">
            <span className="db-meta__item">
              <span className="db-meta__label">Sessions</span>
              <span className="db-meta__value">{stats?.sessions ?? '—'}</span>
            </span>
            <span className="db-meta__item">
              <span className="db-meta__label">Snapshots</span>
              <span className="db-meta__value">{stats?.snapshots ?? '—'}</span>
            </span>
            <span className="db-meta__item">
              <span className="db-meta__label">DB size</span>
              <span className="db-meta__value">{sizeMb} MB</span>
            </span>
          </div>

          {/* Backup location */}
          <div className="db-location">
            <span className="db-location__label">Backups folder</span>
            <span className="db-location__path">{stats?.backup_dir ?? 'data/backups'}</span>
          </div>

          {/* Primary actions */}
          <div className="db-actions">
            <button className="db-btn db-btn--backup" onClick={handleBackup} disabled={busy}>
              {busy ? 'Working…' : `Backup now${backupCount > 0 ? ` (${backupCount} saved)` : ''}`}
            </button>
            {!confirmWipe ? (
              <button className="db-btn db-btn--wipe" onClick={() => setConfirmWipe(true)} disabled={busy}>
                Wipe history
              </button>
            ) : (
              <div className="db-confirm">
                <span className="db-confirm__text">Delete all game history?</span>
                <button className="db-btn db-btn--danger" onClick={handleWipe} disabled={busy}>Yes, wipe</button>
                <button className="db-btn db-btn--cancel" onClick={() => setConfirmWipe(false)}>Cancel</button>
              </div>
            )}
            {!confirmNuke ? (
              <button className="db-btn db-btn--nuke" onClick={() => setConfirmNuke(true)} disabled={busy}>
                Nuke DB
              </button>
            ) : (
              <div className="db-confirm">
                <span className="db-confirm__text">Wipe history + skipped items?</span>
                <button className="db-btn db-btn--danger" onClick={handleNuke} disabled={busy}>Yes, nuke</button>
                <button className="db-btn db-btn--cancel" onClick={() => setConfirmNuke(false)}>Cancel</button>
              </div>
            )}
          </div>

          {/* Flash message */}
          {message && (
            <div className={`db-flash${message.error ? ' db-flash--error' : ''}`}>
              {message.text}
            </div>
          )}

          {/* Backups list */}
          {backupCount > 0 && (
            <div className="db-backups">
              <div className="db-backups__label">Saved backups</div>
              {stats.backups.map(b => (
                <BackupRow
                  key={b.name}
                  backup={b}
                  disabled={busy}
                  onRestore={handleRestore}
                  onDelete={handleDeleteBackup}
                />
              ))}
            </div>
          )}
        </>
      )}
    </DashPanel>
  );
}

// ── Skipped Items ─────────────────────────────────────────────────────────────

function SkippedItemsPanel({ items, onUnskip }) {
  return (
    <DashPanel title="Skipped Items">
      {items.map(item => (
        <div key={item.item_id} className="skipped-item-row">
          <span className="skipped-item-row__name">{item.name || `Item ${item.item_id}`}</span>
          <button
            className="db-row-btn db-row-btn--restore"
            onClick={() => onUnskip(item.item_id)}
            title="Restore this item to recommendations"
          >
            Restore
          </button>
        </div>
      ))}
    </DashPanel>
  );
}

function BackupRow({ backup: b, disabled, onRestore, onDelete }) {
  const [confirm, setConfirm] = useState(null); // null | 'restore' | 'delete'

  // Parse a human date from the filename: lol_advisor_20260430_215522.db → "Apr 30 21:55"
  function parseDate(name) {
    const m = name.match(/(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})/);
    if (!m) return null;
    const d = new Date(`${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:00`);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
      + ' ' + d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
  }

  const dateStr = parseDate(b.name);
  const sizeMb  = (b.size_bytes / 1_048_576).toFixed(1);

  if (confirm === 'restore') {
    return (
      <div className="db-backup-row db-backup-row--confirm">
        <span className="db-backup-row__confirm-text">
          Replace current DB with this backup?
        </span>
        <button className="db-row-btn db-row-btn--danger"
          onClick={() => { setConfirm(null); onRestore(b.name); }} disabled={disabled}>
          Yes, restore
        </button>
        <button className="db-row-btn db-row-btn--cancel"
          onClick={() => setConfirm(null)}>
          Cancel
        </button>
      </div>
    );
  }

  if (confirm === 'delete') {
    return (
      <div className="db-backup-row db-backup-row--confirm">
        <span className="db-backup-row__confirm-text">
          Permanently delete this backup?
        </span>
        <button className="db-row-btn db-row-btn--danger"
          onClick={() => { setConfirm(null); onDelete(b.name); }} disabled={disabled}>
          Yes, delete
        </button>
        <button className="db-row-btn db-row-btn--cancel"
          onClick={() => setConfirm(null)}>
          Cancel
        </button>
      </div>
    );
  }

  return (
    <div className="db-backup-row">
      <div className="db-backup-row__info">
        <span className="db-backup-row__date">{dateStr ?? b.name}</span>
        <span className="db-backup-row__size">{sizeMb} MB</span>
      </div>
      <div className="db-backup-row__actions">
        <button className="db-row-btn db-row-btn--restore"
          onClick={() => setConfirm('restore')} disabled={disabled}
          title="Restore this backup — replaces current database">
          Restore
        </button>
        <button className="db-row-btn db-row-btn--delete"
          onClick={() => setConfirm('delete')} disabled={disabled}
          title="Permanently delete this backup file">
          Delete
        </button>
      </div>
    </div>
  );
}

// ── Shared primitives ─────────────────────────────────────────────────────────

function DashPanel({ title, children }) {
  return (
    <div className="dash-panel">
      <div className="dash-panel__title">{title}</div>
      {children}
    </div>
  );
}

function Spinner() {
  return <div className="dash-spinner">Loading…</div>;
}
