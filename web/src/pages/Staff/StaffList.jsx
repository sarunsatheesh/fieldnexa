import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { staffApi, usersApi } from '../../api';
import { MdAdd, MdEdit, MdDelete, MdLockReset, MdManageAccounts } from 'react-icons/md';
import { FaWhatsapp } from 'react-icons/fa';

const ROLE_OPTIONS = ['technician', 'manager', 'sales', 'admin'];

const emptyAccessForm = {
  username: '',
  password: '',
  role: 'technician',
  status: 'active',
};

export default function StaffList() {
  const navigate = useNavigate();
  const [staff, setStaff] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [accessStaff, setAccessStaff] = useState(null);
  const [accessForm, setAccessForm] = useState(emptyAccessForm);
  const [resetPassword, setResetPassword] = useState('');
  const [savingAccess, setSavingAccess] = useState(false);

  const usersByStaffId = useMemo(() => {
    const map = new Map();
    users.forEach((user) => {
      if (user.staff_id) map.set(user.staff_id, user);
    });
    return map;
  }, [users]);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [staffRes, usersRes] = await Promise.all([staffApi.list(), usersApi.list()]);
      setStaff(staffRes.data || []);
      setUsers(usersRes.data || []);
    } catch (e) {
      setError(getErrMsg(e, 'Failed to load staff'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const getErrMsg = (e, fallback) => {
    const detail = e?.response?.data?.detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
    if (detail && typeof detail === 'object') return JSON.stringify(detail);
    if (typeof e?.message === 'string' && e.message.trim()) return e.message;
    return fallback;
  };

  const deleteStaff = async (id) => {
    if (!confirm('Deactivate this staff member?')) return;
    await staffApi.delete(id);
    await fetchData();
  };

  const getWhatsAppLink = (phone) => {
    if (!phone) return null;
    const clean = String(phone).replace(/\D/g, '');
    if (!clean) return null;
    return `https://wa.me/${clean}`;
  };

  const openAccessModal = (staffMember) => {
    const linkedUser = usersByStaffId.get(staffMember.staff_id);
    setAccessStaff(staffMember);
    setResetPassword('');
    setError('');
    setAccessForm(linkedUser ? {
      username: linkedUser.username || '',
      password: '',
      role: linkedUser.role || 'technician',
      status: linkedUser.status || 'active',
    } : {
      username: (staffMember.email_id || staffMember.phone_number || staffMember.name || '')
        .toLowerCase()
        .replace(/\s/g, ''),
      password: '',
      role: 'technician',
      status: 'active',
    });
  };

  const closeAccessModal = () => {
    setAccessStaff(null);
    setAccessForm(emptyAccessForm);
    setResetPassword('');
    setSavingAccess(false);
  };

  const saveAccess = async () => {
    if (!accessStaff) return;
    const linkedUser = usersByStaffId.get(accessStaff.staff_id);
    if (!linkedUser && accessForm.password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }

    setSavingAccess(true);
    setError('');
    try {
      if (linkedUser) {
        await usersApi.update(linkedUser.user_id, {
          full_name: accessStaff.name,
          phone: accessStaff.phone_number,
          role: accessForm.role,
          status: accessForm.status,
          staff_id: accessStaff.staff_id,
        });
        if (resetPassword) {
          if (resetPassword.length < 8) throw new Error('New password must be at least 8 characters.');
          await usersApi.resetPassword(linkedUser.user_id, resetPassword);
        }
      } else {
        await usersApi.create({
          username: accessForm.username,
          password: accessForm.password,
          role: accessForm.role,
          full_name: accessStaff.name,
          phone: accessStaff.phone_number,
          staff_id: accessStaff.staff_id,
        });
      }
      closeAccessModal();
      await fetchData();
    } catch (e) {
      setError(getErrMsg(e, 'Failed to save login access'));
    } finally {
      setSavingAccess(false);
    }
  };

  const toggleAccess = async (user) => {
    if (!user) return;
    if (user.status === 'active') await usersApi.deactivate(user.user_id);
    else await usersApi.activate(user.user_id);
    await fetchData();
  };

  return (
    <div className="animate-fade">
      <div className="page-header">
        <div className="page-header-left">
          <h2>Staff & Login Access</h2>
          <p>{staff.filter(s => s.is_active).length} active staff members with app and portal access in one place</p>
        </div>
        <button className="btn btn-primary" onClick={() => navigate('/staff/new')}><MdAdd /> Add Staff</button>
      </div>

      {error && <div className="toast toast-error" style={{ marginBottom: 12 }}>{error}</div>}

      {loading ? <div className="loading-center"><div className="spinner" /></div> : (
        <div className="table-wrapper">
          <table className="table">
            <thead>
              <tr>
                <th>Staff</th>
                <th>Phone</th>
                <th>Skill</th>
                <th>Staff Status</th>
                <th>Login</th>
                <th>Role</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {staff.map((s) => {
                const linkedUser = usersByStaffId.get(s.staff_id);
                return (
                  <tr key={s.staff_id}>
                    <td>
                      <div style={{ fontWeight: 700 }}>{s.name}</div>
                      <div style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--color-accent)' }}>{s.staff_id}</div>
                    </td>
                    <td style={{ color: 'var(--color-text-secondary)' }}>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                        <span>{s.phone_number}</span>
                        {getWhatsAppLink(s.phone_number) && (
                          <a href={getWhatsAppLink(s.phone_number)} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm" style={{ padding: '2px 8px' }} aria-label="Open WhatsApp" title="WhatsApp">
                            <FaWhatsapp />
                          </a>
                        )}
                      </span>
                    </td>
                    <td>{s.skill || '-'}</td>
                    <td><span className={`badge badge-${s.is_active ? 'active' : 'inactive'}`}>{s.is_active ? 'Active' : 'Inactive'}</span></td>
                    <td>
                      {linkedUser ? (
                        <button className={`badge badge-${linkedUser.status === 'active' ? 'active' : 'inactive'}`} onClick={() => toggleAccess(linkedUser)} title="Click to toggle login status">
                          {linkedUser.status === 'active' ? 'Login Active' : 'Login Off'}
                        </button>
                      ) : (
                        <span className="badge badge-inactive">No Login</span>
                      )}
                    </td>
                    <td>{linkedUser?.role || '-'}</td>
                    <td>
                      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                        <button className="btn btn-secondary btn-sm" onClick={() => navigate(`/staff/${s.staff_id}`)}><MdEdit /> Edit</button>
                        <button className="btn btn-secondary btn-sm" onClick={() => openAccessModal(s)}><MdManageAccounts /> Access</button>
                        {s.is_active && <button className="btn btn-danger btn-sm" onClick={() => deleteStaff(s.staff_id)}><MdDelete /> Deactivate</button>}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {accessStaff && (
        <div className="modal-overlay" onClick={closeAccessModal}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Manage Login Access</h3>
              <button className="modal-close" onClick={closeAccessModal}>x</button>
            </div>
            <div className="modal-body">
              <p style={{ color: 'var(--color-text-secondary)', marginBottom: 14 }}>
                {accessStaff.name} can use these credentials based on the selected role.
              </p>
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Username</label>
                  <input className="form-input" value={accessForm.username} disabled={Boolean(usersByStaffId.get(accessStaff.staff_id))} onChange={e => setAccessForm(f => ({ ...f, username: e.target.value.toLowerCase().replace(/\s/g, '') }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Role</label>
                  <select className="form-select" value={accessForm.role} onChange={e => setAccessForm(f => ({ ...f, role: e.target.value }))}>
                    {ROLE_OPTIONS.map(role => <option key={role} value={role}>{role}</option>)}
                  </select>
                </div>
                {usersByStaffId.get(accessStaff.staff_id) ? (
                  <>
                    <div className="form-group">
                      <label className="form-label">Login Status</label>
                      <select className="form-select" value={accessForm.status} onChange={e => setAccessForm(f => ({ ...f, status: e.target.value }))}>
                        <option value="active">Active</option>
                        <option value="inactive">Inactive</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label className="form-label">Reset Password</label>
                      <input className="form-input" type="password" minLength={8} value={resetPassword} onChange={e => setResetPassword(e.target.value)} placeholder="Leave blank to keep current" />
                    </div>
                  </>
                ) : (
                  <div className="form-group">
                    <label className="form-label">Password</label>
                    <input className="form-input" type="password" minLength={8} value={accessForm.password} onChange={e => setAccessForm(f => ({ ...f, password: e.target.value }))} placeholder="Minimum 8 characters" />
                  </div>
                )}
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={closeAccessModal}>Cancel</button>
              <button className="btn btn-primary" onClick={saveAccess} disabled={savingAccess}>
                <MdLockReset /> {savingAccess ? 'Saving...' : 'Save Access'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
