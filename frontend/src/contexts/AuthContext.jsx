// frontend/src/contexts/AuthContext.jsx
import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { getAuthUser, getAuthConfig, logout as apiLogout, loginCredentials as apiLoginCredentials, registerCredentials as apiRegisterCredentials } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authConfig, setAuthConfig] = useState({ auth_enabled: false, providers: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const checkAuth = useCallback(async () => {
    try {
      setLoading(true);
      
      // Fetch backend configuration
      const config = await getAuthConfig().catch(() => ({ auth_enabled: false, providers: [] }));
      setAuthConfig(config);

      const userData = await getAuthUser();
      setUser(userData);
      setError(null);
    } catch (err) {
      setUser(null);
      console.debug('Auth check failed: user not authenticated');
    } finally {
      setLoading(false);
    }
  }, []);

  const loginWithGoogle = useCallback(() => {
    window.location.href = '/api/auth/login/google';
  }, []);

  const loginWithGithub = useCallback(() => {
    window.location.href = '/api/auth/login/github';
  }, []);

  const loginWithCredentials = useCallback(async (email, password) => {
    try {
      setLoading(true);
      setError(null);
      const userData = await apiLoginCredentials(email, password);
      setUser(userData);
      return userData;
    } catch (err) {
      console.error('Credentials login failed:', err);
      setError(err.message || 'Invalid email or password');
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const registerWithCredentials = useCallback(async (email, password, name) => {
    try {
      setLoading(true);
      setError(null);
      const userData = await apiRegisterCredentials(email, password, name);
      setUser(userData);
      return userData;
    } catch (err) {
      console.error('Credentials registration failed:', err);
      setError(err.message || 'Registration failed');
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      setLoading(true);
      await apiLogout();
      setUser(null);
      setError(null);
    } catch (err) {
      console.error('Logout failed:', err);
      setError(err.message || 'Logout failed');
    } finally {
      setLoading(false);
    }
  }, []);

  // Listen for global 401 events to clear auth state dynamically
  useEffect(() => {
    const handleUnauthorized = () => {
      setUser(null);
    };
    window.addEventListener('auth-unauthorized', handleUnauthorized);
    return () => {
      window.removeEventListener('auth-unauthorized', handleUnauthorized);
    };
  }, []);

  // Check auth on mount
  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  return (
    <AuthContext.Provider
      value={{
        user,
        authConfig,
        loading,
        error,
        loginWithGoogle,
        loginWithGithub,
        loginWithCredentials,
        registerWithCredentials,
        logout,
        checkAuth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

