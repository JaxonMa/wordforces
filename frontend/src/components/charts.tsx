// AI 辅助生成，见根目录 README.md
import { Box, Typography, useTheme } from '@mui/material';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { RatingPoint } from '../api/types';

function useChartStyle() {
  const theme = useTheme();
  return {
    stroke: theme.md.primary,
    grid: theme.md.outlineVariant,
    axis: { stroke: theme.md.onSurfaceVariant, fontSize: 12 },
    tooltip: { background: theme.md.surfaceContainerHigh, border: 'none', borderRadius: 12 },
  };
}

export function RatingChart({ points }: { points: RatingPoint[] }) {
  const style = useChartStyle();
  if (points.length === 0) return <Typography color="text.secondary">暂无记录</Typography>;
  const data = points.map((point, index) => ({ index: index + 1, rating: point.rating_after }));
  return (
    <Box height={260}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: -12, right: 8, top: 8 }}>
          <CartesianGrid stroke={style.grid} vertical={false} />
          <XAxis dataKey="index" {...style.axis} />
          <YAxis domain={['dataMin - 50', 'dataMax + 50']} allowDecimals={false} {...style.axis} />
          <Tooltip contentStyle={style.tooltip} labelFormatter={(value) => `第 ${value} 次`} />
          <Line dataKey="rating" name="Rating" stroke={style.stroke} strokeWidth={3} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </Box>
  );
}

/** 按 R(t)=exp(-ln2·t/稳定度) 画出复习后的熟练度衰减。 */
export function MemoryCurveChart({ stabilityDays }: { stabilityDays: number }) {
  const style = useChartStyle();
  const horizon = Math.max(3, Math.ceil(stabilityDays * 3));
  const data = Array.from({ length: 31 }, (_, i) => {
    const day = (horizon * i) / 30;
    return { day: Number(day.toFixed(1)), familiarity: Math.round(100 * 2 ** (-day / stabilityDays)) };
  });
  return (
    <Box height={180}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: -16, right: 8, top: 8 }}>
          <CartesianGrid stroke={style.grid} vertical={false} />
          <XAxis dataKey="day" type="number" domain={[0, horizon]} unit="天" {...style.axis} />
          <YAxis domain={[0, 100]} unit="%" {...style.axis} />
          <Tooltip contentStyle={style.tooltip} labelFormatter={(value) => `${value} 天后`} />
          <Line dataKey="familiarity" name="熟练度" unit="%" stroke={style.stroke} strokeWidth={3} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </Box>
  );
}
