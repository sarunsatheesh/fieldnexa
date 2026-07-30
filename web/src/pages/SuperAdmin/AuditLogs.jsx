import { useEffect, useState } from 'react';
import { superAdminApi } from '../../api';
import { MdSearch, MdList, MdRefresh } from 'react-icons/md';

export default function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadLogs();
  }, []);

  const loadLogs = async () => {
    try {
      setLoading(true);
      setError('');
      const res = await superAdminApi.auditLogs({ search: search.trim() || undefined });
      setLogs(res.data);
    } catch (err) {
      console.error(err);
      setError('Failed to fetch audit logs.');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    loadLogs();
  };

  const getActionLabelClass = (action) => {
    const act = String(action).toLowerCase();
    if (act.includes('create')) return 'badge-success';
    if (act.includes('suspend')) return 'badge-danger';
    if (act.includes('activate')) return 'badge-active';
    if (act.includes('impersonate') || act.includes('login_as')) return 'badge-primary';
    return 'badge-warning';
  };

  const formatActionName = (action) => {
    return String(action)
      .replace(/_/g, ' ')
      .replace(/\b\w/g, c => c.toUpperCase());
  };

  const formatDateTime = (dtStr) => {
    if (!dtStr) return 'N/A';
    try {
      return dtStr.slice(0, 16).replace('T', ' ');
    } catch {
      return dtStr;
    }
  };

  return (
    <div className="animate-fade">
      <div className="page-header">
        <div className="page-header-left">
          <h2>Audit Logs</h2>
          <p>Security trail of all Super Admin and tenant configuration changes</p>
        </div>
        <div>
          <button className="btn btn-secondary" onClick={loadLogs} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <MdRefresh /> Refresh
          </button>
        </div>
      </div>

      {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>⚠️ {error}</div>}

      {/* Search Bar */}
      <div className="card" style={{ padding: 16, marginBottom: 24 }}>
        <form onSubmit={handleSearch} style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
          <div className="form-group" style={{ flex: 1, margin: 0 }}>
            <div style={{ position: 'relative' }}>
              <input 
                type="text" 
                className="form-input" 
                placeholder="Search logs by action, company name, or username..." 
                value={search}
                onChange={e => setSearch(e.target.value)}
                style={{ paddingLeft: 36 }}
              />
              <MdSearch style={{ position: 'absolute', left: 12, top: 12, fontSize: '1.2rem', color: 'var(--color-text-muted)' }} />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            Filter
          </button>
          {search && (
            <button type="button" className="btn btn-secondary" onClick={() => { setSearch(''); setTimeout(loadLogs, 0); }}>
              Reset
            </button>
          )}
        </form>
      </div>

      {/* Logs Table */}
      <div className="card">
        <div className="card-header" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <MdList style={{ fontSize: '1.2rem', color: 'var(--color-primary)' }} />
          <h3 className="card-title">Security Event Logs</h3>
        </div>
        <div className="table-wrapper">
          <table className="table">
            <thead>
              <tr>
                <th>Event Action</th>
                <th>Target Company</th>
                <th>Triggered By</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={4} style={{ textAlign: 'center', padding: 40 }}>
                    <div className="spinner" style={{ width: 24, height: 24, margin: '0 auto' }} />
                  </td>
                </tr>
              ) : logs.map(log => (
                <tr key={log.log_id}>
                  <td>
                    <span className={`badge ${getActionLabelClass(log.action)}`} style={{ textTransform: 'capitalize' }}>
                      {formatActionName(log.action)}
                    </span>
                  </td>
                  <td>
                    {log.company_name ? (
                      <div>
                        <strong>{log.company_name}</strong>
                        <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', fontFamily: 'monospace' }}>
                          ID: {log.company_id}
                        </div>
                      </div>
                    ) : (
                      <span style={{ color: 'var(--color-text-muted)' }}>Platform Level</span>
                    )}
                  </td>
                  <td style={{ fontWeight: 600 }}>{log.username}</td>
                  <td>{formatDateTime(log.timestamp)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!loading && logs.length === 0 && (
            <div className="empty-state" style={{ padding: 40, textAlign: 'center' }}>
              <p>No audit logs matches the search filter.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
