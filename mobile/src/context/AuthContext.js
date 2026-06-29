import React, { createContext, useContext, useState, useEffect } from 'react';
import storage from '../utils/storage';
import { attendanceApi, authApi } from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const isSetup = true;

  useEffect(() => {
    const init = async () => {
      try {
        const [savedToken, savedUser] = await storage.multiGet(['token', 'user']);
        if (savedToken[1] && savedUser[1]) {
          setToken(savedToken[1]);
          setUser(JSON.parse(savedUser[1]));
        }
      } catch (e) {
        console.log('Init error:', e);
      } finally {
        setLoading(false);
      }
    };
    init();
  }, []);

  const login = async (username, password, getAttendanceEvidence = null) => {
    const res = await authApi.login({ username, password, platform: 'mobile' });
    const { access_token, user: userData } = res.data;
    await storage.multiSet([['token', access_token], ['user', JSON.stringify(userData)]]);

    if (userData?.role === 'technician' && userData?.staff_id && getAttendanceEvidence) {
      const attendanceEvidence = await getAttendanceEvidence();
      if (!attendanceEvidence) {
        await storage.multiRemove(['token', 'user']);
        throw new Error('Photo and location are required for technician login.');
      }

      try {
        const checkInRes = await attendanceApi.checkIn({
          staff_id: userData.staff_id,
          latitude: attendanceEvidence.coords.latitude,
          longitude: attendanceEvidence.coords.longitude,
          remarks: 'Auto check-in from technician login',
        });

        if (attendanceEvidence.photoUri) {
          await attendanceApi.uploadCheckinPhoto(checkInRes.data.attendance_id, attendanceEvidence.photoUri);
        }
      } catch (error) {
        const detail = error.response?.data?.detail || '';
        if (!String(detail).toLowerCase().includes('already checked in')) {
          await storage.multiRemove(['token', 'user']);
          throw error;
        }
      }
    }

    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch (e) {
      console.log('Server logout failed:', e?.response?.data || e?.message || e);
    } finally {
      await storage.multiRemove(['token', 'user']);
      setToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, isSetup, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
