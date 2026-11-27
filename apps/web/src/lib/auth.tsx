import { createContext, useCallback, useContext, useEffect, useMemo, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, clearToken, getToken, setToken, UNAUTHORIZED_EVENT } from './api';
import { queryClient, queryKeys } from './query';
import type { LoginResponse, Role, User } from '../types/api';

export const DEMO_EMAIL = 'officer@regulens.demo';
export const DEMO_PASSWORD = 'DemoPass123!';

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  isReviewer: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const REVIEWER_ROLES: Role[] = ['ADMIN', 'COMPLIANCE_OFFICER'];

export function AuthProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const hasToken = Boolean(getToken());

  const userQuery = useQuery({
    queryKey: queryKeys.me,
    queryFn: () => api.me(),
    enabled: hasToken,
    retry: false,
  });

  useEffect(() => {
    const handleUnauthorized = () => {
      queryClient.setQueryData(queryKeys.me, null);
      void navigate('/login', { replace: true });
    };
    window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
  }, [navigate]);

  const login = useCallback(
    async (email: string, password: string): Promise<User> => {
      const response: LoginResponse = await api.login(email, password);
      setToken(response.access_token);
      queryClient.setQueryData(queryKeys.me, response.user);
      void navigate('/', { replace: true });
      return response.user;
    },
    [navigate],
  );

  const logout = useCallback(() => {
    clearToken();
    queryClient.clear();
    void navigate('/login', { replace: true });
  }, [navigate]);

  const value = useMemo<AuthContextValue>(() => {
    const user = userQuery.data ?? null;
    return {
      user,
      isAuthenticated: Boolean(getToken()),
      isReviewer: Boolean(user && REVIEWER_ROLES.includes(user.role)),
      isLoading: hasToken && userQuery.isPending,
      login,
      logout,
    };
  }, [userQuery.data, userQuery.isPending, hasToken, login, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside AuthProvider');
  return context;
}
