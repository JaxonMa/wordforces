// AI 辅助生成，见根目录 README.md
import { CssBaseline, ThemeProvider, createTheme } from '@mui/material';
import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import { schemes, type Scheme } from './tokens';

declare module '@mui/material/styles' {
  interface Theme {
    md: Scheme;
  }
  interface ThemeOptions {
    md?: Scheme;
  }
}

type Mode = 'light' | 'dark';
const STORAGE_KEY = 'wf_theme_mode';
const ModeContext = createContext<{ mode: Mode; toggle: () => void }>({ mode: 'light', toggle: () => {} });
export const useThemeMode = () => useContext(ModeContext);

function buildTheme(mode: Mode) {
  const md = schemes[mode];
  const pair = (main: string, contrastText: string) => ({ main, contrastText });
  return createTheme({
    md,
    palette: {
      mode,
      primary: pair(md.primary, md.onPrimary),
      secondary: pair(md.secondary, md.onSecondary),
      success: pair(md.known, md.onKnown),
      warning: pair(md.fuzzy, md.onFuzzy),
      error: pair(md.unknown, md.onUnknown),
      background: { default: md.surface, paper: md.surfaceContainer },
      text: { primary: md.onSurface, secondary: md.onSurfaceVariant },
      divider: md.outlineVariant,
      action: { hoverOpacity: 0.08, selectedOpacity: 0.12, focusOpacity: 0.12 },
    },
    shape: { borderRadius: 8 },
    typography: {
      fontFamily: "'Google Sans', 'Roboto Variable', 'Roboto', 'Noto Sans SC', system-ui, sans-serif",
      button: { textTransform: 'none', fontWeight: 600 },
    },
    components: {
      MuiCssBaseline: { styleOverrides: { body: { fontVariantNumeric: 'tabular-nums' } } },
      MuiPaper: { styleOverrides: { root: { backgroundImage: 'none' } } },
      MuiCard: {
        defaultProps: { elevation: 0 },
        styleOverrides: { root: { borderRadius: 24 } },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: { root: { borderRadius: 9999, paddingInline: 24, minHeight: 40 } },
      },
      MuiChip: { styleOverrides: { root: { borderRadius: 9999 } } },
      MuiToggleButtonGroup: { styleOverrides: { root: { borderRadius: 9999 } } },
      MuiToggleButton: { styleOverrides: { root: { borderRadius: 9999, paddingInline: 20 } } },
      MuiDialog: { styleOverrides: { paper: { borderRadius: 28, backgroundColor: md.surfaceContainerHigh } } },
      MuiMenu: { styleOverrides: { paper: { backgroundColor: md.surfaceContainerHigh } } },
      MuiOutlinedInput: {
        styleOverrides: { root: { borderRadius: 16, backgroundColor: md.surfaceContainerLowest } },
      },
    },
  });
}

export function AppTheme({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<Mode>(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === 'light' || saved === 'dark') return saved;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  });
  const theme = useMemo(() => buildTheme(mode), [mode]);
  const toggle = () => {
    const next = mode === 'light' ? 'dark' : 'light';
    localStorage.setItem(STORAGE_KEY, next);
    setMode(next);
  };
  return (
    <ModeContext.Provider value={{ mode, toggle }}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        {children}
      </ThemeProvider>
    </ModeContext.Provider>
  );
}
