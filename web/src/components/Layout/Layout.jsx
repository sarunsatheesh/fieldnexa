import { NavLink, useNavigate, useLocation, Outlet } from 'react-router-dom';
import { useState } from 'react';
import { useAuth } from '../../context/useAuth';
import NotificationCenter from './NotificationCenter';
import fieldNexaLogo from '../../assets/fieldnexa-logo.png';
import {
  MdDashboard, MdWork, MdPeople, MdAttachMoney,
  MdLocationOn, MdLogout, MdSupervisorAccount,
  MdEngineering, MdListAlt, MdInventory, MdAssessment, MdNotifications, MdTaskAlt, MdSchool
} from 'react-icons/md';

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifCount, setNotifCount] = useState(0);
  const [navOpen, setNavOpen] = useState(false);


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

  return (
    <div className={`app-layout${isSuperAdmin ? "" : location.pathname === "/" || location.pathname === "/dashboard" ? " dashboard-shell" : location.pathname.startsWith("/jobs") ? " jobs-shell" : location.pathname.startsWith("/customers") ? " customers-shell" : location.pathname === "/quotations" ? " quotations-shell" : location.pathname === "/billing" ? " billing-shell" : location.pathname === "/attendance" ? " attendance-shell" : ""}`}>
      {navOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setNavOpen(false)} />}
      <aside className={`sidebar${navOpen ? ' open' : ''}`} onClick={event => { if (event.target.closest('a')) setNavOpen(false); }}>
        <div className="sidebar-logo">
          <h1>
            <img className="brand-logo-img" src={fieldNexaLogo} alt="FieldNexa" />
          </h1>
          <span>{isSuperAdmin ? 'Super Admin Portal' : 'Field Service Platform'}</span>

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

              {(isAdmin || isManager) && <NavLink to="/learning-log" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><MdSchool className="nav-icon" /> Learning & Doubts</NavLink>}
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
                  <NavLink to="/quotations" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    <MdListAlt className="nav-icon" /> Quotations
                  </NavLink>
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
                  <NavLink to="/users" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><MdSupervisorAccount className="nav-icon" /> Users</NavLink>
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
          <button className="mobile-nav-toggle btn btn-secondary" aria-label="Toggle navigation" aria-expanded={navOpen} onClick={() => setNavOpen(value => !value)}>☰</button>
          <button className="notification-trigger" onClick={() => setNotifOpen(true)}>
            <span><MdNotifications /> Notifications</span>
            {notifCount > 0 && <span className="badge badge-pending">{notifCount}</span>}
          </button>
          <NotificationCenter user={user} open={notifOpen} onClose={() => setNotifOpen(false)} onCount={setNotifCount} />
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
