// AI 辅助生成，见根目录 README.md
import {
  Card, FormControlLabel, Pagination, Stack, Switch, Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from '@mui/material';
import { useCallback, useEffect, useState } from 'react';
import { api, errorMessage } from '../api/client';
import type { LeaderboardRow, Page } from '../api/types';
import { useAuth } from '../components/AuthProvider';
import { ErrorAlert, Loading, PageTitle } from '../components/common';
import { RankBadge } from '../components/RankBadge';

export function LeaderboardPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [championshipOnly, setChampionshipOnly] = useState(false);
  const [data, setData] = useState<Page<LeaderboardRow> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setData(null);
    try {
      setData(await api.get(`/leaderboard?page=${page}&championship_only=${championshipOnly}`));
    } catch (cause) {
      setError(errorMessage(cause));
    }
  }, [page, championshipOnly]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <Stack spacing={2}>
      <PageTitle
        title="排行榜"
        action={
          <FormControlLabel
            label="仅万强（≥1900）"
            control={
              <Switch
                checked={championshipOnly}
                onChange={(event) => {
                  setChampionshipOnly(event.target.checked);
                  setPage(1);
                }}
              />
            }
          />
        }
      />
      {error && <ErrorAlert message={error} onRetry={load} />}
      {!data && !error && <Loading />}
      {data && (
        <Card sx={{ overflowX: 'auto' }}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>名次</TableCell>
                <TableCell>用户</TableCell>
                <TableCell>段位</TableCell>
                <TableCell align="right">Rating</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {data.items.map((row) => (
                <TableRow key={row.user_id} selected={row.user_id === user!.id}>
                  <TableCell>{row.position}</TableCell>
                  <TableCell sx={{ overflowWrap: 'anywhere' }}>
                    {row.username}
                    {!row.is_calibrated && (
                      <Typography component="span" variant="caption" color="text.secondary" ml={1}>
                        未定级
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>
                    <RankBadge rank={row.rank} />
                  </TableCell>
                  <TableCell align="right">{row.rating}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {data.items.length === 0 && <Typography p={3}>暂无用户</Typography>}
        </Card>
      )}
      {data && data.total > data.page_size && (
        <Pagination count={Math.ceil(data.total / data.page_size)} page={page} onChange={(_, value) => setPage(value)} />
      )}
    </Stack>
  );
}
