// AI 辅助生成，见根目录 README.md
import ContrastRounded from '@mui/icons-material/ContrastRounded';
import ScienceRounded from '@mui/icons-material/ScienceRounded';
import DarkModeRounded from '@mui/icons-material/DarkModeRounded';
import EmojiEventsRounded from '@mui/icons-material/EmojiEventsRounded';
import LeaderboardRounded from '@mui/icons-material/LeaderboardRounded';
import MenuBookRounded from '@mui/icons-material/MenuBookRounded';
import SwapHorizRounded from '@mui/icons-material/SwapHorizRounded';
import HomeRounded from '@mui/icons-material/HomeRounded';
import LightModeRounded from '@mui/icons-material/LightModeRounded';
import LogoutRounded from '@mui/icons-material/LogoutRounded';
import LoginRounded from '@mui/icons-material/LoginRounded';
import { Box, ButtonBase, IconButton, Stack, Tooltip, Typography, useMediaQuery, useTheme } from '@mui/material';
import { NavLink, Outlet } from 'react-router-dom';
import type { Hue } from '../theme/tokens';
import { useThemeMode } from '../theme';
import { useAuth } from './AuthProvider';

export const NAV_ITEMS: { to: string; label: string; icon: typeof HomeRounded; hue: Hue }[] = [
  { to: '/', label: '大厅', icon: HomeRounded, hue: 'hueBlue' },
  { to: '/practice', label: '练习', icon: MenuBookRounded, hue: 'hueTeal' },
  { to: '/ranked', label: '巅峰', icon: EmojiEventsRounded, hue: 'hueBlue' },
  { to: '/shadow-duel', label: '对决', icon: ContrastRounded, hue: 'hueTeal' },
  { to: '/ai-lab', label: 'AI', icon: ScienceRounded, hue: 'hueViolet' },
  { to: '/leaderboard', label: '排行', icon: LeaderboardRounded, hue: 'hueAmber' },
  { to: '/converter', label: '换算', icon: SwapHorizRounded, hue: 'hueViolet' },
];

function NavItem({ to, label, icon: Icon, hue }: (typeof NAV_ITEMS)[number]) {
  return (
    <ButtonBase
      component={NavLink}
      to={to}
      end={to === '/'}
      sx={(theme) => ({
        flexDirection: 'column',
        gap: 0.5,
        py: 0.5,
        flex: 1,
        minWidth: 0,
        borderRadius: 4,
        color: theme.md.onSurfaceVariant,
        '&:hover': { bgcolor: 'action.hover' },
        '& .pill': { px: { xs: 1, sm: 2 }, py: 0.5, borderRadius: 9999, display: 'flex' },
        '&.active': { color: theme.md.onSurface, fontWeight: 700 },
        '&.active .pill': { bgcolor: theme.md[hue] },
      })}
    >
      <span className="pill">
        <Icon />
      </span>
      <Typography variant="caption" fontWeight="inherit" noWrap>
        {label}
      </Typography>
    </ButtonBase>
  );
}

export function Layout() {
  const desktop = useMediaQuery(useTheme().breakpoints.up('md'));
  const { mode, toggle } = useThemeMode();
  const { user, signOut } = useAuth();

  const actions = (
    <>
      <Tooltip title={mode === 'light' ? '深色模式' : '浅色模式'}>
        <IconButton onClick={toggle} aria-label="切换主题">
          {mode === 'light' ? <DarkModeRounded /> : <LightModeRounded />}
        </IconButton>
      </Tooltip>
      {user ? (
        <Tooltip title="退出登录">
          <IconButton onClick={signOut} aria-label="退出登录">
            <LogoutRounded />
          </IconButton>
        </Tooltip>
      ) : (
        <Tooltip title="登录">
          <IconButton component={NavLink} to="/login" aria-label="登录">
            <LoginRounded />
          </IconButton>
        </Tooltip>
      )}
    </>
  );
  const items = user ? NAV_ITEMS : NAV_ITEMS.filter((item) => item.to === '/converter');

  return (
    <Box minHeight="100vh" display="flex" flexDirection={desktop ? 'row' : 'column'}>
      {desktop ? (
        <Stack
          component="nav"
          width={96}
          flexShrink={0}
          position="sticky"
          top={0}
          height="100vh"
          py={2}
          px={1}
          alignItems="stretch"
          sx={{ bgcolor: (theme) => theme.md.surfaceContainerLow, overflowY: 'auto' }}
        >
          <Typography textAlign="center" fontWeight={800} color="primary" mb={2} fontSize={22}>
            WF
          </Typography>
          <Stack spacing={1}>
            {items.map((item) => (
              <NavItem key={item.to} {...item} />
            ))}
          </Stack>
          <Stack mt="auto" alignItems="center">
            {actions}
          </Stack>
        </Stack>
      ) : (
        <Stack direction="row" alignItems="center" px={2} py={1}>
          <Typography fontWeight={800} color="primary" flex={1}>
            Wordforces
          </Typography>
          {actions}
        </Stack>
      )}
      <Box component="main" flex={1} minWidth={0} p={{ xs: 2, md: 4 }} pb={{ xs: 12, md: 4 }}>
        <Box maxWidth={1040} mx="auto">
          <Outlet />
        </Box>
      </Box>
      {!desktop && items.length > 0 && (
        <Stack
          component="nav"
          direction="row"
          position="fixed"
          bottom={0}
          left={0}
          right={0}
          px={0.5}
          py={0.5}
          zIndex={10}
          sx={{ bgcolor: (theme) => theme.md.surfaceContainer }}
        >
          {items.map((item) => (
            <NavItem key={item.to} {...item} />
          ))}
        </Stack>
      )}
    </Box>
  );
}
