// AI 辅助生成，见根目录 README.md
import type { ReactElement } from 'react';
import { Box } from '@mui/material';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from './components/AuthProvider';
import { ErrorAlert, Loading } from './components/common';
import { Layout } from './components/Layout';
import { AiLabPage } from './pages/AiLabPage';
import { ConverterPage } from './pages/ConverterPage';
import { HomePage } from './pages/HomePage';
import { LoginPage } from './pages/LoginPage';
import { LeaderboardPage } from './pages/LeaderboardPage';
import { PlacementPage } from './pages/PlacementPage';
import { PracticePage } from './pages/PracticePage';
import { RankedPage } from './pages/RankedPage';
import { ShadowDuelPage } from './pages/ShadowDuelPage';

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
        <Route path="/converter" element={<ConverterPage />} />
        <Route path="/practice" element={<RequireAuth><PracticePage /></RequireAuth>} />
        <Route path="/ranked" element={<RequireAuth><RankedPage /></RequireAuth>} />
        <Route path="/leaderboard" element={<RequireAuth><LeaderboardPage /></RequireAuth>} />
        <Route path="/shadow-duel" element={<RequireAuth><ShadowDuelPage /></RequireAuth>} />
        <Route path="/ai-lab" element={<RequireAuth><AiLabPage /></RequireAuth>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
