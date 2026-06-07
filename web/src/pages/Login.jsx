import { useState } from 'react';
import { useAuth } from '../context/useAuth';
import { Link } from 'react-router-dom';
import fieldNexaLogo from '../assets/fieldnexa-logo.png';

export default function Login() {
  const { login } = useAuth();
  const [form, setForm] = useState({ username: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(form.username, form.password);
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-bg-glow auth-bg-glow-1" />
      <div className="auth-bg-glow auth-bg-glow-2" />
      <div className="auth-card">
        <div className="auth-logo login-logo">
          <img className="auth-brand-logo" src={fieldNexaLogo} alt="FieldNexa" />
          <h1>âš¡ FieldNexa</h1>
          <p>Multi-Tenant Field Service Management</p>
        </div>
        {error && <div className="toast toast-error" style={{ marginBottom: 16 }}>âš ï¸ {error}</div>}
        <form onSubmit={handleSubmit}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
            <div className="form-group">
              <label className="form-label">Username</label>
              <input className="form-input" placeholder="Enter username or email" value={form.username}
                onChange={e => setForm({ ...form, username: e.target.value })} required autoFocus />
            </div>
            <div className="form-group">
              <label className="form-label">Password</label>
              <input className="form-input" type="password" placeholder="Enter password" value={form.password}
                onChange={e => setForm({ ...form, password: e.target.value })} required />
            </div>
            <button className="btn btn-primary btn-lg" type="submit" disabled={loading} style={{ marginTop: 8 }}>
              {loading ? <><div className="spinner" style={{ width: 16, height: 16 }} /> Logging in...</> : 'Login'}
            </button>
          </div>
        </form>
        <p style={{ marginTop: 16, textAlign: 'center', fontSize: '0.85rem' }}>
          New customer? <Link to="/register" style={{ color: 'var(--color-primary)', fontWeight: 600 }}>Register Company</Link>
        </p>
        <p style={{ marginTop: 24, textAlign: 'center', fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
          FieldNexa Multi-Tenant Field Service Management - Admin Web Portal
        </p>
      </div>
    </div>
  );
}
