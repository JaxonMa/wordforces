// AI 辅助生成，见根目录 README.md
import { Box, Button, Card, CardActionArea, Stack, Typography } from '@mui/material';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errorMessage } from '../api/client';
import type { RatingPoint } from '../api/types';
import { useAuth } from '../components/AuthProvider';
import { RatingChart } from '../components/charts';
import { NAV_ITEMS } from '../components/Layout';
import { ErrorAlert, Loading, PageTitle, StatCard, grid } from '../components/common';
import { RankBadge } from '../components/RankBadge';

export function HomePage() {
  const user = useAuth().user!;
  const [history, setHistory] = useState<RatingPoint[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await api.get<{ items: RatingPoint[] }>('/profile/rating-history');
      setHistory(data.items.reverse());
    } catch (cause) {
      setError(errorMessage(cause));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <>
      <PageTitle title="武林大厅" action={<Typography color="text.secondary">{user.username}</Typography>} />
      <Stack spacing={2}>
        {!user.is_calibrated && (
          <Card sx={{ p: 3, bgcolor: (t) => t.md.fuzzyContainer }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2}>
              <Typography>尚未定级</Typography>
              <Button component={Link} to="/placement" variant="contained">
                开始定级
              </Button>
            </Stack>
          </Card>
        )}
        <Box sx={grid(240)}>
          <StatCard
            label="Rating"
            hue="hueBlue"
            value={user.rating}
            extra={<RankBadge rank={user.rank} large />}
          />
          <StatCard label="最高 Rating" hue="hueViolet" value={user.max_rating} />
          <StatCard label="词汇量区间" hue="hueTeal" value={`${user.vocab_estimate.min}–${user.vocab_estimate.max}`} />
        </Box>
        <Box sx={grid(160)}>
          {NAV_ITEMS.filter((item) => item.to !== '/').map(({ to, label, icon: Icon, hue }) => (
            <Card key={to}>
              <CardActionArea component={Link} to={to} sx={{ p: 2.5 }}>
                <Box
                  sx={{
                    width: 48,
                    height: 48,
                    borderRadius: 4,
                    display: 'grid',
                    placeItems: 'center',
                    bgcolor: (theme) => theme.md[hue],
                  }}
                >
                  <Icon />
                </Box>
                <Typography fontWeight={700} mt={1.5}>
                  {label}
                </Typography>
              </CardActionArea>
            </Card>
          ))}
        </Box>
        <Card sx={{ p: 3 }}>
          <Typography fontWeight={700} mb={2}>
            Rating 曲线
          </Typography>
          {error && <ErrorAlert message={error} onRetry={load} />}
          {history ? <RatingChart points={history} /> : !error && <Loading />}
        </Card>
      </Stack>
    </>
  );
}
