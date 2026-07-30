import { useEffect, useState } from 'react';
import { companiesApi } from '../../api';

export default function CompanySettings() {
  const [company, setCompany] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      setLoading(true);
      const res = await companiesApi.getSettings();
      setCompany(res.data);
    } catch (err) {
      console.error(err);
      setError('Failed to load company settings.');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      const res = await companiesApi.updateSettings({
        company_name: company.company_name,
        email: company.email,
        phone: company.phone,
        address: company.address,
        gst_number: company.gst_number,
      });
      setCompany(res.data);
      setSuccess('Company settings updated successfully.');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update company settings.');
    } finally {
      setSaving(false);
    }
  };

  const handleLogoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setError('');
    setSuccess('');
    setUploading(true);
    try {
      const res = await companiesApi.uploadLogo(file);
      setCompany(prev => ({ ...prev, logo: res.data.logo }));
      setSuccess('Logo uploaded successfully.');
    } catch (err) {
      console.error(err);
      setError('Failed to upload logo.');
    } finally {
      setUploading(false);
    }
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
        <div className="spinner" style={{ width: 32, height: 32 }} />
      </div>
    );
  }

  return (
    <div className="animate-fade">
      <div className="page-header">
        <div className="page-header-left">
          <h2>Company Profile</h2>
          <p>Configure details and branding for your tenant space</p>
        </div>
      </div>

      {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>⚠️ {error}</div>}
      {success && <div className="toast toast-success" style={{ marginBottom: 16 }}>✅ {success}</div>}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 280px', gap: 20 }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Profile Information</h3>
          </div>
          <form onSubmit={handleUpdate}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)', padding: 16 }}>
              <div className="form-group">
                <label className="form-label">Company Name</label>
                <input className="form-input" value={company?.company_name || ''}
                  onChange={e => setCompany({ ...company, company_name: e.target.value })} required />
              </div>

              <div className="form-group">
                <label className="form-label">Company Code (Cannot be changed)</label>
                <input className="form-input" value={company?.company_code || ''} disabled style={{ background: 'var(--color-surface-2)' }} />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                <div className="form-group">
                  <label className="form-label">Contact Email</label>
                  <input className="form-input" type="email" value={company?.email || ''}
                    onChange={e => setCompany({ ...company, email: e.target.value })} required />
                </div>
                <div className="form-group">
                  <label className="form-label">Contact Phone</label>
                  <input className="form-input" value={company?.phone || ''}
                    onChange={e => setCompany({ ...company, phone: e.target.value })} required />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Address</label>
                <textarea className="form-input" rows={3} value={company?.address || ''}
                  onChange={e => setCompany({ ...company, address: e.target.value })} />
              </div>

              <div className="form-group">
                <label className="form-label">GST Number (Optional)</label>
                <input className="form-input" value={company?.gst_number || ''}
                  onChange={e => setCompany({ ...company, gst_number: e.target.value.toUpperCase() })} />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 8 }}>
                <button className="btn btn-primary" type="submit" disabled={saving}>
                  {saving ? 'Saving...' : '💾 Save Settings'}
                </button>
              </div>
            </div>
          </form>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', padding: 24 }}>
            <h4 style={{ marginBottom: 16, width: '100%', borderBottom: '1px solid var(--color-border)', paddingBottom: 8 }}>Company Logo</h4>
            {company?.logo ? (
              <img src={company.logo} alt="Company Logo" style={{ width: 120, height: 120, objectFit: 'contain', borderRadius: 8, background: 'var(--color-surface-2)', padding: 8, marginBottom: 16 }} />
            ) : (
              <div style={{ width: 120, height: 120, borderRadius: 8, background: 'var(--color-surface-2)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '2.5rem', marginBottom: 16 }}>🏢</div>
            )}
            
            <label className={`btn btn-secondary btn-sm ${uploading ? 'disabled' : ''}`} style={{ cursor: 'pointer' }}>
              {uploading ? 'Uploading...' : '📁 Upload New Logo'}
              <input type="file" accept="image/*" onChange={handleLogoUpload} disabled={uploading} style={{ display: 'none' }} />
            </label>
          </div>

          <div className="card" style={{ padding: 16 }}>
            <h4 style={{ marginBottom: 12, borderBottom: '1px solid var(--color-border)', paddingBottom: 8 }}>Subscription Details</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: '0.85rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--color-text-muted)' }}>Plan:</span>
                <span style={{ fontWeight: 600, textTransform: 'capitalize', color: 'var(--color-primary)' }}>{company?.subscription_plan}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--color-text-muted)' }}>Max Technicians:</span>
                <span style={{ fontWeight: 600 }}>{company?.max_technicians}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--color-text-muted)' }}>Trial End:</span>
                <span style={{ fontWeight: 600 }}>{company?.trial_end_date}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
