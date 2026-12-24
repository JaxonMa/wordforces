import type { ReactElement } from 'react';
import { Box } from '@mui/material';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from './components/AuthProvider';
import { ErrorAlert, Loading } from './components/common';
import { Layout } from './components/Layout';
import { HomePage } from './pages/HomePage';
import { LoginPage } from './pages/LoginPage';
import { PlacementPage } from './pages/PlacementPage';

function RequireAuth({ children }: { children: ReactElement }) {
  const { user, loading, error, refresh } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (user) return children;
  if (error)
    return (
      <Box pt={2}>
        <ErrorAlert message={error} onRetry={refresh} />
      </Box>
    );
  return <Navigate to="/login" replace state={{ from: location.pathname }} />;
}

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<RequireAuth><HomePage /></RequireAuth>} />
        <Route path="/placement" element={<RequireAuth><PlacementPage /></RequireAuth>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
