// AI 辅助生成，见根目录 README.md
import { Box, Button, Card, Chip, Stack, Typography } from '@mui/material';
import { useCallback, useEffect, useState } from 'react';
import { api, errorMessage } from '../api/client';
import type { BookId, Judgment, PracticeQueue, PracticeStats, ReviewResult, Step } from '../api/types';
import { JudgmentButtons, useKeys } from '../components/answering';
import { BookSelect } from '../components/BookSelect';
import { MemoryCurveChart } from '../components/charts';
import { ErrorAlert, Loading, PageTitle, StatCard, grid } from '../components/common';
import { Phonetics, WordDetailView } from '../components/WordDetailView';

export function PracticePage() {
  const [book, setBook] = useState<BookId>('cet4');
  const [step, setStep] = useState<Step>('loading');
  const [queue, setQueue] = useState<PracticeQueue | null>(null);
  const [stats, setStats] = useState<PracticeStats | null>(null);
  const [index, setIndex] = useState(0);
  const [result, setResult] = useState<ReviewResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setStep('loading');
    setError(null);
    try {
      const [nextQueue, nextStats] = await Promise.all([
        api.get<PracticeQueue>(`/practice/queue?book_id=${book}&limit=20`),
        api.get<PracticeStats>('/practice/stats'),
      ]);
      setQueue(nextQueue);
      setStats(nextStats);
      setIndex(0);
      setResult(null);
      setStep(nextQueue.items.length ? 'question_ready' : 'completed');
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('error');
    }
  }, [book]);

  useEffect(() => {
    void load();
  }, [load]);

  const item = queue?.items[index];

  const review = async (judgment: Judgment) => {
    if (!item) return;
    setStep('submitting');
    setError(null);
    try {
      setResult(
        await api.post<ReviewResult>('/practice/review', { word: item.word_detail.word, book_id: book, judgment }),
      );
      setStep('feedback');
      setStats(await api.get<PracticeStats>('/practice/stats'));
    } catch (cause) {
      setError(errorMessage(cause));
      setStep((current) => (current === 'submitting' ? 'question_ready' : current));
    }
  };

  const next = () => {
    setResult(null);
    if (queue && index + 1 < queue.items.length) {
      setIndex(index + 1);
      setStep('question_ready');
    } else {
      setStep('completed');
    }
  };

  useKeys((key) => {
    if (step !== 'feedback' || key !== 'Enter') return false;
    next();
    return true;
  });

  const bookStats = stats && book !== 'all' ? stats.by_book[book] : null;

  return (
    <Stack spacing={2}>
      <PageTitle title="练习战" action={<BookSelect value={book} onChange={setBook} />} />
      {stats && (
        <Box sx={grid(160)}>
          <StatCard label="到期复习" hue="hueAmber" value={stats.due_now} />
          <StatCard label="已学单词" hue="hueTeal" value={stats.total_learned} />
          <StatCard label="平均熟练度" hue="hueBlue" value={`${Math.round(stats.average_familiarity * 100)}%`} />
          {bookStats && <StatCard label="本词库已掌握" hue="hueViolet" value={`${bookStats.mastered} / ${bookStats.learned}`} />}
        </Box>
      )}
      {error && <ErrorAlert message={error} onRetry={step === 'error' ? load : undefined} />}
      {step === 'loading' && <Loading />}

      {item && queue && ['question_ready', 'submitting', 'feedback'].includes(step) && (
        <>
          <Stack direction="row" gap={1} alignItems="center" flexWrap="wrap">
            <Typography variant="body2" color="text.secondary">
              {index + 1} / {queue.items.length}
            </Typography>
            {item.is_review ? (
              <Chip
                size="small"
                color="warning"
                label={`复习 · 预测熟练度 ${Math.round(item.predicted_familiarity * 100)}%`}
              />
            ) : (
              <Chip size="small" color="secondary" label="新词" />
            )}
          </Stack>
          <Card sx={{ p: { xs: 3, md: 5 }, textAlign: 'center', bgcolor: (t) => t.md.surfaceContainerLowest }}>
            <Typography variant="h3" component="p" fontWeight={700} sx={{ overflowWrap: 'anywhere' }}>
              {item.word_detail.word}
            </Typography>
            <Phonetics us={item.word_detail.us_phonetic} uk={item.word_detail.uk_phonetic} />
            {step === 'feedback' && (
              <Box mt={3}>
                <WordDetailView detail={item.word_detail} />
              </Box>
            )}
          </Card>
          {step === 'feedback' && result ? (
            <Card sx={{ p: 3 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2} mb={1}>
                <Typography>
                  稳定度 {result.stability_days} 天 · 遗忘 {result.lapses} 次 · 下次复习{' '}
                  {new Date(result.next_review_at).toLocaleString('zh-CN', { dateStyle: 'short', timeStyle: 'short' })}
                </Typography>
                <Button variant="contained" onClick={next}>
                  下一个（Enter）
                </Button>
              </Stack>
              <MemoryCurveChart stabilityDays={result.stability_days} />
            </Card>
          ) : (
            <JudgmentButtons disabled={step !== 'question_ready'} onSelect={review} />
          )}
        </>
      )}

      {step === 'completed' && (
        <Card sx={{ p: 3 }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2}>
            <Typography>{queue?.items.length ? `本组 ${queue.items.length} 词已完成` : '没有可练习的单词'}</Typography>
            <Button variant="contained" onClick={load}>
              下一组
            </Button>
          </Stack>
        </Card>
      )}
    </Stack>
  );
}
