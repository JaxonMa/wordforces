import LockRounded from '@mui/icons-material/LockRounded';
import { Box, Button, Card, Stack, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api, errorMessage } from '../api/client';
import type { BookId, ChampionshipQuestion, MatchResult, RankedQuestion, Step } from '../api/types';
import { useKeys } from '../components/answering';
import { useAuth } from '../components/AuthProvider';
import { BookSelect } from '../components/BookSelect';
import { ErrorAlert, Loading, PageTitle } from '../components/common';
import { RankBadge } from '../components/RankBadge';
import { Phonetics, WordDetailView } from '../components/WordDetailView';

type Mode = 'ranked' | 'championship';

export function RankedPage() {
  const { user, refresh } = useAuth();
  const [mode, setMode] = useState<Mode>('ranked');
  const [book, setBook] = useState<BookId>('all');
  const [step, setStep] = useState<Step>('idle');
  const [ranked, setRanked] = useState<RankedQuestion | null>(null);
  const [championship, setChampionship] = useState<ChampionshipQuestion | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [text, setText] = useState('');
  const [result, setResult] = useState<MatchResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const unlocked = user!.championship_unlocked;
  const canStart = mode === 'ranked' || unlocked;

  const reset = () => {
    setStep('idle');
    setRanked(null);
    setChampionship(null);
    setResult(null);
    setSelected(null);
    setText('');
    setError(null);
  };

  const start = async () => {
    reset();
    setStep('loading');
    try {
      if (mode === 'ranked') setRanked(await api.post<RankedQuestion>('/ranked/start', { book_id: book }));
      else setChampionship(await api.post<ChampionshipQuestion>('/championship/start'));
      setStep('question_ready');
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('error');
    }
  };

  const submit = async (path: string, body: object) => {
    setStep('submitting');
    setError(null);
    try {
      setResult(await api.post<MatchResult>(path, body));
      setStep('feedback');
      await refresh();
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('question_ready');
    }
  };

  const choose = (optionId: string) => {
    if (!ranked || step !== 'question_ready') return;
    setSelected(optionId);
    void submit('/ranked/answer', { match_id: ranked.match_id, selected_option_id: optionId });
  };

  const spell = (event: FormEvent) => {
    event.preventDefault();
    if (!championship || step !== 'question_ready' || !text.trim()) return;
    void submit('/championship/answer', { match_id: championship.match_id, answer_text: text });
  };

  useKeys((key) => {
    if (step === 'feedback' && key === 'Enter' && canStart) {
      void start();
      return true;
    }
    const option = ranked?.options[Number(key) - 1];
    if (step !== 'question_ready' || !option) return false;
    choose(option.option_id);
    return true;
  });

  const optionColor = (optionId: string) => {
    if (result?.correct_option_id === optionId) return 'success';
    if (result && selected === optionId) return 'error';
    return undefined;
  };

  return (
    <Stack spacing={2}>
      <PageTitle
        title="巅峰赛"
        action={
          <Stack direction="row" alignItems="center" gap={1}>
            <RankBadge rank={user!.rank} />
            <Typography fontWeight={700}>{user!.rating}</Typography>
          </Stack>
        }
      />
      {!user!.is_calibrated ? (
        <Card sx={{ p: 3 }}>
          <Typography mb={2}>完成定级赛后开放</Typography>
          <Button component={Link} to="/placement" variant="contained">
            开始定级
          </Button>
        </Card>
      ) : (
        <>
          <Box>
            <ToggleButtonGroup
              exclusive
              color="primary"
              value={mode}
              onChange={(_, value: Mode | null) => {
                if (!value) return;
                setMode(value);
                reset();
              }}
            >
              <ToggleButton value="ranked">巅峰赛</ToggleButton>
              <ToggleButton value="championship" disabled={!unlocked && mode !== 'championship'}>
                {!unlocked && <LockRounded fontSize="small" sx={{ mr: 0.5 }} />}
                万强赛
              </ToggleButton>
            </ToggleButtonGroup>
            {!unlocked && (
              <Typography variant="body2" color="text.secondary" mt={1}>
                万强赛需 Rating ≥ 1900
              </Typography>
            )}
          </Box>
          {mode === 'ranked' && <BookSelect value={book} onChange={(value) => { setBook(value); reset(); }} />}
          {error && <ErrorAlert message={error} onRetry={step === 'error' ? start : undefined} />}
          {step === 'idle' && (
            <Box>
              <Button variant="contained" size="large" onClick={start} disabled={!canStart}>
                开始匹配
              </Button>
            </Box>
          )}
          {step === 'loading' && <Loading />}

          {ranked && (
            <>
              <Card sx={{ p: 4, textAlign: 'center', bgcolor: (t) => t.md.surfaceContainerLowest }}>
                <Typography variant="body2" color="text.secondary">
                  难度 {ranked.word_rating}
                </Typography>
                <Typography variant="h3" component="p" fontWeight={700} sx={{ overflowWrap: 'anywhere' }}>
                  {ranked.word}
                </Typography>
                <Phonetics us={ranked.us_phonetic} uk={ranked.uk_phonetic} />
              </Card>
              <Stack spacing={1}>
                {ranked.options.map((option, index) => (
                  <Button
                    key={option.option_id}
                    variant={optionColor(option.option_id) ? 'contained' : 'outlined'}
                    color={optionColor(option.option_id) ?? 'primary'}
                    onClick={() => choose(option.option_id)}
                    sx={{
                      justifyContent: 'flex-start',
                      textAlign: 'left',
                      py: 1.5,
                      pointerEvents: step === 'question_ready' ? 'auto' : 'none',
                    }}
                  >
                    {index + 1}. {option.translation}
                  </Button>
                ))}
              </Stack>
            </>
          )}

          {championship && (
            <Card sx={{ p: 4, bgcolor: (t) => t.md.tertiaryContainer }}>
              <Typography variant="body2">
                难度 {championship.word_rating} · 首字母 {championship.first_letter} · 共 {championship.word_length} 个字母
              </Typography>
              <Box my={2}>
                {championship.translations.map((item) => (
                  <Typography variant="h6" key={item.type + item.translation}>
                    {item.type}. {item.translation}
                  </Typography>
                ))}
              </Box>
              <Stack component="form" direction={{ xs: 'column', sm: 'row' }} spacing={2} onSubmit={spell}>
                <TextField
                  autoFocus
                  fullWidth
                  label="拼写单词"
                  autoComplete="off"
                  value={text}
                  disabled={step !== 'question_ready'}
                  onChange={(event) => setText(event.target.value)}
                  inputProps={{ spellCheck: false, autoCapitalize: 'off', maxLength: 64 }}
                />
                <Button type="submit" variant="contained" color="secondary" sx={{ flexShrink: 0 }} disabled={step !== 'question_ready'}>
                  提交
                </Button>
              </Stack>
            </Card>
          )}

          {step === 'feedback' && result && (
            <Card sx={{ p: 3 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2} mb={2}>
                <Box>
                  <Typography variant="h5" fontWeight={700} color={result.is_correct ? 'success.main' : 'error.main'}>
                    {result.is_correct ? '正确' : '错误'} {result.delta >= 0 ? '+' : ''}
                    {result.delta}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {result.rating_before} → {result.rating_after} · 期望得分 {result.expected_score} · K={result.k_factor}
                  </Typography>
                </Box>
                <Button variant="contained" onClick={start} disabled={!canStart}>
                  下一题（Enter）
                </Button>
              </Stack>
              {result.expected_word && (
                <Typography variant="h4" mb={1}>
                  {result.expected_word}
                </Typography>
              )}
              <WordDetailView detail={result.word_detail} />
            </Card>
          )}
        </>
      )}
    </Stack>
  );
}
