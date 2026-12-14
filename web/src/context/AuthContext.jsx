import { useState, useEffect } from 'react';
import { authApi } from '../api';
import { AuthContext } from './auth-context';

function getStoredUser() {
  const savedUser = localStorage.getItem('user');
  if (!savedUser) return null;

  try {
    return JSON.parse(savedUser);
  } catch {
    localStorage.removeItem('user');
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(getStoredUser);
  const [token, setToken] = useState(() => localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);
  const [isSetup, setIsSetup] = useState(true);

  useEffect(() => {
    let active = true;
    const clearSession = () => {
      setToken(null);
      setUser(null);
    };
    window.addEventListener('auth:unauthorized', clearSession);

    const initialize = async () => {
      const hasSession = Boolean(localStorage.getItem('token'));
      if (!hasSession) clearSession();
      await Promise.all([
        authApi.setupStatus().then(res => {
          if (active) setIsSetup(res.data.is_setup);
        }).catch(() => {}),
        hasSession ? authApi.me().then(res => {
          if (active) setUser(res.data);
        }).catch(() => {
          if (active) clearSession();
        }) : Promise.resolve(),
      ]);
      if (active) setLoading(false);
    };
    initialize();
    return () => {
      active = false;
      window.removeEventListener('auth:unauthorized', clearSession);
    };
  }, []);

  const login = async (username, password) => {
    const res = await authApi.login({ username, password, platform: 'web' });
    const { user: userData, csrf } = res.data;
    const access_token = csrf ? 'cookie' : res.data.access_token;
    if (csrf) localStorage.setItem('session-csrf', csrf);
    else localStorage.removeItem('session-csrf');
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const setup = async (data) => {
    const res = await authApi.setup(data);
    const { access_token, user: userData } = res.data;
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    setIsSetup(true);
    return userData;
  };

  const register = async (data) => {
    const res = await authApi.register(data);
    const { access_token, user: userData } = res.data;
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const logout = async () => {
    try {
      if (localStorage.getItem('token')) {
        await authApi.logout();
      }
    } catch {
      // Clear the browser session even if the server-side checkout fails.
    }
    localStorage.removeItem('session-csrf');
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, isSetup, login, setup, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
