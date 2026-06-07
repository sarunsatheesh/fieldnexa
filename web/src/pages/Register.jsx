import { useState } from 'react';
import { useAuth } from '../context/useAuth';
import { Link } from 'react-router-dom';
import fieldNexaLogo from '../assets/fieldnexa-logo.png';

export default function Register() {
  const { register } = useAuth();
  const [form, setForm] = useState({
    company_name: '',
    company_code: '',
    email: '',
    phone: '',
    admin_full_name: '',
    admin_password: '',
    address: '',
    gst_number: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleCompanyNameChange = (e) => {
    const val = e.target.value;
    // Auto-generate code from company name if user hasn't typed in code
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
    setLoading(true);
    try {
      await register(form);
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Try a different company code or email.');
    } finally {
      setLoading(true); // Don't turn off loading as the page will redirect upon token update
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-bg-glow auth-bg-glow-1" />
      <div className="auth-bg-glow auth-bg-glow-2" />
      <div className="auth-card" style={{ maxWidth: 500, margin: '40px auto' }}>
        <div className="auth-logo register-logo">
          <img className="auth-brand-logo" src={fieldNexaLogo} alt="FieldNexa" />
          <h1>⚡ FieldNexa SaaS</h1>
          <p>Register Your Company Account</p>
        </div>
        {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>⚠️ {error}</div>}
        <form onSubmit={handleSubmit}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-3)' }}>
            
            <div className="form-group">
              <label className="form-label">Company Name</label>
              <input className="form-input" placeholder="e.g. Acme Services" value={form.company_name}
                onChange={handleCompanyNameChange} required autoFocus />
            </div>

            <div className="form-group">
              <label className="form-label">Company Code (Unique identifier)</label>
              <input className="form-input" placeholder="e.g. acme" value={form.company_code}
                onChange={e => setForm({ ...form, company_code: e.target.value.toLowerCase().replace(/\s+/g, '-') })} required />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-3)' }}>
              <div className="form-group">
                <label className="form-label">Admin Email</label>
                <input className="form-input" type="email" placeholder="e.g. admin@acme.com" value={form.email}
                  onChange={e => setForm({ ...form, email: e.target.value })} required />
              </div>
              <div className="form-group">
                <label className="form-label">Mobile Number</label>
                <input className="form-input" placeholder="e.g. +91 9999999999" value={form.phone}
                  onChange={e => setForm({ ...form, phone: e.target.value })} required />
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-3)' }}>
              <div className="form-group">
                <label className="form-label">Admin Full Name</label>
                <input className="form-input" placeholder="e.g. John Doe" value={form.admin_full_name}
                  onChange={e => setForm({ ...form, admin_full_name: e.target.value })} required />
              </div>
              <div className="form-group">
                <label className="form-label">Password</label>
                <input className="form-input" type="password" placeholder="At least 6 chars" value={form.admin_password}
                  onChange={e => setForm({ ...form, admin_password: e.target.value })} required />
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-3)' }}>
              <div className="form-group">
                <label className="form-label">Address (Optional)</label>
                <input className="form-input" placeholder="Company address" value={form.address}
                  onChange={e => setForm({ ...form, address: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">GST Number (Optional)</label>
                <input className="form-input" placeholder="GSTIN" value={form.gst_number}
                  onChange={e => setForm({ ...form, gst_number: e.target.value.toUpperCase() })} />
              </div>
            </div>

            <button className="btn btn-primary btn-lg" type="submit" disabled={loading} style={{ marginTop: 8 }}>
              {loading ? <><div className="spinner" style={{ width: 16, height: 16 }} /> Setting up your space...</> : '🚀 Register Company'}
            </button>
          </div>
        </form>
        <p style={{ marginTop: 24, textAlign: 'center', fontSize: '0.85rem' }}>
          Already have an account? <Link to="/" style={{ color: 'var(--color-primary)', fontWeight: 600 }}>Login here</Link>
        </p>
      </div>
    </div>
  );
}
