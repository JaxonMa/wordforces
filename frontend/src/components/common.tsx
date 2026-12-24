// AI 辅助生成，见根目录 README.md
import { Alert, Box, Button, Card, CardContent, LinearProgress, Stack, Typography } from '@mui/material';
import type { ReactNode } from 'react';
import type { Hue } from '../theme/tokens';

export function PageTitle({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2} mb={3}>
      <Typography variant="h5" component="h1" fontWeight={700}>
        {title}
      </Typography>
      {action}
    </Stack>
  );
}

export function StatCard({ label, value, hue, extra }: { label: string; value: ReactNode; hue: Hue; extra?: ReactNode }) {
  return (
    <Card sx={{ bgcolor: (theme) => theme.md[hue] }}>
      <CardContent sx={{ p: 3 }}>
        <Typography variant="body2" color="text.secondary">
          {label}
        </Typography>
        <Typography variant="h4" fontWeight={700} mt={0.5}>
          {value}
        </Typography>
        {extra && <Box mt={1}>{extra}</Box>}
      </CardContent>
    </Card>
  );
}

export function ErrorAlert({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <Alert
      severity="error"
      sx={{ borderRadius: 4, mb: 2 }}
      action={
        onRetry && (
          <Button color="inherit" size="small" onClick={onRetry}>
            重试
          </Button>
        )
      }
    >
      {message}
    </Alert>
  );
}

export const Loading = () => <LinearProgress sx={{ borderRadius: 9999, my: 2 }} />;

export const grid = (min: number) => ({
  display: 'grid',
  gap: 2,
  gridTemplateColumns: `repeat(auto-fit, minmax(min(${min}px, 100%), 1fr))`,
});
