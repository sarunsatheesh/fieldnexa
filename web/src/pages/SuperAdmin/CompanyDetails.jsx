import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { superAdminApi } from '../../api';
import { 
  MdArrowBack, MdBusiness, MdPerson, MdAssessment, 
  MdAccessTime, MdSecurity, MdHourglassEmpty, MdOutlineAutorenew 
} from 'react-icons/md';

export default function CompanyDetails() {
  const { companyId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  
  // Confirms / Modals state
  const [confirmAction, setConfirmAction] = useState(null); // { type: 'suspend' | 'activate' | 'impersonate' | 'extend', days: 7/15/30 }
  const [showPlanModal, setShowPlanModal] = useState(false);
  const [limitsForm, setLimitsForm] = useState({
    subscription_plan: 'trial',
    max_technicians: 2,
    trial_end_date: '',
    is_active: true
  });
  const [savingLimits, setSavingLimits] = useState(false);

  useEffect(() => {
    loadCompanyDetails();
  }, [companyId]);

  const loadCompanyDetails = async () => {
    try {
      setLoading(true);
      setError('');
      const res = await superAdminApi.getCompany(companyId);
      setData(res.data);
      setLimitsForm({
        subscription_plan: res.data.company.subscription_plan || 'trial',
        max_technicians: res.data.company.max_technicians || 2,
        trial_end_date: res.data.company.trial_end_date || '',
        is_active: res.data.company.is_active !== undefined ? res.data.company.is_active : true
      });
    } catch (err) {
      console.error(err);
      setError('Failed to load company details.');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleStatus = async (isActive) => {
    setError('');
    setSuccess('');
    try {
      await superAdminApi.updateStatus(companyId, isActive);
      setSuccess(`Company ${isActive ? 'activated' : 'suspended'} successfully.`);
      await loadCompanyDetails();
    } catch (err) {
      console.error(err);
      setError('Failed to update company status.');
    }
    setConfirmAction(null);
  };

  const handleExtendTrial = async (days) => {
    setError('');
    setSuccess('');
    try {
      await superAdminApi.extendTrial(companyId, days);
      setSuccess(`Trial successfully extended by +${days} days.`);
      await loadCompanyDetails();
    } catch (err) {
      console.error(err);
      setError('Failed to extend trial.');
    }
    setConfirmAction(null);
  };

  const handleSaveLimits = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSavingLimits(true);
    try {
      await superAdminApi.updateLimits(companyId, limitsForm);
      setSuccess('Subscription limits updated successfully.');
      setShowPlanModal(false);
      await loadCompanyDetails();
    } catch (err) {
      console.error(err);
      setError('Failed to update plan limits.');
    } finally {
      setSavingLimits(false);
    }
  };

  const handleImpersonate = async () => {
    setError('');
    try {
      const res = await superAdminApi.impersonate(companyId);
      const currentToken = localStorage.getItem('token');
      localStorage.setItem('super_admin_token', currentToken);
      localStorage.setItem('token', res.data.access_token);
      localStorage.removeItem('user'); // Force reload to pull impersonated profile
      window.location.href = '/';
    } catch (err) {
      console.error(err);
      setError('Impersonation failed.');
      setConfirmAction(null);
    }
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
        <div className="spinner" style={{ width: 32, height: 32 }} />
      </div>
    );
  }

  if (!data) {
    return (
      <div className="card text-center" style={{ padding: 40 }}>
        <p>Company details not found.</p>
        <button className="btn btn-primary" onClick={() => navigate('/')}>
          <MdArrowBack /> Back to Dashboard
        </button>
      </div>
    );
  }

  const { company, admin, usage, activity } = data;

  return (
    <div className="animate-fade">
      <div className="page-header">
        <div className="page-header-left">
          <button className="btn btn-secondary btn-sm" onClick={() => navigate('/')} style={{ marginBottom: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <MdArrowBack /> Back
          </button>
          <h2>{company.company_name}</h2>
          <p>Tenant Code: <code>{company.company_code}</code> | Status: 
            <span className={`badge badge-${company.is_active ? 'active' : 'inactive'}`} style={{ marginLeft: 8 }}>
              {company.is_active ? 'Active' : 'Suspended'}
            </span>
          </p>
        </div>
      </div>

      {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>⚠️ {error}</div>}
      {success && <div className="toast toast-success" style={{ marginBottom: 16 }}>✅ {success}</div>}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, marginBottom: 24 }}>
        {/* Company Info */}
        <div className="card" style={{ padding: 24 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
            <MdBusiness style={{ fontSize: '1.4rem', color: 'var(--color-primary)' }} />
            <h3 style={{ margin: 0 }}>Company Profile</h3>
          </div>
          <table className="details-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
            <tbody>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)', width: '40%' }}>Company Name:</td>
                <td style={{ padding: '8px 0', fontWeight: 'bold' }}>{company.company_name}</td>
              </tr>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Company Code:</td>
                <td style={{ padding: '8px 0', fontFamily: 'monospace' }}>{company.company_code}</td>
              </tr>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Subscription Plan:</td>
                <td style={{ padding: '8px 0' }}>
                  <span className={`badge badge-${company.subscription_plan === 'trial' ? 'warning' : 'primary'}`} style={{ textTransform: 'capitalize' }}>
                    {company.subscription_plan}
                  </span>
                </td>
              </tr>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Max Technicians:</td>
                <td style={{ padding: '8px 0', fontWeight: 'bold' }}>{company.max_technicians}</td>
              </tr>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Trial Period:</td>
                <td style={{ padding: '8px 0' }}>{company.trial_start_date} to {company.trial_end_date}</td>
              </tr>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>GST Number:</td>
                <td style={{ padding: '8px 0' }}>{company.gst_number || 'Not Configured'}</td>
              </tr>
              <tr>
                <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Created Date:</td>
                <td style={{ padding: '8px 0' }}>{company.created_at?.split('T')[0]}</td>
              </tr>
            </tbody>
          </table>
        </div>

        {/* Admin Contact Details */}
        <div className="card" style={{ padding: 24 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
            <MdPerson style={{ fontSize: '1.4rem', color: 'var(--color-accent)' }} />
            <h3 style={{ margin: 0 }}>Administrator Information</h3>
          </div>
          {admin ? (
            <table className="details-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
              <tbody>
                <tr>
                  <td style={{ padding: '8px 0', color: 'var(--color-text-muted)', width: '40%' }}>Admin Name:</td>
                  <td style={{ padding: '8px 0', fontWeight: 'bold' }}>{admin.name}</td>
                </tr>
                <tr>
                  <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Login Username/Email:</td>
                  <td style={{ padding: '8px 0' }}>{admin.email}</td>
                </tr>
                <tr>
                  <td style={{ padding: '8px 0', color: 'var(--color-text-muted)' }}>Contact Phone:</td>
                  <td style={{ padding: '8px 0' }}>{admin.phone}</td>
                </tr>
              </tbody>
            </table>
          ) : (
            <p style={{ color: 'var(--color-text-muted)' }}>No admin user configuration found for this tenant.</p>
          )}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.5fr 1fr', gap: 24, marginBottom: 24 }}>
        {/* Usage Statistics */}
        <div className="card" style={{ padding: 24 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
            <MdAssessment style={{ fontSize: '1.4rem', color: 'var(--color-primary)' }} />
            <h3 style={{ margin: 0 }}>Usage Statistics</h3>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
            <div style={{ padding: 12, background: 'var(--color-surface-2)', borderRadius: 6 }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>Technicians (Active/Total)</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 'bold', margin: '4px 0' }}>
                {usage.active_technicians} / {usage.total_technicians}
              </div>
            </div>
            <div style={{ padding: 12, background: 'var(--color-surface-2)', borderRadius: 6 }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>Total Customers</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 'bold', margin: '4px 0' }}>{usage.total_customers}</div>
            </div>
            <div style={{ padding: 12, background: 'var(--color-surface-2)', borderRadius: 6 }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>Total Jobs</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 'bold', margin: '4px 0' }}>{usage.total_jobs}</div>
            </div>
            <div style={{ padding: 12, background: 'var(--color-surface-2)', borderRadius: 6 }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>Attendance Logged</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 'bold', margin: '4px 0' }}>{usage.total_attendance_records}</div>
            </div>
            <div style={{ padding: 12, background: 'var(--color-surface-2)', borderRadius: 6 }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>Expenses Recorded</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 'bold', margin: '4px 0' }}>₹{usage.total_expenses.toFixed(2)}</div>
            </div>
          </div>
        </div>

        {/* Activity Information */}
        <div className="card" style={{ padding: 24 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
            <MdAccessTime style={{ fontSize: '1.4rem', color: 'var(--color-accent)' }} />
            <h3 style={{ margin: 0 }}>Activity Timestamps</h3>
          </div>
          <table className="details-table" style={{ width: '100%' }}>
            <tbody>
              <tr>
                <td style={{ padding: '6px 0', color: 'var(--color-text-muted)' }}>Last User Login:</td>
                <td style={{ padding: '6px 0', fontWeight: '500' }}>
                  {activity.last_login ? activity.last_login.replace('T', ' ').slice(0, 16) : 'Never'}
                </td>
              </tr>
              <tr>
                <td style={{ padding: '6px 0', color: 'var(--color-text-muted)' }}>Last API Request:</td>
                <td style={{ padding: '6px 0', fontWeight: '500' }}>
                  {activity.last_activity ? activity.last_activity.replace('T', ' ').slice(0, 16) : 'Never'}
                </td>
              </tr>
              <tr>
                <td style={{ padding: '6px 0', color: 'var(--color-text-muted)' }}>Last Job Created:</td>
                <td style={{ padding: '6px 0', fontWeight: '500' }}>{activity.last_job_created || 'Never'}</td>
              </tr>
              <tr>
                <td style={{ padding: '6px 0', color: 'var(--color-text-muted)' }}>Last Attendance:</td>
                <td style={{ padding: '6px 0', fontWeight: '500' }}>
                  {activity.last_attendance_submitted ? activity.last_attendance_submitted.replace('T', ' ').slice(0, 16) : 'Never'}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Quick Action Console */}
      <div className="card" style={{ padding: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
          <MdSecurity style={{ fontSize: '1.4rem', color: 'var(--color-primary)' }} />
          <h3 style={{ margin: 0 }}>Operations Action Console</h3>
        </div>
        
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
          {/* Activate/Suspend Actions */}
          {company.is_active ? (
            <button className="btn btn-danger" onClick={() => setConfirmAction({ type: 'suspend' })}>
              🛑 Suspend Company Account
            </button>
          ) : (
            <button className="btn btn-success" onClick={() => setConfirmAction({ type: 'activate' })}>
              ✅ Activate Company Account
            </button>
          )}

          {/* Plan modifications */}
          <button className="btn btn-secondary" onClick={() => setShowPlanModal(true)}>
            ⚙️ Modify Subscription & Limits
          </button>

          {/* Quick Extensions */}
          {company.subscription_plan === 'trial' && (
            <>
              <button className="btn btn-secondary" onClick={() => setConfirmAction({ type: 'extend', days: 7 })}>
                ➕ Extend Trial +7 Days
              </button>
              <button className="btn btn-secondary" onClick={() => setConfirmAction({ type: 'extend', days: 15 })}>
                ➕ Extend Trial +15 Days
              </button>
              <button className="btn btn-secondary" onClick={() => setConfirmAction({ type: 'extend', days: 30 })}>
                ➕ Extend Trial +30 Days
              </button>
            </>
          )}

          {/* Login as Admin Impersonation */}
          {company.is_active && (
            <button className="btn btn-primary" onClick={() => setConfirmAction({ type: 'impersonate' })}>
              🔑 Login As Company Admin
            </button>
          )}
        </div>
      </div>

      {/* Operations Confirmation Modals */}
      {confirmAction && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1100 }}>
          <div className="card animate-fade" style={{ width: 420, padding: 24, boxShadow: 'var(--shadow-lg)' }}>
            <h3 style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
              Confirm Operation
            </h3>
            
            {confirmAction.type === 'suspend' && (
              <p>Are you sure you want to <strong>suspend</strong> {company.company_name}? Active users from this tenant will immediately be blocked from logging in or using the FSM platform.</p>
            )}
            {confirmAction.type === 'activate' && (
              <p>Are you sure you want to <strong>activate</strong> {company.company_name}? This will restore access to their dashboard and operations.</p>
            )}
            {confirmAction.type === 'extend' && (
              <p>Are you sure you want to <strong>extend the trial period</strong> of {company.company_name} by <strong>+{confirmAction.days} days</strong>?</p>
            )}
            {confirmAction.type === 'impersonate' && (
              <p>You are about to launch a secure impersonation session to enter {company.company_name}'s portal. All changes made will be recorded under your administrator log. Proceed?</p>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 12, marginTop: 20 }}>
              <button className="btn btn-secondary" onClick={() => setConfirmAction(null)}>Cancel</button>
              {confirmAction.type === 'suspend' && (
                <button className="btn btn-danger" onClick={() => handleToggleStatus(false)}>🛑 Confirm Suspend</button>
              )}
              {confirmAction.type === 'activate' && (
                <button className="btn btn-success" onClick={() => handleToggleStatus(true)}>✅ Confirm Activate</button>
              )}
              {confirmAction.type === 'extend' && (
                <button className="btn btn-primary" onClick={() => handleExtendTrial(confirmAction.days)}>➕ Confirm Extension</button>
              )}
              {confirmAction.type === 'impersonate' && (
                <button className="btn btn-primary" onClick={handleImpersonate}>🔑 Enter Company</button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Plan Management / Limits Editor Modal */}
      {showPlanModal && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div className="card" style={{ width: 450, padding: 24, boxShadow: 'var(--shadow-lg)' }}>
            <h3 style={{ borderBottom: '1px solid var(--color-border)', paddingBottom: 12, marginBottom: 16 }}>
              ⚙️ Modify Subscription: {company.company_name}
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
                  <button className="btn btn-secondary" type="button" onClick={() => setShowPlanModal(false)}>Cancel</button>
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
