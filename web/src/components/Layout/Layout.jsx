import { NavLink, useNavigate, Outlet } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { useAuth } from '../../context/useAuth';
import { notificationsApi } from '../../api';
import fieldNexaLogo from '../../assets/fieldnexa-logo.png';
import {
  MdDashboard, MdWork, MdPeople, MdAttachMoney,
  MdLocationOn, MdLogout, MdSupervisorAccount,
  MdEngineering, MdListAlt, MdInventory, MdAssessment, MdNotifications, MdTaskAlt
} from 'react-icons/md';

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifCount, setNotifCount] = useState(0);
  const [notifications, setNotifications] = useState([]);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const handleExitImpersonation = () => {
    const originalToken = localStorage.getItem('super_admin_token');
    if (originalToken) {
      localStorage.setItem('token', originalToken);
      localStorage.removeItem('super_admin_token');
      localStorage.removeItem('user');
      window.location.href = '/';
    }
  };

  const isAdmin = user?.role === 'admin';
  const isManager = user?.role === 'manager';
  const isSales = user?.role === 'sales';
  const isSuperAdmin = user?.role === 'super_admin';
  const canUseTasks = isAdmin || isManager || isSales;

  useEffect(() => {
    if (isSuperAdmin) return;
    let mounted = true;
    const load = async () => {
      try {
        const [listRes, countRes] = await Promise.all([
          notificationsApi.list(20),
          notificationsApi.unreadCount(),
        ]);
        if (!mounted) return;
        setNotifications(listRes.data || []);
        setNotifCount(Number(countRes.data?.count || 0));
      } catch {
        // no-op
      }
    };
    load();
    const timer = setInterval(load, 15000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [isSuperAdmin]);

  const openNotification = async (n) => {
    if (!n.is_read) {
      try {
        await notificationsApi.markRead(n.notification_id);
        setNotifications((prev) => prev.map((x) => x.notification_id === n.notification_id ? { ...x, is_read: true } : x));
        setNotifCount((c) => Math.max(0, c - 1));
      } catch {
        // no-op
      }
    }
    const jobId = n?.meta?.job_id;
    if (jobId) navigate(`/jobs/${jobId}`);
    const taskId = n?.meta?.task_id;
    if (taskId) navigate('/tasks');
    setNotifOpen(false);
  };

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h1>
            <img className="brand-logo-img" src={fieldNexaLogo} alt="FieldNexa" />
          </h1>
          <span>{isSuperAdmin ? 'Super Admin Portal' : 'Field Service Platform'}</span>
          {!isSuperAdmin && (
            <div className="notification-wrap">
              <button className="notification-trigger" onClick={() => setNotifOpen((v) => !v)}>
                <span><MdNotifications /> Notifications</span>
                {notifCount > 0 ? <span className="badge badge-pending">{notifCount}</span> : null}
              </button>
              {notifOpen && (
                <div className="notification-menu">
                  {notifications.length === 0 ? (
                    <div className="notification-empty">No notifications</div>
                  ) : notifications.map((n) => (
                    <button
                      key={n.notification_id}
                      onClick={() => openNotification(n)}
                      className={`notification-item ${n.is_read ? '' : 'unread'}`}
                    >
                      <strong>{n.title}</strong>
                      <p>{n.message}</p>
                      <small>{n.created_at?.slice(0, 16).replace('T', ' ')}</small>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <nav className="sidebar-nav">
          {isSuperAdmin && (
            <>
              <div className="nav-section-title">Administration</div>
              <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                <MdDashboard className="nav-icon" /> Portal Dashboard
              </NavLink>
              <NavLink to="/super-admin/logs" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                <MdListAlt className="nav-icon" /> Audit Logs
              </NavLink>
            </>
          )}

          {!isSuperAdmin && (
            <>
              {!isSales && (
                <>
                  <div className="nav-section-title">Overview</div>
                  <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdDashboard className="nav-icon" /> Dashboard
                  </NavLink>

                  <div className="nav-section-title">Operations</div>
                  <NavLink to="/jobs" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdWork className="nav-icon" /> Jobs
                  </NavLink>
                  <NavLink to="/customers" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdPeople className="nav-icon" /> Customers
                  </NavLink>
                  <NavLink to="/staff" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdEngineering className="nav-icon" /> Staff
                  </NavLink>
                </>
              )}

              {isSales && <div className="nav-section-title">Workspace</div>}
              {canUseTasks && (
                <NavLink to="/tasks" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                  <MdTaskAlt className="nav-icon" /> Tasks
                </NavLink>
              )}

              {(isAdmin || isManager) && (
                <>
                  <div className="nav-section-title">Stock</div>
                  <NavLink to="/inventory" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdInventory className="nav-icon" /> Inventory
                  </NavLink>

                  <div className="nav-section-title">Finance</div>
                  <NavLink to="/billing" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdAttachMoney className="nav-icon" /> Billing
                  </NavLink>
                  <NavLink to="/reports" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdAssessment className="nav-icon" /> Reports
                  </NavLink>

                  {!isSales && (
                    <>
                      <div className="nav-section-title">HR</div>
                      <NavLink to="/attendance" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <MdLocationOn className="nav-icon" /> Attendance
                      </NavLink>
                    </>
                  )}
                </>
              )}

              {isAdmin && (
                <>
                  <div className="nav-section-title">Admin</div>
                  <NavLink to="/users" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdSupervisorAccount className="nav-icon" /> Users
                  </NavLink>
                  <NavLink to="/settings/company" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdSupervisorAccount className="nav-icon" /> Company Settings
                  </NavLink>
                  <NavLink to="/settings" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdListAlt className="nav-icon" /> Lookup Settings
                  </NavLink>
                </>
              )}
            </>
          )}
        </nav>

      </aside>

      <main className="main-content">
        {user?.is_impersonating && (
          <div className="impersonation-banner animate-fade" style={{
            background: 'var(--color-danger)',
            color: '#fff',
            padding: '10px 16px',
            textAlign: 'center',
            fontSize: '0.85rem',
            fontWeight: 600,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            borderBottom: '2px solid rgba(0,0,0,0.1)',
            zIndex: 9999
          }}>
            <span>⚠️ You are currently viewing this company as Super Admin.</span>
            <button className="btn btn-sm btn-secondary" onClick={handleExitImpersonation} style={{ background: '#fff', color: 'var(--color-danger)', border: 'none', padding: '4px 8px', fontSize: '0.8rem', cursor: 'pointer' }}>
              Exit Impersonation
            </button>
          </div>
        )}
        <div className="app-topbar">
          {isSuperAdmin && (
            <div className="notification-wrap" style={{ position: 'relative', marginRight: 16 }}>
              <button className="notification-trigger" onClick={() => setNotifOpen((v) => !v)} style={{ display: 'flex', alignItems: 'center', gap: 6, background: 'none', border: 'none', color: 'var(--color-text)', cursor: 'pointer', fontSize: '0.9rem' }}>
                <MdNotifications style={{ fontSize: '1.2rem', color: 'var(--color-primary)' }} /> Notifications
                <span className="badge badge-pending" style={{ background: 'var(--color-accent)', color: '#000', borderRadius: '50%', padding: '2px 6px', fontSize: '0.75rem', fontWeight: 'bold' }}>3</span>
              </button>
              {notifOpen && (
                <div className="notification-menu" style={{ right: 0, left: 'auto', width: 280, position: 'absolute', top: '100%', background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 'var(--radius-md)', zIndex: 1000, boxShadow: 'var(--shadow-lg)', padding: 8 }}>
                  <div className="notification-item unread" style={{ padding: 8, borderBottom: '1px solid var(--color-border)', fontSize: '0.8rem' }}>
                    <strong style={{ display: 'block', color: 'var(--color-text)' }}>New Company Registered</strong>
                    <p style={{ margin: '4px 0', color: 'var(--color-text-muted)' }}>Acme Corp signed up on Trial plan.</p>
                    <small style={{ color: 'var(--color-text-muted)' }}>Just now</small>
                  </div>
                  <div className="notification-item unread" style={{ padding: 8, borderBottom: '1px solid var(--color-border)', fontSize: '0.8rem' }}>
                    <strong style={{ display: 'block', color: 'var(--color-text)' }}>Plan Upgrade</strong>
                    <p style={{ margin: '4px 0', color: 'var(--color-text-muted)' }}>Beta Inc upgraded to Growth plan.</p>
                    <small style={{ color: 'var(--color-text-muted)' }}>1 hour ago</small>
                  </div>
                  <div className="notification-item" style={{ padding: 8, fontSize: '0.8rem' }}>
                    <strong style={{ display: 'block', color: 'var(--color-text)' }}>Trial Expiring Soon</strong>
                    <p style={{ margin: '4px 0', color: 'var(--color-text-muted)' }}>Delta FSM trial expires in 3 days.</p>
                    <small style={{ color: 'var(--color-text-muted)' }}>2 hours ago</small>
                  </div>
                </div>
              )}
            </div>
          )}
          <div className="topbar-spacer" />
          <div className="topbar-profile">
            <div className="topbar-avatar">
              {user?.profile_photo_url ? (
                <img src={user.profile_photo_url} alt={user?.full_name || user?.username || 'Profile'} />
              ) : (
                <span>{user?.full_name?.[0] || user?.username?.[0] || 'U'}</span>
              )}
            </div>
            <div className="topbar-user-copy">
              <strong>{user?.full_name || user?.username}</strong>
              <span>{user?.role}</span>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={handleLogout}>
              <MdLogout /> Logout
            </button>
          </div>
        </div>
        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
