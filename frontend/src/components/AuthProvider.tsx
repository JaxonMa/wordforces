// AI 辅助生成，见根目录 README.md
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { api, errorMessage, setUnauthorizedHandler, tokenStore } from '../api/client';
import type { AuthResponse, UserProfile } from '../api/types';

interface AuthState {
  user: UserProfile | null;
  loading: boolean;
  error: string | null;
  signIn: (mode: 'login' | 'register', username: string, password: string) => Promise<void>;
  signOut: () => void;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);
export const useAuth = () => useContext(AuthContext)!;

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(() => tokenStore.get() !== null);
  const [error, setError] = useState<string | null>(null);

  const signOut = useCallback(() => {
    tokenStore.clear();
    setUser(null);
  }, []);

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) return;
    try {
      setUser(await api.get<UserProfile>('/auth/me'));
      setError(null);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(signOut);
    void refresh();
  }, [refresh, signOut]);

  const signIn = async (mode: 'login' | 'register', username: string, password: string) => {
    const result = await api.post<AuthResponse>(`/auth/${mode}`, { username, password });
    tokenStore.set(result.access_token);
    setUser(result.user);
  };

  return (
    <AuthContext.Provider value={{ user, loading, error, signIn, signOut, refresh }}>{children}</AuthContext.Provider>
  );
}
