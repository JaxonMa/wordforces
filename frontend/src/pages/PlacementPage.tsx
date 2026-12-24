import { Box, Button, Card, LinearProgress, Stack, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { useCallback, useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { api, errorMessage } from '../api/client';
import type { Judgment, PlacementAnswer, PlacementQuestion, PlacementResult, PlacementStart, Step } from '../api/types';
import { useAuth } from '../components/AuthProvider';
import { ErrorAlert, Loading, PageTitle, StatCard, grid } from '../components/common';
import { RankBadge } from '../components/RankBadge';
import { Phonetics, WordDetailView } from '../components/WordDetailView';

const CHOICES: { judgment: Judgment; label: string; color: 'success' | 'warning' | 'error' }[] = [
  { judgment: 'known', label: '认识', color: 'success' },
  { judgment: 'fuzzy', label: '模糊', color: 'warning' },
  { judgment: 'unknown', label: '不认识', color: 'error' },
];

export function PlacementPage() {
  const { user, refresh } = useAuth();
  const [step, setStep] = useState<Step>('idle');
  const [guess, setGuess] = useState(1500);
  const [session, setSession] = useState<PlacementStart | null>(null);
  const [question, setQuestion] = useState<PlacementQuestion | null>(null);
  const [feedback, setFeedback] = useState<PlacementAnswer | null>(null);
  const [result, setResult] = useState<PlacementResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const finish = useCallback(
    async (sessionId: string) => {
      setStep('loading');
      try {
        setResult(await api.post<PlacementResult>('/placement/finish', { session_id: sessionId }));
        setStep('completed');
        await refresh();
      } catch (cause) {
        setError(errorMessage(cause));
        setStep('error');
      }
    },
    [refresh],
  );

  const start = async () => {
    setStep('loading');
    setError(null);
    try {
      const data = await api.post<PlacementStart>('/placement/start', { initial_guess_rating: guess });
      setSession(data);
      setFeedback(null);
      if (data.question) {
        setQuestion(data.question);
        setStep('question_ready');
      } else {
        await finish(data.session_id);
      }
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('error');
    }
  };

  const answer = useCallback(
    async (judgment: Judgment) => {
      if (!session || !question) return;
      setStep('submitting');
      setError(null);
      try {
        setFeedback(
          await api.post<PlacementAnswer>('/placement/answer', {
            session_id: session.session_id,
            question_index: question.question_index,
            judgment,
          }),
        );
        setStep('feedback');
      } catch (cause) {
        setError(errorMessage(cause));
        setStep('question_ready');
      }
    },
    [session, question],
  );

  const next = useCallback(() => {
    if (!session || !feedback) return;
    if (feedback.next_question) {
      setQuestion(feedback.next_question);
      setFeedback(null);
      setStep('question_ready');
    } else {
      void finish(session.session_id);
    }
  }, [session, feedback, finish]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.repeat) return;
      if (step === 'question_ready') {
        const choice = CHOICES[Number(event.key) - 1];
        if (choice) void answer(choice.judgment);
      } else if (step === 'feedback' && event.key === 'Enter') {
        event.preventDefault();
        next();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [step, answer, next]);

  if (user?.is_calibrated && !result && step === 'idle') return <Navigate to="/" replace />;

  return (
    <>
      <PageTitle title="定级赛" />
      {error && <ErrorAlert message={error} onRetry={step === 'error' ? start : undefined} />}

      {step === 'idle' && (
        <Card sx={{ p: 4 }}>
          <Typography mb={2}>15 题自适应定级，结果决定初始 Rating。自评水平：</Typography>
          <ToggleButtonGroup
            exclusive
            color="primary"
            value={guess}
            onChange={(_, value) => value && setGuess(value)}
            sx={{ flexWrap: 'wrap', mb: 3 }}
          >
            <ToggleButton value={1100}>初级</ToggleButton>
            <ToggleButton value={1500}>四级</ToggleButton>
            <ToggleButton value={1900}>六级</ToggleButton>
            <ToggleButton value={2400}>雅思 / 托福</ToggleButton>
          </ToggleButtonGroup>
          <Box>
            <Button variant="contained" size="large" onClick={start}>
              开始定级
            </Button>
          </Box>
        </Card>
      )}

      {step === 'loading' && <Loading />}

      {session && question && ['question_ready', 'submitting', 'feedback'].includes(step) && (
        <Stack spacing={2}>
          <LinearProgress
            variant="determinate"
            value={((question.question_index + (feedback ? 1 : 0)) / session.total_questions) * 100}
            sx={{ height: 8, borderRadius: 9999 }}
          />
          <Typography variant="body2" color="text.secondary">
            {question.question_index + 1} / {session.total_questions}
          </Typography>
          <Card sx={{ p: { xs: 3, md: 5 }, textAlign: 'center', bgcolor: (t) => t.md.surfaceContainerLowest }}>
            <Typography variant="h3" component="p" fontWeight={700} sx={{ overflowWrap: 'anywhere' }}>
              {question.word}
            </Typography>
            <Phonetics us={question.us_phonetic} uk={question.uk_phonetic} />
            {feedback && (
              <Box mt={3}>
                <WordDetailView detail={feedback.word_detail} />
              </Box>
            )}
          </Card>
          {feedback ? (
            <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2}>
              <Typography fontWeight={700} color={feedback.delta >= 0 ? 'success.main' : 'error.main'}>
                估计分 {feedback.rating_after}（{feedback.delta >= 0 ? '+' : ''}
                {feedback.delta}）
              </Typography>
              <Button variant="contained" onClick={next}>
                {feedback.is_completed ? '查看结果' : '下一题'}（Enter）
              </Button>
            </Stack>
          ) : (
            <Box sx={grid(160)}>
              {CHOICES.map((choice, index) => (
                <Button
                  key={choice.judgment}
                  variant="contained"
                  color={choice.color}
                  size="large"
                  disabled={step === 'submitting'}
                  onClick={() => answer(choice.judgment)}
                >
                  {choice.label}（{index + 1}）
                </Button>
              ))}
            </Box>
          )}
        </Stack>
      )}

      {step === 'completed' && result && (
        <Stack spacing={2}>
          <Box sx={grid(220)}>
            <StatCard label="Rating" hue="hueBlue" value={result.final_rating} extra={<RankBadge rank={result.rank} />} />
            <StatCard label="词汇量" hue="hueTeal" value={`${result.vocab_estimate.min}–${result.vocab_estimate.max}`} />
            <StatCard
              label="认识 / 模糊 / 不认识"
              hue="hueAmber"
              value={`${result.known_count} / ${result.fuzzy_count} / ${result.unknown_count}`}
            />
          </Box>
          <Box>
            <Button component={Link} to="/" variant="contained" size="large">
              进入大厅
            </Button>
          </Box>
        </Stack>
      )}
    </>
  );
}
