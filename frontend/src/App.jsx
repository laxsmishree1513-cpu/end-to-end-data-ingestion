import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { BrowserRouter, Link, NavLink, Navigate, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { Activity, AlertCircle, ArrowDownToLine, ArrowRight, BarChart3, Check, ChevronDown, CircleHelp, Clock3, Database, FileSpreadsheet, Files, Gauge, HardDrive, LayoutDashboard, LogOut, Menu, Play, Plus, Search, Settings2, ShieldCheck, Sparkles, Trash2, UploadCloud, UserRound, X } from 'lucide-react'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

function csrf() {
  return decodeURIComponent(document.cookie.split('; ').find(x => x.startsWith('etl_csrf='))?.split('=').slice(1).join('=') || '')
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {})

  if (!(options.body instanceof FormData) && options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  if (options.method && options.method !== 'GET') {
    const token = csrf()
    if (token) headers.set('X-CSRF-Token', token)
  }

  const response = await fetch(`${API}${path}`, {
    ...options,
    headers,
    credentials: 'include'
  })

  const type = response.headers.get('content-type') || ''
  const body = type.includes('application/json') ? await response.json() : await response.text()

  if (response.status === 401) {
    window.dispatchEvent(new Event('etl:unauthorized'))
  }

  if (!response.ok) {
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : typeof body?.message === 'string'
          ? body.message
          : 'The request could not be completed.'
    )
  }

  return body
}

const AuthContext = createContext(null)
const useAuth = () => useContext(AuthContext)

function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    request('/auth/me')
      .then(x => setUser(x.user))
      .catch(() => setUser(null))
      .finally(() => setLoading(false))

    const onExpired = () => setUser(null)
    window.addEventListener('etl:unauthorized', onExpired)

    return () => window.removeEventListener('etl:unauthorized', onExpired)
  }, [])

  const value = useMemo(() => ({
    user,
    loading,

    async login(email, password) {
      const x = await request('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password })
      })
      setUser(x.user)
      return x.user
    },

    async register(full_name, email, password) {
      return request('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ full_name, email, password })
      })
    },

    async logout() {
      try {
        await request('/auth/logout', { method: 'POST' })
      } finally {
        setUser(null)
      }
    }
  }), [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

function Protected({ children }) {
  const { user, loading } = useAuth()

  if (loading) {
    return <div className="auth-loading"><div className="spinner"/> Restoring your session…</div>
  }

  return user ? children : <Navigate to="/login" replace/>
}

function PublicOnly({ children }) {
  const { user, loading } = useAuth()

  if (loading) {
    return <div className="auth-loading"><div className="spinner"/></div>
  }

  return user ? <Navigate to="/dashboard" replace/> : children
}

function Brand({ small = false }) {
  return (
    <div className={`brand ${small ? 'brand-small' : ''}`}>
      <span className="brand-mark"><Activity size={19}/></span>
      <span>etl<span className="brand-light">studio</span></span>
    </div>
  )
}

function Initials({ name = 'User' }) {
  return (
    <div className="avatar">
      {name.split(/\s+/).slice(0, 2).map(x => x[0]).join('').toUpperCase()}
    </div>
  )
}

function AppShell() {
  const { user, logout } = useAuth()
  const [mobileNav, setMobileNav] = useState(false)
  const [menu, setMenu] = useState(false)
  const navigate = useNavigate()

  const nav = [
    { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
    { to: '/pipeline', label: 'New pipeline', icon: Plus },
    { to: '/history', label: 'Execution history', icon: Clock3 },
    { to: '/connections', label: 'Connections', icon: Database },
    { to: '/profile', label: 'Your profile', icon: UserRound }
  ]

  async function signout() {
    await logout()
    navigate('/login')
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
        <div className="sidebar-top">
          <Brand/>
          <button className="icon-button mobile-close" onClick={() => setMobileNav(false)}>
            <X size={18}/>
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav>
          {nav.map(n => (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              onClick={() => setMobileNav(false)}
            >
              <n.icon size={18}/>
              <span>{n.label}</span>
              {n.to === '/pipeline' && <span className="nav-add">+</span>}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <span className="help-icon"><CircleHelp size={16}/></span>
            <div>
              <strong>Need a hand?</strong>
              <small>Read the quick guide</small>
            </div>
            <ArrowRight size={15}/>
          </div>

          <button className="profile-trigger" onClick={() => setMenu(!menu)}>
            <Initials name={user?.full_name}/>
            <span className="profile-names">
              <b>{user?.full_name}</b>
              <small>Workspace member</small>
            </span>
            <ChevronDown size={15}/>
          </button>

          {menu && (
            <div className="profile-menu">
              <Link to="/profile" onClick={() => setMenu(false)}>
                <UserRound size={15}/> Your profile
              </Link>
              <button onClick={signout}><LogOut size={15}/> Sign out</button>
            </div>
          )}
        </div>
      </aside>

      {mobileNav && <div className="scrim" onClick={() => setMobileNav(false)}/>}

      <main className="main-area">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setMobileNav(true)}>
            <Menu size={19}/>
          </button>

          <div className="crumb">
            <span>Workspace</span>
            <span className="crumb-sep">/</span>
            <b>{nav.find(n => location.pathname.startsWith(n.to))?.label || 'Your profile'}</b>
          </div>

          <div className="topbar-right">
            <span className="api-dot"/>
            <span>API connected</span>
            <div className="top-divider"/>
            <button className="top-user" onClick={() => setMenu(!menu)}>
              <Initials name={user?.full_name}/>
              <ChevronDown size={14}/>
            </button>
          </div>
        </header>

        <div className="page-content">
          <Routes>
            <Route path="/dashboard" element={<Dashboard/>}/>
            <Route path="/pipeline" element={<Pipeline/>}/>
            <Route path="/history" element={<History/>}/>
            <Route path="/connections" element={<Connections/>}/>
            <Route path="/profile" element={<Profile/>}/>
            <Route path="/results/:runId" element={<Results/>}/>
            <Route path="*" element={<Navigate to="/dashboard" replace/>}/>
          </Routes>
        </div>
      </main>
    </div>
  )
}

function PageHeading({ eyebrow, title, subtitle, action }) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}

function StatCard({ label, value, hint, icon: Icon, tone = 'blue' }) {
  return (
    <div className="stat-card">
      <div className="stat-head">
        <span>{label}</span>
        <span className={`stat-icon ${tone}`}><Icon size={17}/></span>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-hint">{hint}</div>
    </div>
  )
}

function Empty({
  title = 'No runs yet',
  text = 'Your pipeline activity will appear here once you process a file.',
  action
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon"><Files size={21}/></div>
      <h3>{title}</h3>
      <p>{text}</p>
      {action}
    </div>
  )
}

function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    request('/dashboard').then(setData).catch(e => setError(e.message))
  }, [])

  if (error) {
    return <div className="error-banner"><AlertCircle size={17}/>{error}</div>
  }

  if (!data) {
    return <div className="panel-loading"><div className="spinner"/> Loading workspace data…</div>
  }

  const chart = [
    { name: 'Valid', value: data.valid_records, color: '#3b82f6' },
    { name: 'Rejected', value: data.rejected_records, color: '#f59e0b' }
  ]

  return (
    <>
      <PageHeading
        eyebrow="YOUR WORKSPACE"
        title="Good to have you back"
        subtitle="A clear view of your data ingestion activity."
        action={<Link className="button button-primary" to="/pipeline"><Plus size={16}/> New pipeline</Link>}
      />

      <div className="stats-grid">
        <StatCard label="Records processed" value={data.total_records.toLocaleString()} hint={`${data.total_executions} total executions`} icon={Files}/>
        <StatCard label="Valid records" value={data.valid_records.toLocaleString()} hint={`${data.data_quality_percent}% overall quality`} icon={Check} tone="green"/>
        <StatCard label="Rejected records" value={data.rejected_records.toLocaleString()} hint={`${data.duplicate_records} duplicates removed`} icon={AlertCircle} tone="amber"/>
        <StatCard label="Records inserted" value={data.inserted_records.toLocaleString()} hint={`${data.successful_executions} successful runs`} icon={Database} tone="purple"/>
      </div>

      <div className="dashboard-grid">
        <section className="panel quality-panel">
          <div className="panel-title-row">
            <div>
              <h2>Data quality</h2>
              <p>Valid and rejected records across your runs</p>
            </div>
            <span className="quiet-badge"><Gauge size={13}/> {data.data_quality_percent}% valid</span>
          </div>

          {data.total_records ? (
            <div className="chart-layout">
              <div className="donut-wrap">
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie data={chart} dataKey="value" innerRadius={66} outerRadius={88} paddingAngle={4} stroke="none">
                      {chart.map(e => <Cell key={e.name} fill={e.color}/>)}
                    </Pie>
                    <Tooltip contentStyle={{ background: '#101a2a', border: '1px solid #263449', borderRadius: 10, color: '#f1f5f9' }}/>
                  </PieChart>
                </ResponsiveContainer>

                <div className="donut-center">
                  <b>{data.total_records.toLocaleString()}</b>
                  <span>records</span>
                </div>
              </div>

              <div className="chart-legend">
                {chart.map(c => (
                  <div className="legend-row" key={c.name}>
                    <span className="legend-dot" style={{ background: c.color }}/>
                    <span>{c.name}</span>
                    <b>{c.value.toLocaleString()}</b>
                  </div>
                ))}
                <div className="legend-foot">Average runtime <b>{data.average_duration}s</b></div>
              </div>
            </div>
          ) : (
            <Empty
              title="Your quality report is waiting"
              text="Run a pipeline to see actual data quality metrics."
              action={<Link className="text-link" to="/pipeline">Process a CSV <ArrowRight size={14}/></Link>}
            />
          )}
        </section>

        <section className="panel status-panel">
          <div className="panel-title-row">
            <div>
              <h2>Workspace status</h2>
              <p>Service availability</p>
            </div>
            <span className="status-pill"><span/> Online</span>
          </div>

          <div className="service-row">
            <span className="service-icon"><Activity size={16}/></span>
            <div>
              <b>ETL Studio API</b>
              <small>Connected and responding</small>
            </div>
            <Check size={16} className="good-check"/>
          </div>

          <div className="service-row">
            <span className="service-icon violet"><HardDrive size={16}/></span>
            <div>
              <b>Metadata storage</b>
              <small>SQLite · persistent local storage</small>
            </div>
            <Check size={16} className="good-check"/>
          </div>

          <Link to="/connections" className="panel-link">
            Manage database connections <ArrowRight size={15}/>
          </Link>
        </section>
      </div>

      <section className="panel recent-panel">
        <div className="panel-title-row">
          <div>
            <h2>Recent executions</h2>
            <p>Your latest pipeline activity</p>
          </div>
          <Link className="text-link" to="/history">View history <ArrowRight size={14}/></Link>
        </div>

        {data.recent.length
          ? <RunTable rows={data.recent.slice(0, 5)}/>
          : <Empty action={<Link className="button button-secondary" to="/pipeline"><UploadCloud size={15}/> Upload a CSV</Link>}/>}
      </section>
    </>
  )
}

function RunTable({ rows, onDelete, deletingId }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>FILE</th>
            <th>DATABASE</th>
            <th>RECORDS</th>
            <th>INSERTED</th>
            <th>RUNTIME</th>
            <th>STATUS</th>
            <th>ACTIONS</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(r => (
            <tr key={r.id}>
              <td>
                <span className="file-cell">
                  <span className="csv-icon"><FileSpreadsheet size={15}/></span>
                  <span>
                    <b>{r.filename}</b>
                    <small>{new Date(r.created_at).toLocaleString()}</small>
                  </span>
                </span>
              </td>
              <td><span className="db-label"><Database size={14}/>{r.database_type}</span></td>
              <td>{r.total_records.toLocaleString()}</td>
              <td>{r.inserted_records.toLocaleString()}</td>
              <td>{r.execution_time}s</td>
              <td><span className={`run-status ${r.status}`}>{r.status}</span></td>
              <td className="run-actions">
                <Link className="row-action" to={`/results/${r.id}`} aria-label="View run" title="View run">
                  <ArrowRight size={16}/>
                </Link>

                {onDelete && (
                  <button
                    className="row-action delete-action"
                    type="button"
                    aria-label={`Delete execution ${r.filename}`}
                    title="Delete execution"
                    disabled={deletingId === r.id}
                    onClick={() => onDelete(r)}
                  >
                    {deletingId === r.id ? <span className="spinner tiny"/> : <Trash2 size={15}/>}
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// Database credentials remain in temporary component state.
function emptyCredentials(database) {
  return {
    host: '127.0.0.1',
    port: database === 'postgresql' ? '5432' : '3306',
    database: '',
    username: '',
    password: ''
  }
}

function useDatabaseConnection(initialDatabase = 'sqlite') {
  const [database, setDatabase] = useState(initialDatabase)
  const [custom, setCustom] = useState(false)
  const [credentials, setCredentials] = useState(() => emptyCredentials(initialDatabase))
  const [testing, setTesting] = useState(false)
  const [message, setMessage] = useState(null)

  function selectDatabase(value) {
    setDatabase(value)
    setCustom(false)
    setCredentials(emptyCredentials(value))
    setMessage(null)
  }

  function selectMode(value) {
    setCustom(value)
    setCredentials(emptyCredentials(database))
    setMessage(null)
  }

  function updateCredential(key, value) {
    setCredentials(current => ({ ...current, [key]: value }))
    setMessage(null)
  }

  const port = Number(credentials.port)

  const valid = /^[a-zA-Z0-9_]+$/.test(credentials.database.trim())
    && Number.isInteger(port)
    && port >= 1
    && port <= 65535
    && Boolean(credentials.username.trim())
    && Boolean(credentials.password)

  const connected = message?.status === 'connected'

  function payload() {
    return {
      database,
      ...(custom && database !== 'sqlite' ? {
        credentials: {
          host: credentials.host,
          port,
          database: credentials.database.trim(),
          username: credentials.username.trim(),
          password: credentials.password
        }
      } : {})
    }
  }

  async function test() {
    if (testing || (custom && !valid)) return

    setTesting(true)
    setMessage(null)

    try {
      const result = await request('/databases/test', {
        method: 'POST',
        body: JSON.stringify(payload())
      })

      setMessage(result.status === 'connected'
        ? { status: 'connected', message: 'Connection successful' }
        : { status: 'unavailable', message: 'Connection failed. Check your database settings.' })
    } catch {
      setMessage({
        status: 'unavailable',
        message: 'Connection failed. Check your database settings and make sure the server is running.'
      })
    } finally {
      setTesting(false)
    }
  }

  return {
    database,
    selectDatabase,
    custom,
    selectMode,
    credentials,
    updateCredential,
    testing,
    valid,
    connected,
    message,
    test,
    payload
  }
}

function DatabaseConnectionForm({ connection, disabled = false }) {
  const {
    database,
    custom,
    selectMode,
    credentials,
    updateCredential,
    testing,
    valid,
    message,
    test
  } = connection

  const locked = disabled || testing

  return (
    <div style={{ marginTop: 16 }}>
      {database !== 'sqlite' && (
        <>
          <label className="field-label">
            CONNECTION TYPE
            <select
              value={custom ? 'custom' : 'configured'}
              disabled={locked}
              onChange={e => selectMode(e.target.value === 'custom')}
            >
              <option value="configured">Use configured database</option>
              <option value="custom">Use my database</option>
            </select>
          </label>

          {custom && (
            <div className="form-grid" style={{ marginTop: 16 }}>
              <label className="field-label">
                HOST
                <select
                  value={credentials.host}
                  disabled={locked}
                  onChange={e => updateCredential('host', e.target.value)}
                >
                  <option value="127.0.0.1">127.0.0.1</option>
                  <option value="localhost">localhost</option>
                </select>
              </label>

              <label className="field-label">
                PORT
                <input
                  type="number"
                  min="1"
                  max="65535"
                  value={credentials.port}
                  disabled={locked}
                  onChange={e => updateCredential('port', e.target.value)}
                />
              </label>

              <label className="field-label">
                DATABASE NAME
                <input
                  value={credentials.database}
                  disabled={locked}
                  autoComplete="off"
                  placeholder="etl_studio"
                  onChange={e => updateCredential('database', e.target.value)}
                />
              </label>

              <label className="field-label">
                DATABASE USERNAME
                <input
                  value={credentials.username}
                  disabled={locked}
                  autoComplete="off"
                  placeholder={database === 'mysql' ? 'MySQL username' : 'PostgreSQL username'}
                  onChange={e => updateCredential('username', e.target.value)}
                />
              </label>

              <label className="field-label">
                DATABASE PASSWORD
                <input
                  type="password"
                  value={credentials.password}
                  disabled={locked}
                  autoComplete="new-password"
                  placeholder="Database password"
                  onChange={e => updateCredential('password', e.target.value)}
                />
              </label>
            </div>
          )}

          {custom && (
            <div className="isolation-note">
              <ShieldCheck size={16}/>
              <span>
                Use an existing database and its login details. These settings are sent to the backend for this session's requests and are not saved by this frontend.
              </span>
            </div>
          )}
        </>
      )}

      <div className="connection-footer" style={{ marginTop: 12, flexWrap: 'wrap' }}>
        {message && (
          <span role="status" className={message.status === 'connected' ? 'test-ok' : 'test-error'}>
            {message.message}
          </span>
        )}

        <button
          type="button"
          className="button button-secondary"
          disabled={locked || (custom && !valid)}
          onClick={test}
        >
          {testing ? <span className="spinner small"/> : <Settings2 size={15}/>}
          Test connection
        </button>
      </div>
    </div>
  )
}

function Pipeline() {
  const [file, setFile] = useState(null)
  const [table, setTable] = useState('')
  const [drag, setDrag] = useState(false)
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const connection = useDatabaseConnection()

  const {
    database,
    custom,
    connected,
    testing,
    selectDatabase,
    payload
  } = connection

  const canRun = Boolean(file) && !busy && !testing && (!custom || connected)

  async function choose(f) {
    if (!f || busy || testing) return

    setError('')
    setPreview(null)

    if (!f.name.toLowerCase().endsWith('.csv')) {
      setFile(null)
      setError('Choose a CSV file to continue.')
      return
    }

    if (f.size > 25 * 1024 * 1024) {
      setFile(null)
      setError('This file is larger than the 25 MB limit.')
      return
    }

    setFile(f)
    setBusy(true)

    try {
      const form = new FormData()
      form.append('file', f)

      setPreview(await request('/preview', {
        method: 'POST',
        body: form
      }))
    } catch (e) {
      setError(e.message)
      setFile(null)
    } finally {
      setBusy(false)
    }
  }

  async function run() {
    if (!canRun) return

    setBusy(true)
    setError('')

    try {
      const form = new FormData()

      form.append('file', file)
      form.append('database', database)

      if (custom) {
        form.append('credentials', JSON.stringify(payload().credentials))
      }

      if (table.trim()) {
        form.append('table_name', table.trim())
      }

      const result = await request('/etl/run', {
        method: 'POST',
        body: form
      })

      navigate(`/results/${result.execution_id}`, {
        state: { result }
      })
    } catch (e) {
      setError(custom
        ? 'Pipeline failed. Check the database settings and try again.'
        : e.message)
    } finally {
      setBusy(false)
    }
  }

  const rows = preview?.preview || []

  return (
    <>
      <PageHeading
        eyebrow="DATA INGESTION"
        title="New pipeline"
        subtitle="Upload a CSV, review its profile, and load validated records."
      />

      <div className="pipeline-layout">
        <div className="pipeline-main">

          <section className="panel pipeline-panel">
            <div className="step-head">
              <span className="step-number">01</span>
              <div>
                <h2>Choose a source file</h2>
                <p>CSV files up to 25 MB · UTF-8, tab, comma, semicolon or pipe delimited</p>
              </div>
            </div>

            <label
              className={`dropzone ${drag ? 'drag-over' : ''} ${file ? 'has-file' : ''}`}
              onDragOver={e => {
                e.preventDefault()
                setDrag(true)
              }}
              onDragLeave={() => setDrag(false)}
              onDrop={e => {
                e.preventDefault()
                setDrag(false)
                choose(e.dataTransfer.files[0])
              }}
            >
              <input
                type="file"
                disabled={busy || testing}
                accept=".csv,text/csv"
                onChange={e => choose(e.target.files[0])}
              />

              <span className="upload-icon"><UploadCloud size={23}/></span>

              <b>{file ? file.name : 'Drop your CSV here'}</b>

              <span>
                {file
                  ? `${(file.size / 1024).toFixed(1)} KB · Ready to profile`
                  : 'or browse your files'}
              </span>

              {!file && <span className="browse-button">Browse files</span>}
            </label>

            {busy && file && (
              <div className="inline-loading">
                <span className="spinner small"/> Profiling file…
              </div>
            )}
          </section>

          <section className="panel pipeline-panel">
            <div className="step-head">
              <span className="step-number">02</span>
              <div>
                <h2>Configure destination</h2>
                <p>Choose a database target and table</p>
              </div>
            </div>

            <div className="form-grid">
              <label className="field-label">
                DATABASE
                <select
                  value={database}
                  disabled={busy || testing}
                  onChange={e => selectDatabase(e.target.value)}
                >
                  <option value="sqlite">SQLite · Local development</option>
                  <option value="mysql">MySQL</option>
                  <option value="postgresql">PostgreSQL</option>
                </select>
              </label>

              <label className="field-label">
                TABLE NAME <span className="optional">OPTIONAL</span>
                <input
                  value={table}
                  disabled={busy || testing}
                  onChange={e => setTable(e.target.value)}
                  placeholder={file
                    ? file.name.replace(/\.csv$/i, '').toLowerCase().replace(/[^a-z0-9]+/g, '_')
                    : 'Use the filename'}
                />
              </label>
            </div>

            {database !== 'sqlite' && (
              <DatabaseConnectionForm connection={connection} disabled={busy}/>
            )}

            <div className="isolation-note">
              <ShieldCheck size={16}/>
              <span>
                Records are written to a private user namespace. Matching rows are skipped when a file is run again.
              </span>
            </div>
          </section>

          <div className="pipeline-actions">
            {custom && !connected && !error && (
              <span>Test your database connection before running the pipeline.</span>
            )}

            {error && (
              <span className="form-error">
                <AlertCircle size={15}/>{error}
              </span>
            )}

            <button
              className="button button-primary run-button"
              disabled={!canRun}
              onClick={run}
            >
              {busy
                ? <><span className="spinner small light"/> Processing pipeline…</>
                : <><Play size={15} fill="currentColor"/> Run ETL pipeline</>}
            </button>
          </div>
        </div>

        <aside className="pipeline-side">
          <section className="panel profile-panel">
            <div className="panel-title-row">
              <div>
                <h2>Source profile</h2>
                <p>File structure and quality signals</p>
              </div>
              <Sparkles size={17} className="profile-spark"/>
            </div>

            {!preview ? (
              <div className="profile-empty">
                <span><BarChart3 size={20}/></span>
                <b>Profile appears here</b>
                <small>Choose a CSV file to inspect columns, missing values, and duplicates before ingestion.</small>
              </div>
            ) : (
              <>
                <div className="profile-summary">
                  <div>
                    <b>{preview.profile.total_records.toLocaleString()}</b>
                    <span>rows</span>
                  </div>
                  <div>
                    <b>{preview.profile.total_columns}</b>
                    <span>columns</span>
                  </div>
                  <div>
                    <b>{preview.profile.duplicate_records}</b>
                    <span>duplicates</span>
                  </div>
                </div>

                <div className="column-list">
                  {preview.profile.columns.map(c => (
                    <div className="column-item" key={c.name}>
                      <span className="column-type">
                        {c.inferred_type === 'integer' || c.inferred_type === 'number' ? '123' : 'Aa'}
                      </span>

                      <span className="column-name">
                        {c.name}
                        <small>{c.inferred_type} · {c.unique_count} unique</small>
                      </span>

                      {c.missing_count > 0 && (
                        <span className="missing-badge">{c.missing_count} missing</span>
                      )}
                    </div>
                  ))}
                </div>

                {preview.quality_issues.length > 0 && (
                  <div className="quality-issues">
                    <b>Quality signals</b>
                    {preview.quality_issues.slice(0, 4).map(x => (
                      <span key={x}><AlertCircle size={13}/>{x}</span>
                    ))}
                  </div>
                )}
              </>
            )}
          </section>
        </aside>
      </div>

      {preview && (
        <section className="panel preview-panel">
          <div className="panel-title-row">
            <div>
              <h2>Data preview</h2>
              <p>Showing up to 5 source records</p>
            </div>
            <span className="quiet-badge">Source data</span>
          </div>
          <DataTable columns={preview.columns} rows={rows.slice(0, 5)}/>
        </section>
      )}
    </>
  )
}

function DataTable({ columns = [], rows = [], reason = false }) {
  if (!rows.length) {
    return <div className="table-empty">No records in this section.</div>
  }

  const cols = columns.length ? columns : Object.keys(rows[0])

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {cols.map(c => <th key={c}>{c.replaceAll('_', ' ')}</th>)}
            {reason && <th>rejection reason</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {cols.map(c => (
                <td key={c}>
                  {r[c] === '' || r[c] == null
                    ? <span className="null-value">NULL</span>
                    : String(r[c])}
                </td>
              ))}
              {reason && <td className="reason-cell">{r.rejection_reason}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Results() {
  const { runId } = useParams()
  const [data, setData] = useState(null)
  const [tab, setTab] = useState('cleaned')
  const [error, setError] = useState('')

  useEffect(() => {
    request(`/results/${runId}`).then(setData).catch(e => setError(e.message))
  }, [runId])

  if (error) {
    return (
      <>
        <PageHeading eyebrow="EXECUTION" title="Execution results"/>
        <div className="error-banner"><AlertCircle size={17}/>{error}</div>
      </>
    )
  }

  if (!data) {
    return <div className="panel-loading"><div className="spinner"/> Loading results…</div>
  }

  const selected = tab === 'cleaned' ? data.cleaned_preview : data.rejected_preview
  const columns = selected?.length ? Object.keys(selected[0]).filter(k => k !== 'rejection_reason') : []

  async function download(kind) {
    try {
      const response = await fetch(`${API}/download/${runId}/${kind}`, {
        credentials: 'include'
      })

      if (!response.ok) throw new Error('Download unavailable.')

      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')

      a.href = url
      a.download = `${runId}-${kind}.${kind === 'report' ? 'json' : 'csv'}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e.message)
    }
  }

  const quality = data.data_quality_metrics || {}

  return (
    <>
      <PageHeading
        eyebrow="EXECUTION RESULTS"
        title="Pipeline complete"
        subtitle={data.input_filename}
        action={<span className={`run-status large ${data.execution_status}`}>{data.execution_status}</span>}
      />

      <div className="result-meta">
        <span>
          <span className="meta-label">RUN ID</span>
          <code>{data.execution_id}</code>
        </span>
        <span>
          <span className="meta-label">DESTINATION</span>
          <b>{data.selected_database} · {data.table_name}</b>
        </span>
        <span>
          <span className="meta-label">DURATION</span>
          <b>{data.execution_duration}s</b>
        </span>
      </div>

      {data.error && <div className="error-banner"><AlertCircle size={16}/>{data.error}</div>}

      <div className="stats-grid result-stats">
        <StatCard label="Input records" value={data.total_records} hint="Rows read from source" icon={Files}/>
        <StatCard label="Records inserted" value={data.inserted_records} hint={`${data.existing_records_skipped} already existed`} icon={Database} tone="green"/>
        <StatCard label="Rejected" value={data.rejected_records} hint="Quarantined with reasons" icon={AlertCircle} tone="amber"/>
        <StatCard label="Duplicates removed" value={data.duplicates_removed} hint="Repeated rows in this file" icon={ShieldCheck} tone="purple"/>
      </div>

      <section className="panel comparison-panel">
        <div className="panel-title-row">
          <div>
            <h2>Before and after</h2>
            <p>Measured changes from the source profile</p>
          </div>
          <span className="quiet-badge">
            <Gauge size={13}/> {data.total_records ? Math.round(100 * data.valid_records / data.total_records) : 0}% valid
          </span>
        </div>

        <div className="comparison-grid">
          <div>
            <span>Original records</span>
            <b>{data.total_records}</b>
          </div>
          <div>
            <span>Valid after cleansing</span>
            <b>{data.valid_records}</b>
          </div>
          <div>
            <span>Missing values · before → after</span>
            <b>{data.missing_values_before} → {data.missing_values_after}</b>
          </div>
          <div>
            <span>Completeness change</span>
            <b>
              {quality.completeness_before_percent ?? 0}% → {quality.completeness_after_percent ?? 0}%
              ({(quality.completeness_improvement_percentage_points ?? 0) > 0 ? '+' : ''}{quality.completeness_improvement_percentage_points ?? 0} pp)
            </b>
          </div>
          <div>
            <span>Database load</span>
            <b>{data.inserted_records} inserted · {data.existing_records_skipped} skipped</b>
          </div>
        </div>
      </section>

      <section className="panel records-panel">
        <div className="panel-title-row records-heading">
          <div>
            <h2>Processed records</h2>
            <p>Preview of records from this execution</p>
          </div>

          <div className="record-tools">
            <div className="tabs">
              <button className={tab === 'cleaned' ? 'selected' : ''} onClick={() => setTab('cleaned')}>
                Cleaned <span>{data.valid_records}</span>
              </button>
              <button className={tab === 'rejected' ? 'selected' : ''} onClick={() => setTab('rejected')}>
                Rejected <span>{data.rejected_records}</span>
              </button>
            </div>

            <button className="button button-secondary download-button" onClick={() => download(tab)}>
              <ArrowDownToLine size={15}/> Download {tab}
            </button>

            <button className="button button-secondary download-button report-download" onClick={() => download('report')}>
              Summary report
            </button>
          </div>
        </div>

        {selected?.length
          ? <DataTable columns={columns} rows={selected.slice(0, 100)} reason={tab === 'rejected'}/>
          : <Empty title={`No ${tab} records`} text="This execution did not produce records in this category."/>}

        {tab === 'rejected' && Object.keys(data.rejection_reasons || {}).length > 0 && (
          <div className="rejection-breakdown">
            <b>Rejection reasons</b>
            {Object.entries(data.rejection_reasons).map(([k, v]) => (
              <span key={k}>{k}<b>{v}</b></span>
            ))}
          </div>
        )}
      </section>
    </>
  )
}

function History() {
  const [rows, setRows] = useState([])
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [deletingId, setDeletingId] = useState(null)

  useEffect(() => {
    request(`/history?q=${encodeURIComponent(query)}&status=${encodeURIComponent(status)}`)
      .then(x => setRows(x.items))
      .catch(e => setError(e.message))
  }, [query, status])

  async function deleteRun(run) {
    if (!window.confirm(`Delete the execution history and saved files for "${run.filename}"? Records already loaded into the destination database will remain.`)) return

    setError('')
    setDeletingId(run.id)

    try {
      await request(`/history/${run.id}`, { method: 'DELETE' })
      setRows(current => current.filter(item => item.id !== run.id))
    } catch (e) {
      setError(e.message)
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="PIPELINE ACTIVITY"
        title="Execution history"
        subtitle="Review and open your previous ingestion runs."
        action={<Link className="button button-primary" to="/pipeline"><Plus size={16}/> New pipeline</Link>}
      />

      <section className="panel history-panel">
        <div className="history-filters">
          <label className="search-field">
            <Search size={16}/>
            <input placeholder="Search filenames" value={query} onChange={e => setQuery(e.target.value)}/>
          </label>

          <select value={status} onChange={e => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            <option value="success">Successful</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {error && <div className="error-banner">{error}</div>}

        {rows.length
          ? <RunTable rows={rows} onDelete={deleteRun} deletingId={deletingId}/>
          : <Empty title="No matching executions" text={query || status ? 'Try clearing your filters.' : 'Your past runs will be listed here.'}/>}
      </section>
    </>
  )
}

function ConnectionCard({ db }) {
  const connection = useDatabaseConnection(db.id)

  const descriptions = {
    sqlite: 'Local file-based database. Ready to use with no additional setup.',
    mysql: 'Connect to the configured MySQL server or enter your own local database details.',
    postgresql: 'Connect to the configured PostgreSQL server or enter your own local database details.'
  }

  return (
    <section className="panel connection-card">
      <div className="connection-top">
        <span className={`connection-logo ${db.id}`}><Database size={19}/></span>
        <span className={db.configured ? 'configured-label' : 'not-configured-label'}>
          <i/>{db.configured ? 'Configured' : 'Needs setup'}
        </span>
      </div>

      <h2>{db.name}</h2>
      <p>{descriptions[db.id]}</p>

      <DatabaseConnectionForm connection={connection}/>
    </section>
  )
}

function Connections() {
  const [items, setItems] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    request('/databases')
      .then(x => setItems(x.databases))
      .catch(() => setError('Could not load database connections.'))
  }, [])

  return (
    <>
      <PageHeading
        eyebrow="DESTINATIONS"
        title="Database connections"
        subtitle="Test the configured databases or your own local database details."
      />

      {error && <div className="error-banner"><AlertCircle size={17}/>{error}</div>}

      <div className="connection-grid">
        {items.map(db => <ConnectionCard key={db.id} db={db}/>)}
      </div>

      <div className="security-note">
        <ShieldCheck size={18}/>
        <div>
          <b>Connection details stay private</b>
          <span>
            Configured credentials stay in the backend. Your own details are not saved by this frontend. Enter them again in New pipeline to load a file.
          </span>
        </div>
      </div>
    </>
  )
}

function Profile() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <>
      <PageHeading
        eyebrow="ACCOUNT"
        title="Your profile"
        subtitle="Account details and session controls."
      />

      <section className="panel profile-detail">
        <Initials name={user?.full_name}/>

        <div className="profile-detail-main">
          <h2>{user?.full_name}</h2>
          <p>{user?.email}</p>
        </div>

        <div className="profile-facts">
          <div>
            <span>ACCOUNT CREATED</span>
            <b>{user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}</b>
          </div>

          <div>
            <span>ACCOUNT STATUS</span>
            <b className="active-account"><i/> Active</b>
          </div>
        </div>

        <button
          className="button button-secondary"
          onClick={async () => {
            await logout()
            navigate('/login')
          }}
        >
          <LogOut size={15}/> Sign out
        </button>
      </section>
    </>
  )
}

function AuthPage({ register = false }) {
  const auth = useAuth()
  const navigate = useNavigate()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const strength = password.length >= 15
    ? (/[A-Z]/.test(password) && /[a-z]/.test(password) && /\d/.test(password) && /[^A-Za-z0-9]/.test(password)
      ? 4
      : password.length >= 20 ? 3 : 2)
    : password.length ? 1 : 0

  async function submit(e) {
    e.preventDefault()
    setError('')
    setSuccess('')

    if (register && password !== confirm) {
      return setError('Passwords do not match.')
    }

    if (register && password.length < 15) {
      return setError('Use at least 15 characters for your password.')
    }

    setBusy(true)

    try {
      if (register) {
        await auth.register(name, email, password)
        setSuccess('Account created. You can sign in now.')
        setTimeout(() => navigate('/login'), 700)
      } else {
        await auth.login(email, password)
        navigate('/dashboard')
      }
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-orbit orbit-one"/>
      <div className="auth-orbit orbit-two"/>

      <div className="auth-left">
        <Brand/>

        <div className="auth-pitch">
          <div className="eyebrow">DATA IN MOTION, WITH CLARITY</div>

          <h1>Make every<br/>dataset <span>count.</span></h1>

          <p>
            Bring your data into focus with thoughtful profiling, reliable cleansing, and an ingestion flow you can trust.
          </p>

          <div className="auth-proof">
            <span><Check size={14}/> Built for careful data work</span>
            <span><ShieldCheck size={14}/> Private by design</span>
          </div>
        </div>

        <div className="auth-caption">
          ETL STUDIO <span>·</span> INTELLIGENT DATA INGESTION
        </div>
      </div>

      <div className="auth-right">
        <div className="auth-mobile-brand"><Brand/></div>

        <div className="auth-card">
          <div className="auth-card-heading">
            <div className="eyebrow">
              {register ? 'CREATE YOUR WORKSPACE' : 'WELCOME BACK'}
            </div>

            <h2>{register ? 'Create your account' : 'Sign in to ETL Studio'}</h2>

            <p>
              {register ? 'Your data workflows start here.' : 'Enter your details to access your workspace.'}
            </p>
          </div>

          <form onSubmit={submit}>
            {register && (
              <label className="auth-field">
                Full name
                <input
                  autoComplete="name"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="Your name"
                  required
                  minLength={2}
                />
              </label>
            )}

            <label className="auth-field">
              Email address
              <input
                type="email"
                autoComplete="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="you@example.com"
                required
              />
            </label>

            <label className="auth-field">
              Password
              <div className="password-wrap">
                <input
                  type={show ? 'text' : 'password'}
                  autoComplete={register ? 'new-password' : 'current-password'}
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder={register ? 'At least 15 characters' : 'Enter your password'}
                  required
                  minLength={register ? 15 : 1}
                />

                <button type="button" onClick={() => setShow(!show)}>
                  {show ? 'Hide' : 'Show'}
                </button>
              </div>
            </label>

            {register && (
              <>
                <div className="strength-wrap">
                  <div className="strength-bars">
                    {[1, 2, 3, 4].map(n => (
                      <i className={strength >= n ? `strength-${strength}` : ''} key={n}/>
                    ))}
                  </div>
                  <span>
                    {strength === 0 ? 'Use 15+ characters' : strength < 3 ? 'Keep going' : strength === 3 ? 'Good password' : 'Strong password'}
                  </span>
                </div>

                <label className="auth-field">
                  Confirm password
                  <input
                    type={show ? 'text' : 'password'}
                    autoComplete="new-password"
                    value={confirm}
                    onChange={e => setConfirm(e.target.value)}
                    placeholder="Enter your password again"
                    required
                    minLength={15}
                  />
                </label>
              </>
            )}

            {error && <div className="auth-error"><AlertCircle size={15}/>{error}</div>}
            {success && <div className="auth-success"><Check size={15}/>{success}</div>}

            <button className="button button-primary auth-submit" disabled={busy}>
              {busy
                ? <><span className="spinner small light"/> Please wait…</>
                : <>{register ? 'Create account' : 'Sign in'} <ArrowRight size={16}/></>}
            </button>
          </form>

          <div className="auth-switch">
            {register ? 'Already have an account?' : 'New to ETL Studio?'}{' '}
            <Link to={register ? '/login' : '/register'}>
              {register ? 'Sign in' : 'Create account'}
            </Link>
          </div>

          <div className="auth-security">
            <ShieldCheck size={15}/>
            <span>Your session is protected with secure, HttpOnly cookies.</span>
          </div>
        </div>

        <div className="auth-footnote">
          ETL Studio <span>·</span> Intelligent Data Ingestion and Processing Platform
        </div>
      </div>
    </main>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<PublicOnly><AuthPage/></PublicOnly>}/>
          <Route path="/register" element={<PublicOnly><AuthPage register/></PublicOnly>}/>
          <Route path="/*" element={<Protected><AppShell/></Protected>}/>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}