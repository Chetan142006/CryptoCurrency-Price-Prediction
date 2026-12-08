import React, { useCallback, useEffect, useState } from 'react'
import { Activity, ArrowDownLeft, ArrowRight, ArrowUpRight, BarChart3, Bookmark, ChevronDown, CircleHelp, Clock3, Layers3, Link2, LogOut, Menu, RefreshCw, ShieldCheck, Sparkles, WalletCards, X } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, post } from './api'
import { MarketPage, ForecastPage, RelationshipPage, LivePage, Preferences, Selectors, EvaluationChart } from './ResearchPages'

const COINS = [
  { symbol: 'BTCUSDT', short: 'BTC', name: 'Bitcoin', icon: '₿', color: '#f4a340' },
  { symbol: 'ETHUSDT', short: 'ETH', name: 'Ethereum', icon: '◆', color: '#7475d3' },
  { symbol: 'BNBUSDT', short: 'BNB', name: 'BNB', icon: '✦', color: '#e3b735' },
]
const coin = (symbol) => COINS.find((item) => item.symbol === symbol) || COINS[0]
const money = (value) => value == null || !Number.isFinite(Number(value)) ? '—' : `$${Number(value).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const percent = (value) => value == null || !Number.isFinite(Number(value)) ? '—' : `${Number(value) >= 0 ? '+' : ''}${(Number(value) * 100).toFixed(2)}%`
const stamp = (value) => value ? new Date(value).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'

function CoinIcon({ symbol, small = false }) {
  const item = coin(symbol)
  return <span className={`coin-icon ${small ? 'small' : ''}`} style={{ '--coin': item.color }}>{item.icon}</span>
}

function Auth({ onLogin }) {
  const [register, setRegister] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault()
    setBusy(true); setError('')
    const values = Object.fromEntries(new FormData(event.currentTarget))
    try {
      if (register) await post('/api/auth/register', values)
      const user = await post('/api/auth/login', { email: values.email, password: values.password })
      onLogin(user)
    } catch (reason) { setError(reason.message) } finally { setBusy(false) }
  }
  return <div className="auth-page"><div className="auth-brand"><Brand /><div className="auth-story"><span className="eyebrow light">YOUR CRYPTO RESEARCH SPACE</span><h1>See the market<br />in context<span>.</span></h1><p>Explore what moves crypto markets, understand relationships between coins, and put forecasts into perspective.</p><div className="auth-line"><Activity size={18} /> Research, not guesswork.</div></div><div className="auth-bottom">Built for curious minds <span>✳</span> COINFLUENCE</div></div><div className="auth-form-wrap"><div className="auth-mobile-brand"><Brand /></div><div className="auth-form"><div className="auth-form-head"><span className="eyebrow">WELCOME TO COINFLUENCE</span><h2>{register ? 'Create your account' : 'Welcome back'}</h2><p>{register ? 'Start exploring the market with a clearer view.' : 'Sign in to pick up where you left off.'}</p></div><form onSubmit={submit}>{register && <label>Full name<input name="name" placeholder="Enter your name" autoComplete="name" required maxLength="120" /></label>}<label>Email address<input name="email" type="email" placeholder="you@example.com" autoComplete="email" required /></label><label>Password<input name="password" type="password" placeholder={register ? 'At least 12 characters' : 'Enter your password'} minLength={register ? 12 : 1} autoComplete={register ? 'new-password' : 'current-password'} required /></label>{error && <div className="error-box" role="alert">{error}</div>}<button className="primary auth-submit" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'} <ArrowRight size={17} /></button></form><p className="auth-switch">{register ? 'Already have an account?' : 'New around here?'} <button onClick={() => { setRegister(!register); setError('') }}>{register ? 'Sign in' : 'Create an account'}</button></p><p className="auth-note"><ShieldCheck size={15} /> Your session stays private on this device.</p></div><div className="auth-footer">© 2026 Coinfluence <span>Independent market research</span></div></div></div>
}

function Brand() { return <div className="brand"><span className="brand-mark"><Activity size={19} strokeWidth={2.6} /></span><span>coinfluence<span className="brand-dot">.</span></span></div> }

function Sidebar({ page, setPage, onLogout, open, close }) {
  const links = [ ['overview', 'Overview', Layers3], ['market', 'Market explorer', BarChart3], ['live', 'Live market', Activity], ['forecast', 'Forecasts', Sparkles], ['relationships', 'Coin relationships', Link2], ['evaluation', 'Model evaluation', Activity], ['history', 'Prediction history', Clock3], ['watchlist', 'Watchlist', Bookmark], ['preferences', 'Preferences', ShieldCheck] ]
  return <><div className={`sidebar-scrim ${open ? 'show' : ''}`} onClick={close} /><aside className={`sidebar ${open ? 'open' : ''}`}><div className="side-brand"><Brand /><button className="mobile-close icon-button" onClick={close} aria-label="Close navigation"><X size={20} /></button></div><div className="workspace"><span className="workspace-icon"><WalletCards size={17} /></span><span><strong>Research workspace</strong><small>Personal account</small></span><ChevronDown size={15} className="muted" /></div><div className="nav-label">WORKSPACE</div><nav>{links.map(([id, label, Icon]) => <button key={id} className={`nav-item ${page === id ? 'active' : ''}`} onClick={() => { setPage(id); close() }}><Icon size={18} strokeWidth={1.8} /><span>{label}</span>{page === id && <span className="nav-active-dot" />}</button>)}</nav><div className="sidebar-bottom"><div className="research-card"><span className="research-icon"><Sparkles size={17} /></span><strong>Made for research</strong><p>Forecasts are experimental. Explore the data behind every prediction.</p><button onClick={() => { setPage('relationships'); close() }}>Explore relationships <ArrowRight size={14} /></button></div><button className="nav-item logout" onClick={onLogout}><LogOut size={18} /><span>Log out</span></button></div></aside></>
}

function Status({ live }) {
  const connected = live?.status === 'connected'
  return <span className={`live-pill ${connected ? '' : 'offline'}`}><span /> {connected ? 'Live market' : live?.status === 'disabled' ? 'Live feed off' : live?.status || 'Connecting'}</span>
}

function Header({ user, live, page, onMenu, onRefresh }) {
  return <header className="topbar"><button className="mobile-menu icon-button" onClick={onMenu} aria-label="Open navigation"><Menu size={21} /></button><div className="breadcrumbs"><span>Workspace</span><span className="slash">/</span><strong>{({overview:'Market overview',market:'Market explorer',live:'Live market',forecast:'Forecasts',relationships:'Coin relationships',evaluation:'Model evaluation',history:'Prediction history',watchlist:'Watchlist',preferences:'Preferences'})[page]}</strong></div><div className="top-actions"><Status live={live} /><button className="icon-button refresh" onClick={onRefresh} aria-label="Refresh market data"><RefreshCw size={17} /></button><span className="top-divider" /><div className="profile"><span className="avatar">{user.name?.slice(0, 1).toUpperCase()}</span><span className="profile-name"><strong>{user.name}</strong><small>Personal account</small></span><ChevronDown size={15} /></div></div></header>
}

function MarketCard({ item, live, history, selected, onClick }) {
  const current = live?.close ?? history?.at(-1)?.close
  const previous = history?.length > 24 ? history.at(-25).close : null
  const change = current != null && previous ? current / previous - 1 : null
  return <button className={`market-card ${selected ? 'selected' : ''}`} onClick={onClick}><div className="market-top"><div className="coin-heading"><CoinIcon symbol={item.symbol} /><div><strong>{item.name}</strong><small>{item.short} / USDT</small></div></div><span className="card-more">···</span></div><div className="market-value">{money(current)}</div><div className="market-foot"><span className={`change ${change != null && change < 0 ? 'negative' : ''}`}>{change == null ? '—' : <>{change >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownLeft size={14} />}{percent(change)}</>}</span><span>vs. 24h ago</span><span className="tiny-chart"><MiniSpark data={history || []} /></span></div></button>
}

function MiniSpark({ data }) { return data.length > 1 ? <ResponsiveContainer width="100%" height={32}><AreaChart data={data.slice(-30)}><Area type="monotone" dataKey="close" stroke="#66a99b" strokeWidth={1.7} fill="#d8efe9" /></AreaChart></ResponsiveContainer> : null }

function PriceChart({ data, selected, setSelected, range, setRange, live }) {
  const points = data.slice(-Number(range))
  const current = live?.close ?? data.at(-1)?.close
  const first = points[0]?.close
  const change = current && first ? current / first - 1 : null
  return <section className="panel chart-panel"><div className="panel-header"><div><div className="title-line"><h2>Price overview</h2><CircleHelp size={15} className="muted" /></div><p>Track market movement over time</p></div><label className="chart-select"><CoinIcon symbol={selected} small /><span aria-hidden="true">{coin(selected).short} / USDT</span><ChevronDown size={15} aria-hidden="true" /><select aria-label="Select coin for price overview" value={selected} onChange={(event) => setSelected(event.target.value)}>{COINS.map((item) => <option key={item.symbol} value={item.symbol}>{item.short} / USDT</option>)}</select></label></div><div className="chart-summary"><div><div className="eyebrow">{coin(selected).name.toUpperCase()} PRICE</div><div className="chart-price">{money(current)} <span className={`change ${change != null && change < 0 ? 'negative' : ''}`}>{change == null ? '—' : percent(change)}</span></div><small>USD · {live ? 'Latest stream price' : 'Last closed candle'}</small></div><div className="range-tabs">{[['24', '24H'], ['168', '7D'], ['720', '30D']].map(([value, label]) => <button className={range === value ? 'selected' : ''} key={value} onClick={() => setRange(value)}>{label}</button>)}</div></div><div className="chart-area">{points.length > 1 ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={points} margin={{ top: 12, right: 10, left: 0, bottom: 0 }}><defs><linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#55a895" stopOpacity={0.23} /><stop offset="100%" stopColor="#55a895" stopOpacity={0.01} /></linearGradient></defs><CartesianGrid vertical={false} stroke="#edf0ec" strokeDasharray="3 4" /><XAxis dataKey="open_time" tickFormatter={(v) => new Date(v).toLocaleDateString([], { month: 'short', day: 'numeric' })} minTickGap={70} tickLine={false} axisLine={false} tick={{ fill: '#9ba5a0', fontSize: 11 }} /><YAxis domain={['auto', 'auto']} width={69} tickFormatter={(v) => `$${Number(v).toLocaleString()}`} tickLine={false} axisLine={false} tick={{ fill: '#9ba5a0', fontSize: 11 }} /><Tooltip formatter={(v) => [money(v), 'Close']} labelFormatter={stamp} contentStyle={{ borderRadius: 12, border: '1px solid #e5eae6', fontSize: 12 }} /><Area type="monotone" dataKey="close" stroke="#388f7d" strokeWidth={2.3} fill="url(#chartFill)" /></AreaChart></ResponsiveContainer> : <div className="empty-chart">{data.length ? 'Not enough candles to draw a chart.' : 'Market history is not available yet.'}</div>}</div><div className="chart-caption"><span><i className="legend-dot" /> Hourly closing price</span><span>Last updated {stamp(live?.event_time || data.at(-1)?.open_time)}</span></div></section>
}

function ForecastPanel({ selected, partner, setPartner, horizon, setHorizon, forecast, onPredict, busy }) {
  return <section className="panel forecast-panel"><div className="panel-header"><div><div className="title-line"><h2>Forecast snapshot</h2><Sparkles size={15} className="teal" /></div><p>A closer look at what’s next</p></div><span className="experimental">EXPERIMENTAL</span></div><div className="forecast-coin"><CoinIcon symbol={selected} /><div><strong>{coin(selected).name}</strong><small>{forecast?.model === 'pair_with_relationship' ? `Pair model with ${coin(partner).short}` : 'Single-coin model'}</small></div><span className="horizon-switch">{[1, 4].map((v) => <button key={v} className={horizon === v ? 'active' : ''} onClick={() => setHorizon(v)}>{v}H</button>)}</span></div><div className="forecast-metrics"><div><span>Predicted price</span><strong>{money(forecast?.predicted_price)}</strong></div><div><span>Predicted return</span><strong className="teal">{percent(forecast?.predicted_return)}</strong></div><div><span>Direction</span><strong>{forecast ? `${forecast.predicted_direction === 'up' ? '↗' : '↘'} ${forecast.predicted_direction}` : '—'}</strong></div><div><span>Volatility</span><strong>{forecast ? `${(forecast.predicted_volatility * 100).toFixed(2)}%` : '—'}</strong></div></div><div className="forecast-callout"><Sparkles size={16} /><p>{forecast ? `Up probability: ${(forecast.direction_probability * 100).toFixed(1)}%. Based on the last closed hourly candle.` : 'Generate a forecast to see the model’s latest estimate.'}</p></div><button className="outline-button full" onClick={() => onPredict('single')} disabled={busy}>{busy ? 'Training 1H + 4H…' : 'Train and generate 1H + 4H forecasts'} <ArrowRight size={16} /></button>{forecast?.forecasts?.map((item) => <div key={item.horizon} className="forecast-callout"><p><strong>{item.horizon}H:</strong> {money(item.predicted_price)} · {percent(item.predicted_return)} · {item.predicted_direction} · volatility {percent(item.predicted_volatility)}</p></div>)}<div className="panel-disclaimer">Research estimates only. Not financial advice.</div></section>
}

function CorrelationPanel({ selected, partner, setPartner, correlation, onPairForecast, busy }) {
  const value = correlation?.return_correlation
  const description = value == null ? 'Select a pair to explore how their returns move together.' : value > .3 ? 'These assets have recently tended to move in the same direction.' : value < -.3 ? 'These assets have recently tended to move in opposite directions.' : 'These assets have shown a weaker recent relationship.'
  return <section className="panel correlation-panel"><div className="panel-header"><div><div className="title-line"><h2>Coin relationships</h2><CircleHelp size={15} className="muted" /></div><p>See how two assets move together</p></div><span className="window-label">LAST 48 HOURS</span></div><div className="pair-row"><div className="pair-coins"><CoinIcon symbol={selected} /><span className="overlap"><CoinIcon symbol={partner} /></span><div><strong>{coin(selected).short} <span className="muted">/</span> {coin(partner).short}</strong><small>Return correlation</small></div></div><select aria-label="Select partner coin" value={partner} onChange={(e) => setPartner(e.target.value)}>{COINS.filter((c) => c.symbol !== selected).map((c) => <option key={c.symbol} value={c.symbol}>{c.short}</option>)}</select></div><div className="corr-content"><div className="corr-score">{value == null ? '—' : value.toFixed(2)}</div><div><strong>{value == null ? 'Awaiting data' : value > .3 ? 'Positive correlation' : value < -.3 ? 'Negative correlation' : 'Weak correlation'}</strong><p>{description}</p></div></div><div className="corr-scale"><div className="corr-track"><span style={{ left: `${Math.max(0, Math.min(100, ((value ?? 0) + 1) * 50))}%` }} /></div><div><span>−1.0</span><span>0</span><span>+1.0</span></div></div><button className="text-link" onClick={onPairForecast} disabled={busy}>Run pair forecast <ArrowRight size={15} /></button></section>
}

function Overview({ histories, live, selected, setSelected, partner, setPartner, horizon, setHorizon, forecast, correlation, onPredict, busy, range, setRange }) {
  const activeCandles = live?.status === 'connected' ? live.candles : {}
  return <><div className="page-heading"><div><div className="section-kicker"><span /> YOUR MARKET AT A GLANCE</div><h1>Good to see you <span>✳</span></h1><p>Here’s what’s happening across your crypto market today.</p></div><div className="heading-meta"><span className="date-tag"><Clock3 size={15} /> {new Date().toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' })}</span></div></div><div className="section-title"><div><h2>Market watch</h2><p>Your tracked assets, all in one place</p></div><span className="section-action">3 ASSETS <span>↗</span></span></div><div className="market-grid">{COINS.map((item) => <MarketCard key={item.symbol} item={item} live={activeCandles?.[item.symbol]} history={histories[item.symbol]} selected={selected === item.symbol} onClick={() => setSelected(item.symbol)} />)}</div><div className="content-grid"><PriceChart data={histories[selected] || []} selected={selected} setSelected={setSelected} range={range} setRange={setRange} live={activeCandles?.[selected]} /><ForecastPanel selected={selected} partner={partner} setPartner={setPartner} horizon={horizon} setHorizon={setHorizon} forecast={forecast} onPredict={onPredict} busy={busy} /></div><div className="lower-grid"><CorrelationPanel selected={selected} partner={partner} setPartner={setPartner} correlation={correlation} onPairForecast={() => onPredict('pair_with_relationship')} busy={busy} /><section className="panel insight-panel"><div className="insight-icon"><Activity size={19} /></div><div><span className="eyebrow">A NOTE ON THE DATA</span><h3>Better context, clearer decisions.</h3><p>Relationships shift over time. Compare forecasts against actual outcomes and explore more than one signal before drawing conclusions.</p><span className="insight-foot">BUILT FOR EXPLORATION <ArrowRight size={14} /></span></div><span className="insight-decoration">✳</span></section></div></>
}

function History({ history, refresh }) { return <section className="standalone"><div className="page-heading"><div><div className="section-kicker"><span /> YOUR RESEARCH</div><h1>Prediction history<span>.</span></h1><p>Review your forecasts and see how they played out.</p></div><button className="outline-button" onClick={refresh}><RefreshCw size={15} /> Check outcomes</button></div><div className="panel table-panel"><div className="panel-header"><div><h2>Recent forecasts</h2><p>Each comparison shows predicted / actual. Actual outcomes appear after the forecast period closes.</p></div><span className="window-label">LATEST 100</span></div><div className="table-wrap"><table><thead><tr><th>ASSET</th><th>HORIZON</th><th>PRICE</th><th>RETURN</th><th>DIRECTION</th><th>VOLATILITY</th><th>STATUS</th></tr></thead><tbody>{history.map((row) => <tr key={row.id}><td><div className="table-coin"><CoinIcon symbol={row.target} small /><strong>{coin(row.target).short}</strong>{row.partner && <span> / {coin(row.partner).short}</span>}</div></td><td>{row.horizon_hours} hour</td><td>{money(row.predicted_price)} / {money(row.actual_price)}</td><td>{percent(row.predicted_return)} / {percent(row.actual_return)}</td><td className="capitalize">{row.predicted_direction || '—'} / {row.actual_direction || '—'}</td><td>{percent(row.predicted_volatility)} / {percent(row.actual_volatility)}</td><td><span className="status-tag">{row.evaluation_status}</span></td></tr>)}</tbody></table>{!history.length && <div className="empty-state"><Clock3 size={25} /><strong>No forecasts yet</strong><p>Your forecasts will appear here after you create one.</p></div>}</div></div></section> }

function Evaluation({ data, selected, setSelected, partner, setPartner, horizon, setHorizon }) {
  const entry = data?.results?.find((item) => item.target === selected && item.partner === partner && item.horizon === horizon)
  const models = [['persistence_down_mean_volatility', 'Persistence / zero-return baseline'], ['single', 'Single-coin LSTM'], ['pair_without_relationship', 'Two-coin without relationships'], ['pair', 'Two-coin with relationships'], ['gradient_boosting', 'Gradient boosting']].filter(([key]) => entry?.holdout?.[key])
  return <section className="standalone"><div className="page-heading"><div><div className="section-kicker"><span /> VALIDATION & EVIDENCE</div><h1>Model evaluation<span>.</span></h1><p>Compare historical holdout results for {coin(selected).short} with {coin(partner).short} as partner.</p></div><div className="horizon-switch">{[1, 4].map((v) => <button key={v} className={horizon === v ? 'active' : ''} onClick={() => setHorizon(v)}>{v}H</button>)}</div></div><Selectors coins={COINS} selected={selected} setSelected={setSelected} partner={partner} setPartner={setPartner} horizon={horizon} setHorizon={setHorizon} pair horizons /><div className="panel table-panel"><div className="panel-header"><div><h2>Holdout comparison</h2><p>Lower MAE is better. Persistence assumes unchanged price, down direction and training-set mean volatility.</p></div><span className="experimental">HISTORICAL</span></div><div className="table-wrap"><table><thead><tr><th>MODEL</th><th>DIRECTION ACCURACY</th><th>BALANCED ACCURACY</th><th>RETURN MAE</th><th>VOLATILITY MAE</th></tr></thead><tbody>{entry && models.map(([key, label]) => <tr key={key}><td><strong>{label}</strong></td><td>{(entry.holdout[key].direction.accuracy * 100).toFixed(2)}%</td><td>{(entry.holdout[key].direction.balanced_accuracy * 100).toFixed(2)}%</td><td>{entry.holdout[key].return.mae.toFixed(6)}</td><td>{entry.holdout[key].volatility.mae.toFixed(6)}</td></tr>)}</tbody></table>{!entry && <div className="empty-state"><Activity size={25} /><strong>No evaluation found</strong><p>Select another pair or horizon.</p></div>}</div></div><EvaluationChart entry={entry} /><div className="page-hint">These are exploratory results from one year of data. Pairwise models did not consistently outperform single-coin baselines.</div></section>
}

function Watchlist({ items, selected, partner, onAdd, onDelete, onOpen }) { return <section className="standalone"><div className="page-heading"><div><div className="section-kicker"><span /> KEEP CLOSE</div><h1>Your watchlist<span>.</span></h1><p>Save the assets and relationships you want to revisit.</p></div><div className="button-row"><button className="outline-button" onClick={() => onAdd(false)}>+ Save {coin(selected).short}</button><button className="primary" onClick={() => onAdd(true)}>+ Save {coin(selected).short} / {coin(partner).short}</button></div></div><div className="panel table-panel"><div className="panel-header"><div><h2>Saved items</h2><p>Manage your tracked assets and pairs</p></div></div>{items.length ? items.map((item) => <div className="watch-row" key={item.id}><button className="text-link table-coin" onClick={() => onOpen(item)}><CoinIcon symbol={item.symbol || item.pair?.[0]} small /><strong>{item.symbol ? coin(item.symbol).name : item.pair.map((s) => coin(s).short).join(' / ')}</strong></button><button className="text-link remove" onClick={() => onDelete(item.id)}>Remove</button></div>) : <div className="empty-state"><Bookmark size={25} /><strong>Your watchlist is empty</strong><p>Save a coin or pair to keep it close.</p></div>}</div></section> }

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState('overview')
  const [selected, setSelected] = useState('BTCUSDT')
  const [partner, setPartner] = useState('ETHUSDT')
  const [horizon, setHorizon] = useState(1)
  const [range, setRange] = useState('168')
  const [histories, setHistories] = useState({})
  const [live, setLive] = useState(null)
  const [correlation, setCorrelation] = useState(null)
  const [forecast, setForecast] = useState(null)
  const [history, setHistory] = useState([])
  const [watchlist, setWatchlist] = useState([])
  const [evaluation, setEvaluation] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [menu, setMenu] = useState(false)
  const [preferences, setPreferences] = useState({ theme: 'system', default_symbol: null })

  useEffect(() => { api('/api/auth/me').then(setUser).catch(() => {}).finally(() => setLoading(false)) }, [])
  useEffect(() => { const expire = () => { setError(''); setUser(null); setPage('overview'); setHistories({}); setLive(null); setHistory([]); setWatchlist([]); setForecast(null); setCorrelation(null); setEvaluation(null) }; window.addEventListener('session-expired', expire); return () => window.removeEventListener('session-expired', expire) }, [])
  const refresh = useCallback(async () => {
    if (!user) return
    const tasks = await Promise.allSettled([api('/market/live'), ...COINS.map((c) => api(`/api/market/candles/${c.symbol}?limit=720`)), api('/api/predictions/history'), api('/api/watchlist')])
    if (tasks[0].status === 'fulfilled') setLive(tasks[0].value)
    const next = {}; COINS.forEach((c, i) => { if (tasks[i + 1].status === 'fulfilled') next[c.symbol] = tasks[i + 1].value })
    if (Object.keys(next).length) setHistories(next)
    if (tasks[4].status === 'fulfilled') setHistory(tasks[4].value)
    if (tasks[5].status === 'fulfilled') setWatchlist(tasks[5].value)
    if (tasks.some((task) => task.status === 'rejected' && task.reason?.status !== 401)) setError('Some data could not be loaded. Check the backend and try refreshing.')
  }, [user])
  useEffect(() => { if (!user) return; refresh(); const timer = setInterval(refresh, 60000); return () => clearInterval(timer) }, [user, refresh])
  useEffect(() => { if (partner === selected) setPartner(COINS.find((c) => c.symbol !== selected).symbol); setForecast(null) }, [selected])
  useEffect(() => { setForecast(null) }, [partner, horizon])
  useEffect(() => { if (!user || selected === partner) return; let active = true; const load = () => api(`/api/market/relationships?target=${selected}&partner=${partner}&window=48`).then((value) => { if (active) setCorrelation(value) }).catch(() => { if (active) setCorrelation(null) }); load(); const timer = setInterval(load, 60000); return () => { active = false; clearInterval(timer) } }, [user, selected, partner])
  useEffect(() => { if (user) api('/api/models/evaluation').then(setEvaluation).catch(() => setEvaluation(null)) }, [user])
  useEffect(() => { if (user) api('/api/preferences').then(value => { setPreferences(value); if (value.default_symbol) setSelected(value.default_symbol) }).catch(reason => setError(reason.message)) }, [user])
  useEffect(() => { document.documentElement.dataset.theme = preferences.theme; return () => { delete document.documentElement.dataset.theme } }, [preferences.theme])
  async function savePreferences(value) { try { const saved = await post('/api/preferences', value); setPreferences(saved) } catch (reason) { setError(reason.message) } }
  function openWatchItem(item) { if (item.symbol) { setSelected(item.symbol); setPage('market') } else if (item.pair?.length === 2) { setSelected(item.pair[0]); setPartner(item.pair[1]); setPage('relationships') } }
  async function predict(model) {
    setBusy(true); setError(''); setForecast(null)
    try {
      if (model === 'single') {
        const forecasts = []
        for (const hours of [1, 4]) {
          try {
            const result = await post('/api/predictions/train-single-forecast', { target: selected, partner, horizon: hours })
            forecasts.push({ ...result, horizon: hours, model })
            setForecast({ ...forecasts[0], forecasts: [...forecasts], model })
          } catch (reason) { throw new Error(`${hours}H training or forecast failed: ${reason.message}`) }
        }
      } else {
        const value = await post('/api/predictions/forecast', { target: selected, partner, horizon, model })
        setForecast({ ...value, model })
      }
      await refresh()
    } catch (reason) { setError(reason.message) } finally { setBusy(false) }
  }
  async function logout() { try { await post('/api/auth/logout'); setUser(null); setPage('overview'); setHistories({}); setLive(null); setHistory([]); setWatchlist([]); setForecast(null); setCorrelation(null); setEvaluation(null); setPreferences({ theme: 'system', default_symbol: null }) } catch (reason) { setError(reason.message) } }
  async function updateWatchlist(pair) { try { await post('/api/watchlist', { symbol: selected, ...(pair ? { partner } : {}) }); await refresh() } catch (reason) { setError(reason.message) } }
  async function deleteWatchlist(id) { try { await api(`/api/watchlist/${id}`, { method: 'DELETE' }); await refresh() } catch (reason) { setError(reason.message) } }
  async function settle() { try { await post('/api/predictions/settle'); await refresh() } catch (reason) { setError(reason.message) } }
  if (loading) return <div className="loading-screen"><Brand /><span>Loading your workspace…</span></div>
  if (!user) return <Auth onLogin={(value) => { setError(''); setUser(value) }} />
  return <div className="app-shell"><Sidebar page={page} setPage={setPage} onLogout={logout} open={menu} close={() => setMenu(false)} /><div className="main-shell"><Header user={user} live={live} page={page} onMenu={() => setMenu(true)} onRefresh={refresh} /><main className="main-content">{error && <div className="error-banner" role="alert"><span>{error}</span><button onClick={() => setError('')} aria-label="Dismiss error"><X size={16} /></button></div>}{page === 'history' ? <History history={history} refresh={settle} /> : page === 'watchlist' ? <Watchlist items={watchlist} selected={selected} partner={partner} onAdd={updateWatchlist} onDelete={deleteWatchlist} onOpen={openWatchItem} /> : page === 'evaluation' ? <Evaluation data={evaluation} selected={selected} setSelected={setSelected} partner={partner} setPartner={setPartner} horizon={horizon} setHorizon={setHorizon} /> : page === 'market' ? <MarketPage coins={COINS} selected={selected} setSelected={setSelected} histories={histories} range={range} setRange={setRange} /> : page === 'live' ? <LivePage coins={COINS} live={live} /> : page === 'forecast' ? <ForecastPage coins={COINS} selected={selected} setSelected={setSelected} partner={partner} setPartner={setPartner} horizon={horizon} setHorizon={setHorizon} forecast={forecast} onPredict={predict} busy={busy} /> : page === 'relationships' ? <RelationshipPage coins={COINS} selected={selected} setSelected={setSelected} partner={partner} setPartner={setPartner} histories={histories} evaluation={evaluation} horizon={horizon} setHorizon={setHorizon} /> : page === 'preferences' ? <Preferences coins={COINS} value={preferences} save={savePreferences} /> : <Overview histories={histories} live={live} selected={selected} setSelected={setSelected} partner={partner} setPartner={setPartner} horizon={horizon} setHorizon={setHorizon} forecast={forecast} correlation={correlation} onPredict={predict} busy={busy} range={range} setRange={setRange} />}<footer className="app-footer"><span>© 2026 Coinfluence <b>·</b> Market intelligence, made clearer.</span><span>Experimental research project <span className="footer-dot">●</span></span></footer></main></div></div>
}
