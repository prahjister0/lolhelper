import { useState, useEffect, useRef } from 'react';
import useChampions from '../hooks/useChampions';

const ROLES = [
  { id: 'TOP',     label: 'Top' },
  { id: 'JUNGLE',  label: 'Jungle' },
  { id: 'MIDDLE',  label: 'Mid' },
  { id: 'BOTTOM',  label: 'Bot' },
  { id: 'UTILITY', label: 'Support' },
];

const SECTION_LABELS = {
  starter:     'Starter',
  core:        'Core Build',
  boots:       'Boots',
  situational: 'Situational',
};

const TIER_COLORS = { S: '#f0b232', A: '#4fc3f7', B: '#81c784', C: '#b0bec5' };

const SHARD_COLORS = {
  'Adaptive Force': '#e8a838',
  'Attack Speed':   '#4fc3f7',
  'Ability Haste':  '#b39ddb',
  'Health':         '#81c784',
  'Armor':          '#fff176',
  'Magic Resist':   '#80deea',
  'Tenacity':       '#ce93d8',
};

const DDR_STAT = 'https://ddragon.leagueoflegends.com/cdn/img/perk-images/StatMods/';
const SHARD_ICONS = {
  'Adaptive Force': DDR_STAT + 'StatModsAdaptiveForceIcon.png',
  'Attack Speed':   DDR_STAT + 'StatModsAttackSpeedIcon.png',
  'Ability Haste':  DDR_STAT + 'StatModsCDRScalingIcon.png',
  'Armor':          DDR_STAT + 'StatModsArmorIcon.png',
  'Magic Resist':   DDR_STAT + 'StatModsMagicResIcon.MagicResIcon.png',
  'Health':         DDR_STAT + 'StatModsHealthScalingIcon.png',
  'Tenacity':       DDR_STAT + 'StatModsTenacityIcon.png',
};

export default function BuildLookup() {
  // ── State ──────────────────────────────────────────────────────────────────
  const [open, setOpen]               = useState(false);
  const [mode, setMode]               = useState('search');

  const [query, setQuery]             = useState('');
  const [showDrop, setShowDrop]       = useState(false);

  const [browseRole, setBrowseRole]   = useState(null);
  const [tierList, setTierList]       = useState([]);
  const [tierLoading, setTierLoading] = useState(false);

  const [selected, setSelected]       = useState(null);
  const [role, setRole]               = useState('AUTO');
  const [build, setBuild]             = useState(null);
  const [buildLoading, setBuildLoading] = useState(false);

  const inputRef = useRef(null);
  const { champions } = useChampions();

  const filtered = query.length < 1 ? [] : champions
    .filter(c => c.name.toLowerCase().includes(query.toLowerCase()))
    .slice(0, 8);

  // Fetch tier list
  useEffect(() => {
    if (!browseRole) return;
    setTierLoading(true);
    setTierList([]);
    fetch(`http://localhost:8000/tier/${browseRole}`)
      .then(r => r.json())
      .then(data => { setTierList(data); setTierLoading(false); })
      .catch(() => setTierLoading(false));
  }, [browseRole]);

  // Fetch build
  useEffect(() => {
    if (!selected) return;
    setBuildLoading(true);
    setBuild(null);
    fetch(`http://localhost:8000/build/${selected.id}?role=${role}`)
      .then(r => r.json())
      .then(data => { setBuild(data); setBuildLoading(false); })
      .catch(() => setBuildLoading(false));
  }, [selected, role]);

  // ── Handlers ───────────────────────────────────────────────────────────────
  function handleQueryChange(e) {
    setQuery(e.target.value);
    setSelected(null);
    setBuild(null);
    setShowDrop(true);
  }

  function pickChampion(champ, fromRole) {
    setSelected(champ);
    setQuery(champ.name);
    setShowDrop(false);
    setRole(fromRole || 'AUTO');
  }

  function switchMode(m) {
    setMode(m);
    setSelected(null);
    setBuild(null);
    setQuery('');
    setShowDrop(false);
    if (m === 'search') setTimeout(() => inputRef.current?.focus(), 50);
  }

  function handleOpen() {
    setOpen(true);
    setTimeout(() => inputRef.current?.focus(), 50);
  }

  function handleClose() {
    setOpen(false);
    setQuery('');
    setSelected(null);
    setBuild(null);
    setShowDrop(false);
    setBrowseRole(null);
    setTierList([]);
  }

  if (!open) {
    return <button className="lookup-open-btn" onClick={handleOpen}>Browse Builds</button>;
  }

  return (
    <div className="lookup">
      {/* Header */}
      <div className="lookup__header">
        <span className="lookup__title">Build Lookup</span>
        <button className="lookup__close" onClick={handleClose}>✕</button>
      </div>

      {/* Mode tabs */}
      <div className="lookup__tabs">
        <button className={`lookup__tab${mode === 'search' ? ' lookup__tab--active' : ''}`} onClick={() => switchMode('search')}>Search</button>
        <button className={`lookup__tab${mode === 'lane'   ? ' lookup__tab--active' : ''}`} onClick={() => switchMode('lane')}>By Lane</button>
      </div>

      {/* ── Search mode ──────────────────────────────────────────────────── */}
      {mode === 'search' && (
        <>
          <div className="lookup__search-wrap">
            <input
              ref={inputRef}
              className="lookup__search"
              placeholder="Search champion..."
              value={query}
              onChange={handleQueryChange}
              onFocus={() => { if (query && !selected) setShowDrop(true); }}
              onBlur={() => setTimeout(() => setShowDrop(false), 150)}
              autoComplete="off"
            />
            {showDrop && filtered.length > 0 && (
              <div className="lookup__dropdown">
                {filtered.map(c => (
                  <button key={c.id} className="lookup__dropdown-item" onMouseDown={() => pickChampion(c, null)}>
                    <img src={c.image} alt={c.name} className="lookup__champ-img" onError={e => { e.target.style.display='none'; }} />
                    <span className="lookup__champ-name">{c.name}</span>
                    <span className="lookup__champ-tags">{(c.tags||[]).join(' · ')}</span>
                  </button>
                ))}
              </div>
            )}
          </div>
          {selected && (
            <div className="lookup__roles">
              {ROLES.map(r => (
                <button key={r.id} className={`lookup__role-btn${role===r.id?' lookup__role-btn--active':''}`} onClick={() => setRole(r.id)}>{r.label}</button>
              ))}
            </div>
          )}
        </>
      )}

      {/* ── Lane browse mode ─────────────────────────────────────────────── */}
      {mode === 'lane' && (
        <>
          <div className="lookup__roles" style={{padding:'10px 12px 0'}}>
            {ROLES.map(r => (
              <button key={r.id} className={`lookup__role-btn${browseRole===r.id?' lookup__role-btn--active':''}`}
                onClick={() => { setBrowseRole(r.id); setSelected(null); setBuild(null); }}>{r.label}</button>
            ))}
          </div>
          {tierLoading && <div className="lookup__loading">Loading tier list...</div>}
          {!tierLoading && tierList.length > 0 && !selected && (
            <div className="lookup__tierlist">
              {tierList.map(champ => (
                <button key={champ.id} className="lookup__tier-row" onClick={() => pickChampion(champ, browseRole)}>
                  <span className="lookup__tier-rank">#{champ.rank}</span>
                  <span className="lookup__tier-badge" style={{color: TIER_COLORS[champ.tier]||'#fff'}}>{champ.tier}</span>
                  <img src={champ.image} alt={champ.name} className="lookup__champ-img" onError={e=>{e.target.style.display='none';}} />
                  <span className="lookup__champ-name">{champ.name}</span>
                  <span className="lookup__champ-tags">{(champ.tags||[]).join(' · ')}</span>
                </button>
              ))}
            </div>
          )}
          {selected && browseRole && (
            <button className="lookup__back-btn" onClick={() => { setSelected(null); setBuild(null); }}>
              ← Back to {ROLES.find(r=>r.id===browseRole)?.label} list
            </button>
          )}
        </>
      )}

      {/* ── Build output (shared) ─────────────────────────────────────────── */}
      {buildLoading && <div className="lookup__loading">Loading build...</div>}

      {build && !buildLoading && (
        <div className="lookup__build">
          {/* Champion header */}
          <div className="lookup__build-header">
            <span className="lookup__build-champ">{build.champion}</span>
            <span className="lookup__build-meta">{build.role} · {build.damage_type}</span>
          </div>

          {/* Summoner spells */}
          {build.summoners?.length > 0 && (
            <BuildSection label="Summoner Spells">
              <div className="lookup__summoners">
                {build.summoners.map((s, i) => (
                  <SpellCard key={i} spell={s} />
                ))}
              </div>
            </BuildSection>
          )}

          {/* Runes */}
          {build.runes && <RunePage runes={build.runes} />}

          {/* Skill order */}
          {build.skill_order && <SkillOrder skill={build.skill_order} />}

          {/* Items */}
          {Object.entries(SECTION_LABELS).map(([key, label]) => {
            const items = build.sections?.[key];
            if (!items?.length) return null;
            return (
              <BuildSection key={key} label={label}>
                <div className="lookup__items">
                  {items.map((item, i) => <ItemCard key={i} item={item} />)}
                </div>
              </BuildSection>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ── Sub-components ─────────────────────────────────────────────────────────────

function BuildSection({ label, children }) {
  return (
    <div className="lookup__section">
      <div className="lookup__section-label">{label}</div>
      {children}
    </div>
  );
}

function RunePage({ runes }) {
  const selectedPrimary   = new Set((runes.primary_runes   || []).map(r => r.name));
  const selectedSecondary = new Set((runes.secondary_runes || []).map(r => r.name));
  const keystoneName      = runes.keystone?.name;

  return (
    <BuildSection label="Runes">
      <div className="rune-page">

        {/* ── Primary tree ──────────────────────────────────────────── */}
        <div className="rune-tree">
          <div className="rune-tree__header">
            <img src={runes.primary_tree?.image} alt={runes.primary_tree?.name} className="rune-tree__icon" />
            <span className="rune-tree__name">{runes.primary_tree?.name}</span>
          </div>

          {/* Keystone row — show all keystones if available, else just the pick */}
          <div className="rune-tree__row rune-tree__row--keystone">
            <RuneIcon rune={runes.keystone} size="lg" selected />
          </div>

          {/* Minor rows — show all 3 options, highlight the recommended one */}
          {(runes.primary_rows || []).map((row, i) => (
            <div key={i} className="rune-tree__row">
              {row.map((rn, j) => (
                <RuneIcon
                  key={j}
                  rune={rn}
                  size="sm"
                  selected={selectedPrimary.has(rn.name)}
                />
              ))}
            </div>
          ))}

          {/* Fallback: if no row data, show recommended picks as before */}
          {!runes.primary_rows?.length && (
            <div className="rune-tree__row">
              {(runes.primary_runes || []).map((rn, i) => (
                <RuneIcon key={i} rune={rn} size="sm" selected />
              ))}
            </div>
          )}
        </div>

        {/* Divider */}
        <div className="rune-divider" />

        {/* ── Secondary tree ────────────────────────────────────────── */}
        <div className="rune-tree">
          <div className="rune-tree__header">
            <img src={runes.secondary_tree?.image} alt={runes.secondary_tree?.name} className="rune-tree__icon" />
            <span className="rune-tree__name">{runes.secondary_tree?.name}</span>
          </div>

          {/* Show only the rows that have a selected rune, with all options in those rows */}
          {(runes.secondary_rows || []).map((row, i) => (
            <div key={i} className="rune-tree__row">
              {row.map((rn, j) => (
                <RuneIcon
                  key={j}
                  rune={rn}
                  size="sm"
                  selected={selectedSecondary.has(rn.name)}
                />
              ))}
            </div>
          ))}

          {/* Fallback */}
          {!runes.secondary_rows?.length && (
            <div className="rune-tree__row">
              {(runes.secondary_runes || []).map((rn, i) => (
                <RuneIcon key={i} rune={rn} size="sm" selected />
              ))}
            </div>
          )}
        </div>

        {/* ── Stat shards ───────────────────────────────────────────── */}
        {runes.shards?.length > 0 && (
          <div className="rune-shards-section">
            <div className="rune-tree__name" style={{marginBottom: '5px'}}>Stat Shards</div>
            <div className="rune-shards">
              {runes.shards.map((s, i) => (
                <ShardIcon key={i} name={s} />
              ))}
            </div>
          </div>
        )}
      </div>
    </BuildSection>
  );
}

function ShardIcon({ name }) {
  const [hovered, setHovered] = useState(false);
  const [imgFailed, setImgFailed] = useState(false);
  const color = SHARD_COLORS[name] || '#aaa';
  const icon  = SHARD_ICONS[name];
  return (
    <div
      className="rune-shard-icon"
      style={{ borderColor: color }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {icon && !imgFailed ? (
        <img
          src={icon}
          alt={name}
          className="rune-shard-icon__img"
          onError={() => setImgFailed(true)}
        />
      ) : (
        <span className="rune-shard-icon__text" style={{ color }}>{name.split(' ').map(w => w[0]).join('')}</span>
      )}
      {hovered && (
        <div className="rune-icon__tooltip">{name}</div>
      )}
    </div>
  );
}

function RuneIcon({ rune, size, selected = false }) {
  const [hovered, setHovered] = useState(false);
  return (
    <div
      className={`rune-icon rune-icon--${size}${selected ? ' rune-icon--selected' : ' rune-icon--dim'}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <img src={rune?.image} alt={rune?.name} className="rune-icon__img"
        onError={e => { e.target.style.opacity = '0.2'; }} />
      {hovered && rune?.name && (
        <div className="rune-icon__tooltip">{rune.name}</div>
      )}
    </div>
  );
}

function SkillOrder({ skill }) {
  const abilities = ['Q', 'W', 'E', 'R'];
  const maxOrder = skill.max_order?.split(' > ') || [];

  return (
    <BuildSection label="Skill Order">
      <div className="skill-order">
        <div className="skill-order__row">
          {maxOrder.map((ab, i) => (
            <span key={i} className={`skill-btn skill-btn--${ab.toLowerCase()}`}>
              {ab}
              {i < maxOrder.length - 1 && <span className="skill-arrow">›</span>}
            </span>
          ))}
        </div>
        {skill.first_3?.length > 0 && (
          <div className="skill-order__first3">
            <span className="skill-order__label">Levels 1-3:</span>
            {skill.first_3.map((ab, i) => (
              <span key={i} className={`skill-btn skill-btn--${ab.toLowerCase()} skill-btn--sm`}>
                {ab}
                {i < skill.first_3.length - 1 && <span className="skill-arrow">›</span>}
              </span>
            ))}
          </div>
        )}
        {skill.tip && (
          <div className="skill-order__tip">💡 {skill.tip}</div>
        )}
      </div>
    </BuildSection>
  );
}

function SpellCard({ spell }) {
  const [hovered, setHovered] = useState(false);
  return (
    <div className="spell-card" onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}>
      <img src={spell.image} alt={spell.name} className="spell-card__img" onError={e => { e.target.style.background='#2a3040'; }} />
      {hovered && <div className="spell-card__tooltip">{spell.name}</div>}
    </div>
  );
}

function ItemCard({ item }) {
  const [hovered, setHovered] = useState(false);
  return (
    <div className="item-card" onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}>
      <img src={item.image} alt={item.name} className="item-card__img" onError={e => { e.target.style.background='#2a3040'; }} />
      {hovered && (
        <div className="item-card__tooltip">
          <div className="item-card__tooltip-name">{item.name}</div>
          <div className="item-card__tooltip-cost">{item.cost?.toLocaleString()}g</div>
          {item.plaintext && <div className="item-card__tooltip-desc">{item.plaintext}</div>}
        </div>
      )}
    </div>
  );
}
