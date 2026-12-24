// AI 辅助生成，见根目录 README.md
import { Box, alpha } from '@mui/material';
import type { RankInfo } from '../api/types';
import { tierColors } from '../theme/tokens';

export function useTierStyle(tierKey: string) {
  const tier = tierColors[tierKey];
  return {
    light: { color: tier.main, backgroundColor: tier.lightContainer },
    dark: { color: tier.darkText, backgroundColor: alpha(tier.darkText, 0.16) },
  };
}

export function RankBadge({ rank, large = false }: { rank: RankInfo; large?: boolean }) {
  const style = useTierStyle(rank.tier_key);
  return (
    <Box
      component="span"
      sx={(theme) => ({
        ...style[theme.palette.mode],
        display: 'inline-block',
        whiteSpace: 'nowrap',
        borderRadius: 9999,
        fontWeight: 700,
        px: large ? 2 : 1.25,
        py: large ? 0.75 : 0.25,
        fontSize: large ? 18 : 13,
      })}
    >
      {rank.tier_name}
    </Box>
  );
}
