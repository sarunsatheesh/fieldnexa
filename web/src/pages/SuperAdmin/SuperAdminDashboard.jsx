import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { superAdminApi } from '../../api';
import { MdSearch, MdFilterList, MdCheckCircle, MdError, MdCloudUpload } from 'react-icons/md';

export default function SuperAdminDashboard() {
  const navigate = useNavigate();
  const [metrics, setMetrics] = useState(null);
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [editingCompany, setEditingCompany] = useState(null);
  
  // Search & Filters state
  const [searchQuery, setSearchQuery] = useState('');
  const [planFilter, setPlanFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const [limitsForm, setLimitsForm] = useState({
    subscription_plan: 'trial',
    max_technicians: 2,
    trial_end_date: '',
    is_active: true,
  });
  const [savingLimits, setSavingLimits] = useState(false);

  useEffect(() => {
    loadData();
  }, [planFilter, statusFilter]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError('');
      
      // Fetch metrics and companies list (with filters)
      const params = {};
      if (searchQuery.trim()) params.search = searchQuery.trim();
      if (planFilter) params.plan = planFilter;
      if (statusFilter) params.status = statusFilter;

      const [metricsRes, companiesRes] = await Promise.all([
        superAdminApi.dashboard(),
        superAdminApi.companies(params),
      ]);
      
      setMetrics(metricsRes.data);
      setCompanies(companiesRes.data);
    } catch (err) {
      console.error(err);
      setError('Failed to fetch Super Admin data.');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    loadData();
  };

  const handleClearFilters = () => {
    setSearchQuery('');
    setPlanFilter('');
    setStatusFilter('');
  };

  const handleToggleStatus = async (e, companyId, currentStatus) => {
    e.stopPropagation(); // Prevent row click navigation
    setError('');
    setSuccess('');
    try {
      await superAdminApi.updateStatus(companyId, !currentStatus);
      setSuccess(`Company status updated successfully.`);
      await loadData();
    } catch (err) {
      console.error(err);
      setError('Failed to update company status.');
    }
  };

  const handleOpenLimitsModal = (e, company) => {
    e.stopPropagation(); // Prevent row click navigation
    setEditingCompany(company);
    setLimitsForm({
      subscription_plan: company.subscription_plan || 'trial',
      max_technicians: company.max_technicians || 2,
      trial_end_date: company.trial_end_date || '',
      is_active: company.is_active !== undefined ? company.is_active : true,
    });
  };

  const handleSaveLimits = async (e) => {
    e.preventDefault();
    if (!editingCompany) return;
    setError('');
    setSuccess('');
    setSavingLimits(true);
    try {
      await superAdminApi.updateLimits(editingCompany.company_id, limitsForm);
      setSuccess('Subscription limits updated successfully.');
      setEditingCompany(null);
      await loadData();
    } catch (err) {
      console.error(err);
      setError('Failed to update subscription limits.');
    } finally {
      setSavingLimits(false);
    }
  };

  const isInactive14Days = (lastActivityStr) => {
    if (!lastActivityStr) return true; // No activity ever recorded counts as inactive
    try {
      const activityDate = new Date(lastActivityStr);
      const diffTime = Math.abs(new Date() - activityDate);
      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
      return diffDays >= 14;
    } catch {
      return false;
    }
  };

  const formatDateTime = (dtStr) => {
    if (!dtStr) return 'Never';
    try {
      return dtStr.slice(0, 16).replace('T', ' ');
    } catch {
      return dtStr;
    }
  };

  const handleWidgetClick = (statusValue) => {
    setStatusFilter(statusValue);
  };

  if (loading) {
    return (
      <div className="loading-center">
        <div className="spinner" />
        <span>Loading dashboard...</span>
      </div>
    );
  }

  return (
    <div className="animate-fade">
      <div className="page-header">
        <div className="page-header-left">
          <h2>SaaS Operations Dashboard</h2>
          <p>Global multi-tenant platform dashboard, subscriptions, and company health</p>
        </div>
        <div style={{ display: 'flex', gap: 12 }}>
          <button onClick={() => navigate('/super-admin/companies/new')} className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            ➕ Add Company
          </button>
          <button
            className="btn btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: 6 }}
            onClick={async () => {
              try {
                await superAdminApi.exportDownload('companies');
              } catch (err) {
                console.error(err);
                alert('Export failed. Please try again.');
              }
            }}
          >
            📥 Export Companies
          </button>
          <button
            className="btn btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: 6 }}
            onClick={async () => {
              try {
                await superAdminApi.exportDownload('trials');
              } catch (err) {
                console.error(err);
                alert('Export failed. Please try again.');
              }
            }}
          >
            📥 Export Trials
          </button>
          <button
            className="btn btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: 6 }}
            onClick={async () => {
              try {
                await superAdminApi.exportDownload('usage');
              } catch (err) {
                console.error(err);
                alert('Export failed. Please try again.');
              }
            }}
          >
            📊 Export Usage Report
          </button>
        </div>
      </div>

      {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>⚠️ {error}</div>}
      {success && <div className="toast toast-success" style={{ marginBottom: 16 }}>✅ {success}</div>}

      {/* Metrics Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 16, marginBottom: 24 }}>
        <div className="card" style={{ padding: 16, borderLeft: '4px solid var(--color-primary)' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Total / Paying</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0' }}>
            {metrics?.total_companies} <span style={{ fontSize: '1rem', fontWeight: 400, color: 'var(--color-text-muted)' }}>/ {metrics?.paying_companies} paying</span>
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Active platform accounts</div>
        </div>

        <div 
          className={`card clickable-card ${statusFilter === 'trial' ? 'card-selected' : ''}`} 
          onClick={() => handleWidgetClick('trial')}
          style={{ padding: 16, borderLeft: '4px solid var(--color-accent)', cursor: 'pointer', transition: 'all 0.2s' }}
        >
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Active Trials</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0' }}>{metrics?.active_trials}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Click to filter active trials</div>
        </div>

        <div 
          className={`card clickable-card ${statusFilter === 'expired_7_days' ? 'card-selected' : ''}`} 
          onClick={() => handleWidgetClick('expired_7_days')}
          style={{ padding: 16, borderLeft: '4px solid var(--color-warning)', cursor: 'pointer', transition: 'all 0.2s' }}
        >
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Expiring in 7 Days</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0' }}>{metrics?.expiring_7_days}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Click to filter expiring soon</div>
        </div>

        <div 
          className={`card clickable-card ${statusFilter === 'expired_today' ? 'card-selected' : ''}`} 
          onClick={() => handleWidgetClick('expired_today')}
          style={{ padding: 16, borderLeft: '4px solid #f59e0b', cursor: 'pointer', transition: 'all 0.2s' }}
        >
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Expiring Today</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0' }}>{metrics?.expiring_today}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Click to filter expiring today</div>
        </div>

        <div 
          className={`card clickable-card ${statusFilter === 'expired' ? 'card-selected' : ''}`} 
          onClick={() => handleWidgetClick('expired')}
          style={{ padding: 16, borderLeft: '4px solid var(--color-danger)', cursor: 'pointer', transition: 'all 0.2s' }}
        >
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Expired Trials</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0' }}>{metrics?.expired_trials}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Click to filter expired accounts</div>
        </div>
      </div>

      {/* SaaS Business Metrics Placeholders */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16, marginBottom: 24 }}>
        <div className="card" style={{ padding: 16, background: 'var(--color-surface-2)', border: '1px dashed var(--color-border)' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Monthly Revenue (MRR)</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0', color: 'var(--color-text-muted)' }}>₹0</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Placeholder (Razorpay Integration pending)</div>
        </div>
        <div className="card" style={{ padding: 16, background: 'var(--color-surface-2)', border: '1px dashed var(--color-border)' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Annual Revenue (ARR)</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0', color: 'var(--color-text-muted)' }}>₹0</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Placeholder (Payment History pending)</div>
        </div>
        <div className="card" style={{ padding: 16, background: 'var(--color-surface-2)', border: '1px dashed var(--color-border)' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Renewal Due (30d)</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0', color: 'var(--color-text-muted)' }}>₹0</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Placeholder (Invoicing pending)</div>
        </div>
        <div className="card" style={{ padding: 16, borderLeft: '4px solid var(--color-text-muted)' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Total Technicians</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, margin: '8px 0' }}>{metrics?.total_technicians}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Active tech logs platform-wide</div>
        </div>
      </div>

      {/* Search & Filters Row */}
      <div className="card" style={{ padding: 16, marginBottom: 24 }}>
        <form onSubmit={handleSearch} style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'center' }}>
          <div className="form-group" style={{ flex: 1, minWidth: 240, margin: 0 }}>
            <div style={{ position: 'relative' }}>
              <input 
                type="text" 
                className="form-input" 
                placeholder="Search by company name, code, or email..." 
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                style={{ paddingLeft: 36 }}
              />
              <MdSearch style={{ position: 'absolute', left: 12, top: 12, fontSize: '1.2rem', color: 'var(--color-text-muted)' }} />
            </div>
          </div>

          <div className="form-group" style={{ width: 150, margin: 0 }}>
            <select className="form-input" value={planFilter} onChange={e => setPlanFilter(e.target.value)}>
              <option value="">All Plans</option>
              <option value="trial">Trial</option>
              <option value="starter">Starter</option>
              <option value="growth">Growth</option>
              <option value="enterprise">Enterprise</option>
            </select>
          </div>

          <div className="form-group" style={{ width: 180, margin: 0 }}>
            <select className="form-input" value={statusFilter} onChange={e => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="active">Active</option>
              <option value="suspended">Suspended</option>
              <option value="trial">Active Trials</option>
              <option value="expired">Expired Trials</option>
              <option value="expired_today">Expiring Today</option>
              <option value="expired_7_days">Expiring in 7 Days</option>
            </select>
          </div>

          <button type="submit" className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <MdFilterList /> Filter
          </button>

          {(searchQuery || planFilter || statusFilter) && (
            <button type="button" className="btn btn-secondary" onClick={handleClearFilters}>
              Reset
            </button>
          )}
        </form>
      </div>

      {/* Companies List */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Registered Companies</h3>
        </div>
        <div className="table-wrapper">
          <table className="table table-hover">
            <thead>
              <tr>
                <th>Logo</th>
                <th>Company Info</th>
                <th>Code</th>
                <th>Contact</th>
                <th>Plan Details</th>
                <th>Usage & Health</th>
                <th>Latest Activity</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {companies.map(comp => {
                const isInactive = isInactive14Days(comp.last_activity);
                return (
                  <tr 
                    key={comp.company_id} 
                    onClick={() => navigate(`/super-admin/company/${comp.company_id}`)}
                    style={{ cursor: 'pointer' }}
                  >
                    <td>
                      {comp.logo ? (
                        <img src={comp.logo} alt="" style={{ width: 32, height: 32, objectFit: 'contain', background: 'var(--color-surface-2)', borderRadius: 4 }} />
                      ) : (
                        <div style={{ width: 32, height: 32, borderRadius: 4, background: 'var(--color-surface-2)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.9rem' }}>🏢</div>
                      )}
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{comp.company_name}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
                        Created: {comp.created_at?.split('T')[0]}
                      </div>
                    </td>
                    <td style={{ fontFamily: 'monospace', fontSize: '0.85rem' }}>{comp.company_code}</td>
                    <td>
                      <div style={{ fontSize: '0.85rem' }}>{comp.email}</div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)' }}>{comp.phone}</div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                        <span className={`badge badge-${comp.subscription_plan === 'trial' ? 'warning' : 'primary'}`} style={{ textTransform: 'capitalize' }}>
                          {comp.subscription_plan}
                        </span>
                        <span className={`badge badge-${comp.is_active ? 'active' : 'inactive'}`}>
                          {comp.is_active ? 'Active' : 'Suspended'}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>Ends: {comp.trial_end_date}</div>
                    </td>
                    <td>
                      <div style={{ fontSize: '0.85rem' }}>Tech Limit: <strong>{comp.max_technicians}</strong></div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)' }}>
                        Active Techs: {comp.active_technicians} | Jobs: {comp.jobs_created}
                      </div>
                      {isInactive && comp.is_active && (
                        <div style={{ marginTop: 4 }}>
                          <span className="badge badge-warning" style={{ fontSize: '0.7rem', padding: '1px 6px' }}>
                            ⚠️ Inactive 14+ days
                          </span>
                        </div>
                      )}
                    </td>
                    <td>
                      <div style={{ fontSize: '0.85rem' }}>
                        Login: <span style={{ color: 'var(--color-text-secondary)' }}>{formatDateTime(comp.last_login)}</span>
                      </div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)' }}>
                        Activity: <span>{formatDateTime(comp.last_activity)}</span>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 8 }}>
                        <button className="btn btn-secondary btn-sm" onClick={(e) => handleOpenLimitsModal(e, comp)}>
                          ⚙️ Plan/Limits
                        </button>
                        <button 
                          className={`btn btn-sm ${comp.is_active ? 'btn-danger' : 'btn-success'}`}
                          onClick={(e) => handleToggleStatus(e, comp.company_id, comp.is_active)}
                        >
                          {comp.is_active ? '🛑 Suspend' : '✅ Activate'}
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {companies.length === 0 && (
            <div className="empty-state" style={{ padding: 40, textAlign: 'center' }}>
              <p>No companies match the selected search criteria.</p>
            </div>
          )}
        </div>
      </div>

      {/* Edit Limits / Plan Modal */}
      {editingCompany && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div className="card" style={{ width: 450, padding: 24, boxShadow: 'var(--shadow-lg)' }}>
            <h3 style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
              ⚙️ Manage Plan & Limits: {editingCompany.company_name}
            </h3>
            <form onSubmit={handleSaveLimits}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div className="form-group">
                  <label className="form-label">Subscription Plan</label>
                  <select 
                    className="form-input" 
                    value={limitsForm.subscription_plan}
                    onChange={e => {
                      const selectedPlan = e.target.value;
                      let techLimit = limitsForm.max_technicians;
                      if (selectedPlan === 'trial') techLimit = 2;
                      else if (selectedPlan === 'starter') techLimit = 5;
                      else if (selectedPlan === 'growth') techLimit = 15;
                      else if (selectedPlan === 'enterprise') techLimit = 100;
                      
                      setLimitsForm({ 
                        ...limitsForm, 
                        subscription_plan: selectedPlan,
                        max_technicians: techLimit
                      });
                    }}
                  >
                    <option value="trial">Trial</option>
                    <option value="starter">Starter</option>
                    <option value="growth">Growth</option>
                    <option value="enterprise">Enterprise</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Max Technicians Limit</label>
                  <input className="form-input" type="number" min={1} value={limitsForm.max_technicians}
                    onChange={e => setLimitsForm({ ...limitsForm, max_technicians: parseInt(e.target.value) || 2 })} required />
                </div>

                <div className="form-group">
                  <label className="form-label">Trial End Date (YYYY-MM-DD)</label>
                  <input className="form-input" placeholder="e.g. 2026-12-31" value={limitsForm.trial_end_date}
                    onChange={e => setLimitsForm({ ...limitsForm, trial_end_date: e.target.value })} required />
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 12 }}>
                  <button className="btn btn-secondary" type="button" onClick={() => setEditingCompany(null)}>Cancel</button>
                  <button className="btn btn-primary" type="submit" disabled={savingLimits}>
                    {savingLimits ? 'Saving...' : '💾 Save Changes'}
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}


    </div>
  );
}
