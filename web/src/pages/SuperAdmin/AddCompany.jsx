import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi } from '../../api';

const initialForm = {
  company_name: '',
  company_code: '',
  email: '',
  phone: '',
  admin_full_name: '',
  admin_password: '',
  address: '',
  gst_number: '',
};

export default function AddCompany() {
  const navigate = useNavigate();
  const [form, setForm] = useState(initialForm);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const handleCompanyNameChange = (e) => {
    const val = e.target.value;
    const slug = val
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '-')
      .replace(/-+/g, '-')
      .replace(/^-|-$/g, '');

    setForm(prev => ({
      ...prev,
      company_name: val,
      company_code: prev.company_code ? prev.company_code : slug,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);

    try {
      await authApi.register(form);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to register company.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="animate-fade">
      <div className="page-header">
        <div className="page-header-left">
          <h2>Add New Company</h2>
          <p>Create a tenant account and its first company administrator.</p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={() => navigate('/')}>
          Back to Dashboard
        </button>
      </div>

      {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>{error}</div>}

      <div className="card" style={{ padding: 24, maxWidth: 900 }}>
        <form onSubmit={handleSubmit}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 16 }}>
            <div className="form-group">
              <label className="form-label">Company Name</label>
              <input
                className="form-input"
                placeholder="e.g. Acme Services"
                value={form.company_name}
                onChange={handleCompanyNameChange}
                required
                autoFocus
              />
            </div>

            <div className="form-group">
              <label className="form-label">Company Code (Unique identifier)</label>
              <input
                className="form-input"
                placeholder="e.g. acme"
                value={form.company_code}
                onChange={e => setForm({ ...form, company_code: e.target.value.toLowerCase().replace(/\s+/g, '-') })}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Admin Email</label>
              <input
                className="form-input"
                type="email"
                placeholder="e.g. admin@acme.com"
                value={form.email}
                onChange={e => setForm({ ...form, email: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Mobile Number</label>
              <input
                className="form-input"
                placeholder="e.g. +91 9999999999"
                value={form.phone}
                onChange={e => setForm({ ...form, phone: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Admin Full Name</label>
              <input
                className="form-input"
                placeholder="e.g. John Doe"
                value={form.admin_full_name}
                onChange={e => setForm({ ...form, admin_full_name: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Admin Password</label>
              <input
                className="form-input"
                type="password"
                placeholder="At least 6 chars"
                value={form.admin_password}
                onChange={e => setForm({ ...form, admin_password: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Address (Optional)</label>
              <input
                className="form-input"
                placeholder="Company address"
                value={form.address}
                onChange={e => setForm({ ...form, address: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label className="form-label">GST Number (Optional)</label>
              <input
                className="form-input"
                placeholder="GSTIN"
                value={form.gst_number}
                onChange={e => setForm({ ...form, gst_number: e.target.value.toUpperCase() })}
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 24 }}>
            <button className="btn btn-secondary" type="button" onClick={() => navigate('/')}>
              Cancel
            </button>
            <button className="btn btn-primary" type="submit" disabled={saving}>
              {saving ? 'Registering...' : 'Register Company'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
