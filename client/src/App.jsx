import { useCallback, useEffect, useState } from 'react';
import {
  Activity, ArrowRight, ArrowUpRight, Bell, ChevronDown,
  CircleHelp, CloudSun, CreditCard, Droplets, Ellipsis, FlaskConical,
  Leaf, LogOut, MapPin, Menu, Play, Plus, RefreshCw, Search, Settings2,
  ShieldCheck, Sprout, Tractor, Users, Wind, X,
} from 'lucide-react';
import { api } from './api';

const navItems = [
  { label: 'Overview', icon: Activity },
  { label: 'Farmers', icon: Users },
  { label: 'Farm plots', icon: MapPin },
  { label: 'Climate data', icon: CloudSun },
  { label: 'Eco-credit', icon: CreditCard },
  { label: 'Advisories', icon: ShieldCheck },
];

function formatNumber(value, digits = 0) {
  return Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : '—';
}

function getInitials(user) {
  const source = user?.full_name || user?.username || 'KS';
  return source
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('') || 'KS';
}

function StatCard({ icon: Icon, title, value, note, tone = 'blue', trend }) {
  return <article className="card stat-card">
    <div className={`stat-icon ${tone}`}><Icon size={20} /></div>
    <div className="stat-copy"><p className="eyebrow">{title}</p><div className="stat-value">{value}</div><p className="stat-note">{note}</p></div>
    {trend && <span className={`trend ${trend.startsWith('+') ? 'positive' : ''}`}><ArrowUpRight size={14} />{trend}</span>}
  </article>;
}

function EmptyPanel({ icon: Icon, title, children, action }) {
  return <div className="empty-panel"><div className="empty-icon"><Icon size={21} /></div><strong>{title}</strong><p>{children}</p>{action}</div>;
}

function AuthView({ onAuthenticated }) {
  const [mode, setMode] = useState('login');
  const [submitting, setSubmitting] = useState(false);
  const [authError, setAuthError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    setAuthError('');
    const form = new FormData(event.currentTarget);
    try {
      const response = mode === 'login'
        ? await api.login({
          username_or_email: String(form.get('username_or_email')).trim(),
          password: String(form.get('password')),
        })
        : await api.signup({
          email: String(form.get('email')).trim(),
          username: String(form.get('username')).trim(),
          full_name: String(form.get('full_name') || '').trim() || undefined,
          role: String(form.get('role') || 'loan_officer'),
          password: String(form.get('password')),
        });
      api.setToken(response.access_token);
      onAuthenticated(response.user);
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-shell">
      <section className="card auth-card">
        <div className="brand auth-brand">
          <div className="brand-mark"><Sprout size={22} /></div>
          <div><strong>Kilimo<span>Stream</span></strong><small>FARM INTELLIGENCE</small></div>
        </div>
        <span className="section-kicker">AGRI-FINTECH OPERATIONS</span>
        <h1>{mode === 'login' ? 'Sign in to workspace' : 'Create operator account'}</h1>
        <p className="auth-subtitle">
          {mode === 'login'
            ? 'Access real-time micro-climate telemetry, eco-credit scoring, and crop mitigation advisories.'
            : 'Register an account to onboard Kenyan smallholder farmers and evaluate farm plots.'}
        </p>

        <div className="auth-toggle" role="tablist">
          <button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setAuthError(''); }}>Sign in</button>
          <button type="button" className={mode === 'signup' ? 'active' : ''} onClick={() => { setMode('signup'); setAuthError(''); }}>Sign up</button>
        </div>

        {authError && <div className="feedback error" role="alert">{authError}</div>}

        <form onSubmit={handleSubmit} className="form-grid auth-form">
          {mode === 'login' ? (
            <>
              <label className="full-field">Email or username<input required name="username_or_email" placeholder="operator@kilimo.ke" /></label>
              <label className="full-field">Password<input required type="password" name="password" minLength={6} placeholder="••••••••" /></label>
            </>
          ) : (
            <>
              <label>Full name<input name="full_name" placeholder="Wanjiku Kamau" /></label>
              <label>Role<select name="role" defaultValue="loan_officer"><option value="loan_officer">Loan Officer</option><option value="farmer">Farmer</option><option value="admin">Admin</option></select></label>
              <label>Username<input required name="username" minLength={3} placeholder="wanjiku254" /></label>
              <label>Email<input required type="email" name="email" placeholder="wanjiku@kilimo.ke" /></label>
              <label className="full-field">Password<input required type="password" name="password" minLength={6} placeholder="Minimum 6 characters" /></label>
            </>
          )}
          <div className="form-actions">
            <button className="button primary full-width" disabled={submitting}>
              {submitting ? 'Authenticating…' : mode === 'login' ? 'Sign in' : 'Create account'}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function App() {
  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [active, setActive] = useState('Overview');
  const [mobileNav, setMobileNav] = useState(false);
  const [farmers, setFarmers] = useState([]);
  const [plots, setPlots] = useState([]);
  const [selectedPlotId, setSelectedPlotId] = useState(null);
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [scores, setScores] = useState({});
  const [advisories, setAdvisories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [simulating, setSimulating] = useState(false);
  const [scenario, setScenario] = useState('DROUGHT');
  const [error, setError] = useState('');
  const [modal, setModal] = useState('');
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');

  const loadPlotDetails = useCallback(async (plotId) => {
    if (!plotId) {
      setMetrics(null);
      setScores({});
      setAdvisories([]);
      return;
    }
    const results = await Promise.allSettled([
      api.rollingMetrics(plotId),
      api.latestScore(plotId),
      api.advisories(plotId),
    ]);
    setMetrics(results[0].status === 'fulfilled' ? results[0].value : null);
    setScores(results[1].status === 'fulfilled' ? { [plotId]: results[1].value } : {});
    setAdvisories(results[2].status === 'fulfilled' ? results[2].value : []);
  }, []);

  const loadDashboard = useCallback(async (preferredPlotId = null) => {
    setLoading(true);
    setError('');
    try {
      const [status, farmerRows, plotRows] = await Promise.all([api.health(), api.farmers(), api.plots()]);
      setHealth(status);
      setFarmers(farmerRows);
      setPlots(plotRows);
      if (plotRows.length) {
        const targetId = preferredPlotId && plotRows.some((p) => p.id === preferredPlotId)
          ? preferredPlotId
          : plotRows[0].id;
        setSelectedPlotId(targetId);
        await loadPlotDetails(targetId);
      } else {
        setSelectedPlotId(null);
        await loadPlotDetails(null);
      }
    } catch (err) {
      if (err.status === 401) {
        setUser(null);
      }
      setError(err.message);
      setHealth(null);
    } finally {
      setLoading(false);
    }
  }, [loadPlotDetails]);

  useEffect(() => {
    let activeMount = true;
    async function bootstrap() {
      const token = api.getToken();
      if (!token) {
        if (activeMount) {
          setAuthChecking(false);
          setLoading(false);
        }
        return;
      }
      try {
        const currentUser = await api.me(token);
        if (activeMount) {
          setUser(currentUser);
          setAuthChecking(false);
          await loadDashboard();
        }
      } catch {
        api.logout();
        if (activeMount) {
          setUser(null);
          setAuthChecking(false);
          setLoading(false);
        }
      }
    }
    bootstrap();
    return () => { activeMount = false; };
  }, [loadDashboard]);

  async function handlePlotChange(nextPlotId) {
    const id = Number(nextPlotId);
    setSelectedPlotId(id);
    await loadPlotDetails(id);
  }

  async function handleSimulate() {
    if (!selectedPlotId) return;
    setSimulating(true);
    setError('');
    setNotice('');
    try {
      const res = await api.runSimulation(selectedPlotId, scenario, 15);
      setNotice(
        `Simulated ${res.events_ingested} ${res.scenario} events (${res.events_per_second} evt/s).`
        + (res.advisory_triggered ? ' Mitigation advisory issued.' : '')
      );
      await loadPlotDetails(selectedPlotId);
    } catch (err) {
      setError(err.message);
    } finally {
      setSimulating(false);
    }
  }

  async function submitFarmer(event) {
    event.preventDefault(); setSaving(true); setError('');
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(['national_id', 'first_name', 'last_name', 'phone_number', 'county', 'sub_county', 'ward'].map((key) => [key, form.get(key) || null]));
    try { await api.createFarmer(payload); setModal(''); setNotice('Farmer added successfully.'); await loadDashboard(selectedPlotId); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  async function submitPlot(event) {
    event.preventDefault(); setSaving(true); setError('');
    const form = new FormData(event.currentTarget);
    const coords = String(form.get('coordinates')).split(';').map((pair) => pair.trim().split(',').map(Number));
    if (coords.length < 4 || coords.some((pair) => pair.length !== 2 || pair.some((n) => !Number.isFinite(n)))) {
      setError('Add at least four valid longitude, latitude pairs. The last point must close the boundary.'); setSaving(false); return;
    }
    const payload = { plot_name: form.get('plot_name'), crop_type: form.get('crop_type'), farmer_id: Number(form.get('farmer_id')), soil_type: form.get('soil_type') || 'Loam', polygon: { type: 'Polygon', coordinates: [coords] } };
    try {
      const created = await api.createPlot(payload);
      setModal('');
      setNotice('Farm plot registered successfully.');
      await loadDashboard(created.id);
    } catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  function handleLogout() {
    api.logout();
    setUser(null);
    setFarmers([]);
    setPlots([]);
    setMetrics(null);
    setScores({});
    setAdvisories([]);
    setNotice('');
    setError('');
  }

  if (authChecking) {
    return <div className="auth-shell"><div className="card auth-card"><p className="auth-subtitle">Checking session…</p></div></div>;
  }

  if (!user) {
    return (
      <AuthView
        onAuthenticated={(signedInUser) => {
          setUser(signedInUser);
          loadDashboard();
        }}
      />
    );
  }

  const activePlot = plots.find((p) => p.id === selectedPlotId) || plots[0];
  const activeScore = activePlot ? scores[activePlot.id] : undefined;
  const connectionText = health?.status === 'healthy' ? 'Systems operational' : health?.status || 'API unavailable';
  const showOverview = active === 'Overview';
  const showClimate = showOverview || active === 'Climate data';
  const showCredit = showOverview || active === 'Eco-credit';
  const showPlots = showOverview || active === 'Farm plots';
  const showAdvisories = showOverview || active === 'Advisories';
  const showFarmers = active === 'Farmers';

  return <div className="app-shell">
    {mobileNav && <button aria-label="Close menu" className="scrim" onClick={() => setMobileNav(false)} />}
    <aside className={`sidebar ${mobileNav ? 'open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Sprout size={22} /></div><div><strong>Kilimo<span>Stream</span></strong><small>FARM INTELLIGENCE</small></div><button className="icon-button close-nav" aria-label="Close navigation" onClick={() => setMobileNav(false)}><X size={18} /></button></div>
      <div className="workspace-select"><div className="workspace-icon"><Tractor size={18} /></div><div><b>Field operations</b><small>Kenya workspace</small></div><ChevronDown size={16} /></div>
      <div className="nav-label">WORKSPACE</div>
      <nav className="main-nav" aria-label="Main navigation">{navItems.map(({ label, icon: Icon }) => <button key={label} onClick={() => { setActive(label); setMobileNav(false); }} className={`nav-item ${active === label ? 'selected' : ''}`}><Icon size={18} /><span>{label}</span>{label === 'Advisories' && advisories.length > 0 && <i>{advisories.length}</i>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="help-card"><div className="help-badge"><CircleHelp size={17} /></div><div><b>Need a hand?</b><p>Explore the field guide</p></div><ArrowRight size={15} /></div><button className="nav-item" onClick={handleLogout}><LogOut size={18} /><span>Sign out</span></button><div className="profile-row"><div className="avatar">{getInitials(user)}</div><div><b>{user.full_name || user.username}</b><small>{user.role}</small></div><Ellipsis size={19} /></div></div>
    </aside>

    <main className="main-area">
      <header className="topbar"><div className="topbar-left"><button className="icon-button menu-toggle" aria-label="Open navigation" onClick={() => setMobileNav(true)}><Menu size={20} /></button><div className="breadcrumbs">Workspace <span>/</span> <b>{active}</b></div></div><div className="topbar-actions"><div className={`system-status ${health?.status === 'healthy' ? 'online' : ''}`}><i />{connectionText}</div><button className="icon-button search-button" aria-label="Search"><Search size={18} /></button><button className="icon-button notification-button" aria-label="Notifications"><Bell size={18} /><i /></button><div className="top-avatar" title={user.email}>{getInitials(user)}</div></div></header>

      <div className="content-wrap">
        <section className="page-heading"><div><div className="date-line"><span className="live-dot" /> FARM OPERATIONS <span className="date-divider">/</span> TODAY</div><h1>{active === 'Overview' ? `Welcome, ${user.full_name || user.username}` : active}</h1><p>Here’s what’s happening across your farms today.</p></div><div className="heading-actions"><button className="button secondary" onClick={() => loadDashboard(selectedPlotId)} disabled={loading}><RefreshCw size={16} className={loading ? 'spin' : ''} />Refresh</button><button className="button primary" onClick={() => setModal('farmer')}><Plus size={17} />Add farmer</button></div></section>

        {(error || notice) && <div className={`feedback ${error ? 'error' : 'success'}`} role="status">{error || notice}<button aria-label="Dismiss" onClick={() => { setError(''); setNotice(''); }}><X size={15} /></button></div>}

        <section className="stat-grid" aria-label="Farm overview">
          <StatCard icon={Users} title="REGISTERED FARMERS" value={loading ? '—' : farmers.length} note="Across your workspace" tone="blue" />
          <StatCard icon={MapPin} title="ACTIVE FARM PLOTS" value={loading ? '—' : plots.length} note={plots.length ? `${formatNumber(plots.reduce((sum, p) => sum + Number(p.acreage || 0), 0), 1)} acres registered` : 'No plots registered yet'} tone="cyan" />
          <StatCard icon={Droplets} title="AVG. SOIL MOISTURE" value={metrics ? `${formatNumber(metrics.avg_soil_moisture, 1)}%` : '—'} note={metrics ? `${metrics.record_count} recent readings` : 'Waiting for telemetry'} tone="aqua" trend={metrics ? `${formatNumber(metrics.avg_soil_moisture, 1)}%` : undefined} />
          <StatCard icon={CreditCard} title="ECO-CREDIT SCORE" value={activeScore?.score ?? '—'} note={activeScore?.risk_grade ? `${activeScore.risk_grade} risk · latest plot` : 'Scores appear after plot evaluation'} tone="indigo" />
        </section>

        {showFarmers && (
          <section className="card panel single-panel">
            <div className="panel-heading">
              <div><span className="section-kicker">DIRECTORY</span><h2>Registered farmers <span className="count-tag">{farmers.length}</span></h2></div>
              <button className="text-action" onClick={() => setModal('farmer')}>Add farmer <ArrowRight size={15} /></button>
            </div>
            {farmers.length ? (
              <div className="plot-list">
                {farmers.map((farmer) => (
                  <div className="plot-row" key={farmer.id}>
                    <div className="crop-icon"><Users size={18} /></div>
                    <div className="plot-main"><b>{farmer.first_name} {farmer.last_name}</b><span>ID {farmer.national_id} · {farmer.phone_number}</span></div>
                    <div className="plot-location"><MapPin size={14} />{farmer.county}, {farmer.sub_county}</div>
                    <span className="plot-status"><i />#{farmer.id}</span>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyPanel icon={Users} title="No farmers registered yet">Onboard your first smallholder farmer to begin plot mapping and eco-credit scoring.<div className="empty-actions"><button className="button primary compact" onClick={() => setModal('farmer')}><Plus size={15} />Add farmer</button></div></EmptyPanel>
            )}
          </section>
        )}

        {(showClimate || showCredit) && (
          <section className={`dashboard-grid ${!showOverview ? 'single-col' : ''}`}>
            {showClimate && (
              <article className="card panel climate-panel">
                <div className="panel-heading">
                  <div><span className="section-kicker">FIELD CONDITIONS</span><h2>Climate snapshot</h2></div>
                  <div className="panel-controls">
                    {plots.length > 0 && (
                      <select
                        aria-label="Select farm plot"
                        className="small-select"
                        value={activePlot?.id || ''}
                        onChange={(e) => handlePlotChange(e.target.value)}
                      >
                        {plots.map((plot) => (
                          <option key={plot.id} value={plot.id}>{plot.plot_name} ({plot.crop_type})</option>
                        ))}
                      </select>
                    )}
                    {plots.length > 0 && (
                      <div className="sim-controls">
                        <select aria-label="Simulation scenario" className="small-select" value={scenario} onChange={(e) => setScenario(e.target.value)}>
                          <option value="NORMAL">Normal</option>
                          <option value="DROUGHT">Drought</option>
                          <option value="HEATWAVE">Heatwave</option>
                          <option value="FLOOD">Flood</option>
                        </select>
                        <button className="button secondary compact" onClick={handleSimulate} disabled={simulating} title="Simulate 15 telemetry events">
                          <Play size={13} />{simulating ? 'Running…' : 'Simulate'}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
                {metrics ? <><div className="climate-summary"><div><span className="weather-mark"><CloudSun size={24} /></span><strong>{formatNumber(metrics.avg_temperature, 1)}°</strong><span className="weather-desc">Average temperature</span></div><div className="risk-pill"><span className="risk-dot" />{metrics.drought_risk_level || 'Risk unavailable'} drought risk</div></div><div className="climate-stats"><div><Droplets size={17} /><span>Soil moisture</span><b>{formatNumber(metrics.avg_soil_moisture, 1)}%</b></div><div><Wind size={17} /><span>Heat stress</span><b>{metrics.heat_stress_level || '—'}</b></div><div><CloudSun size={17} /><span>Rainfall total</span><b>{formatNumber(metrics.total_rainfall_mm, 1)} mm</b></div></div><div className="chart-placeholder"><div className="chart-labels"><span>SOIL MOISTURE · RECENT READINGS</span><span>{metrics.record_count} data points</span></div><div className="chart-lines"><i /><i /><i /><svg viewBox="0 0 700 100" preserveAspectRatio="none" aria-label="Moisture trend illustration"><defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#38C6DC" stopOpacity=".24"/><stop offset="100%" stopColor="#38C6DC" stopOpacity="0"/></linearGradient></defs><path d="M0 68 C50 63 62 33 116 42 S180 72 230 53 290 28 338 42 390 76 448 57 500 31 550 40 622 62 700 20 L700 100 L0 100Z" fill="url(#fill)"/><path d="M0 68 C50 63 62 33 116 42 S180 72 230 53 290 28 338 42 390 76 448 57 500 31 550 40 622 62 700 20" fill="none" stroke="#1B8FC0" strokeWidth="2.5"/></svg></div><div className="chart-axis"><span>EARLIER</span><span>RECENT</span></div></div></> : <EmptyPanel icon={CloudSun} title={plots.length ? 'No climate readings yet' : 'Your farms start here'}>{plots.length ? 'Telemetry readings will appear here as your field sensors report or after running a simulation.' : 'Register a farmer and their first plot to see live field conditions.'}<div className="empty-actions">{farmers.length === 0 && <button className="button primary compact" onClick={() => setModal('farmer')}><Plus size={15} />Add farmer</button>}{farmers.length > 0 && <button className="button primary compact" onClick={() => setModal('plot')}><Plus size={15} />Register plot</button>}</div></EmptyPanel>}
              </article>
            )}

            {showCredit && (
              <article className="card panel score-panel"><div className="panel-heading"><div><span className="section-kicker">FINANCIAL HEALTH</span><h2>Eco-credit health</h2></div><button className="icon-button more-button" aria-label="More options"><Ellipsis size={19} /></button></div>
                {activeScore ? <><div className="score-content"><div className="score-ring" style={{ '--score-progress': `${Math.max(0, Math.min(100, ((activeScore.score - 300) / 550) * 100))}%` }}><div><strong>{activeScore.score}</strong><span>of 850</span></div></div><div className="score-details"><span className="score-risk">{activeScore.risk_grade || 'Score ready'}</span><b>Credit assessment</b><p>Farm plot #{activePlot?.id} · {activePlot?.crop_type || '—'}</p><span className="credit-limit"><CreditCard size={14} />{activeScore.recommended_credit_limit_kes ? `KES ${Number(activeScore.recommended_credit_limit_kes).toLocaleString()}` : 'Credit limit unavailable'}</span></div></div><div className="score-footer"><span>Updated {activeScore.assessed_at ? new Date(activeScore.assessed_at).toLocaleDateString() : 'recently'}</span><ArrowUpRight size={15} /></div></> : <EmptyPanel icon={CreditCard} title="No score to show yet">Add a farm plot and submit climate data to start an eco-credit assessment.</EmptyPanel>}
              </article>
            )}
          </section>
        )}

        {(showPlots || showAdvisories) && (
          <section className={`lower-grid ${!showOverview ? 'single-col' : ''}`}>
            {showPlots && (
              <article className="card panel plots-panel"><div className="panel-heading"><div><span className="section-kicker">YOUR LAND</span><h2>Farm plots <span className="count-tag">{plots.length}</span></h2></div>{farmers.length > 0 && <button className="text-action" onClick={() => setModal('plot')}>Register plot <ArrowRight size={15} /></button>}</div>{plots.length ? <div className="plot-list">{(showOverview ? plots.slice(0, 4) : plots).map((plot) => <div className={`plot-row ${plot.id === activePlot?.id ? 'selected-row' : ''}`} key={plot.id} onClick={() => handlePlotChange(plot.id)} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === 'Enter') handlePlotChange(plot.id); }}><div className="crop-icon"><Leaf size={18} /></div><div className="plot-main"><b>{plot.plot_name}</b><span>{plot.crop_type} · {formatNumber(plot.acreage, 1)} acres</span></div><div className="plot-location"><MapPin size={14} />Farmer #{plot.farmer_id}</div><span className="plot-status"><i />Active</span><ArrowRight size={16} className="row-arrow" /></div>)}</div> : <EmptyPanel icon={MapPin} title="No farm plots registered">Once a farmer is in your workspace, you can map a plot and track its growing conditions.</EmptyPanel>}</article>
            )}
            {showAdvisories && (
              <article className="card panel advisory-panel"><div className="panel-heading"><div><span className="section-kicker">AI FIELD SUPPORT</span><h2>Latest advisories</h2></div><div className="ai-mark"><FlaskConical size={17} /></div></div>{advisories.length ? <div className="advisory-list">{(showOverview ? advisories.slice(0, 3) : advisories).map((item, index) => <div className="advisory-item" key={item.id || index}><span className="advisory-bullet"><Sprout size={15} /></span><div><b>{item.stress_type || 'Crop mitigation advisory'} · {item.severity}</b><p>{item.ai_mitigation_plan || item.recommended_actions?.join(' ') || 'Open advisory details for recommendations.'}</p></div></div>)}</div> : <EmptyPanel icon={ShieldCheck} title="All clear for now">When a crop needs attention, its guidance and recommended next steps will appear here.</EmptyPanel>}</article>
            )}
          </section>
        )}

        <footer className="page-footer"><span><span className="footer-leaf"><Sprout size={14} /></span> Kilimo-Stream <span className="footer-dot">·</span> Growing with insight</span><span>Data refreshes from your farm sensors</span></footer>
      </div>
    </main>

    {modal && <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setModal(''); }}><section className="modal card" role="dialog" aria-modal="true" aria-labelledby="modal-title"><div className="modal-heading"><div><span className="section-kicker">FIELD OPERATIONS</span><h2 id="modal-title">{modal === 'farmer' ? 'Add a farmer' : 'Register a farm plot'}</h2></div><button className="icon-button" aria-label="Close dialog" onClick={() => { setModal(''); setError(''); }}><X size={18} /></button></div>{error && <div className="feedback error">{error}</div>}{modal === 'farmer' ? <form onSubmit={submitFarmer} className="form-grid"><label>National ID<input required name="national_id" /></label><label>Phone number<input required name="phone_number" placeholder="+254 712 345 678" /></label><label>First name<input required name="first_name" /></label><label>Last name<input required name="last_name" /></label><label>County<input required name="county" /></label><label>Sub-county<input required name="sub_county" /></label><label className="full-field">Ward <span className="optional">Optional</span><input name="ward" /></label><div className="form-actions"><button type="button" className="button secondary" onClick={() => setModal('')}>Cancel</button><button className="button primary" disabled={saving}>{saving ? 'Saving…' : 'Add farmer'}</button></div></form> : <form onSubmit={submitPlot} className="form-grid"><label className="full-field">Plot name<input required name="plot_name" placeholder="North field" /></label><label>Farmer<select required name="farmer_id" defaultValue=""><option value="" disabled>Select farmer</option>{farmers.map((farmer) => <option value={farmer.id} key={farmer.id}>{farmer.first_name} {farmer.last_name} · #{farmer.id}</option>)}</select></label><label>Crop type<input required name="crop_type" placeholder="Maize" /></label><label className="full-field">Soil type<input name="soil_type" defaultValue="Loam" /></label><label className="full-field">Boundary coordinates <span className="optional">Longitude, latitude pairs separated by semicolons</span><textarea required name="coordinates" rows="3" placeholder="36.82,-1.29; 36.83,-1.29; 36.83,-1.30; 36.82,-1.30; 36.82,-1.29" /></label><div className="form-hint full-field">The final coordinate must match the first point to close the polygon.</div><div className="form-actions"><button type="button" className="button secondary" onClick={() => setModal('')}>Cancel</button><button className="button primary" disabled={saving || !farmers.length}>{saving ? 'Saving…' : 'Register plot'}</button></div></form>}</section></div>}
  </div>;
}

export default App;
