import { Box, Button, Card, Stack, Typography } from '@mui/material';
import { Link } from 'react-router-dom';
import { useAuth } from '../components/AuthProvider';
import { PageTitle, StatCard, grid } from '../components/common';
import { RankBadge } from '../components/RankBadge';

export function HomePage() {
  const user = useAuth().user!;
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
      </Stack>
    </>
  );
}
