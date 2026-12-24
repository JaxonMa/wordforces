// AI 辅助生成，见根目录 README.md
import { Box, Button, Card, Stack, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { useState, type FormEvent } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { errorMessage } from '../api/client';
import { useAuth } from '../components/AuthProvider';
import { ErrorAlert } from '../components/common';

export function LoginPage() {
  const { user, signIn } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) return <Navigate to={user.is_calibrated ? '/' : '/placement'} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await signIn(mode, username, password);
    } catch (cause) {
      setError(errorMessage(cause));
      setBusy(false);
    }
  };

  return (
    <Box display="flex" justifyContent="center" pt={{ md: 8 }}>
      <Card sx={{ p: 4, width: '100%', maxWidth: 400 }}>
        <Typography variant="h4" component="h1" fontWeight={800} color="primary" mb={3}>
          Wordforces
        </Typography>
        <Stack component="form" spacing={2} onSubmit={submit}>
          <ToggleButtonGroup
            exclusive
            fullWidth
            color="primary"
            value={mode}
            onChange={(_, value) => value && setMode(value)}
          >
            <ToggleButton value="login">登录</ToggleButton>
            <ToggleButton value="register">注册</ToggleButton>
          </ToggleButtonGroup>
          {error && <ErrorAlert message={error} />}
          <TextField
            label="用户名"
            autoComplete="username"
            required
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            inputProps={{ minLength: 3, maxLength: 32 }}
          />
          <TextField
            label="密码"
            type="password"
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            inputProps={{ minLength: 6, maxLength: 64 }}
          />
          <Button type="submit" variant="contained" size="large" disabled={busy}>
            {mode === 'login' ? '登录' : '注册'}
          </Button>
          <Button component={Link} to="/converter">
            词汇量换算
          </Button>
        </Stack>
      </Card>
    </Box>
  );
}
