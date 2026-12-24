// AI 辅助生成，见根目录 README.md
import { Box, Button, Card, LinearProgress, Stack, Typography } from '@mui/material';
import { useCallback, useEffect, useState } from 'react';
import { api, errorMessage } from '../api/client';
import type { Duel, DuelAnswer, DuelOutcome, DuelStatus, Step } from '../api/types';
import { useKeys } from '../components/answering';
import { ErrorAlert, Loading, PageTitle, StatCard, grid } from '../components/common';
import { OptionList } from '../components/OptionList';
import { Phonetics } from '../components/WordDetailView';

const RESULT_TEXT = { win: '胜', lose: '负', draw: '平' };

export function ShadowDuelPage() {
  const [step, setStep] = useState<Step>('loading');
  const [status, setStatus] = useState<DuelStatus | null>(null);
  const [duel, setDuel] = useState<Duel | null>(null);
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [answer, setAnswer] = useState<DuelAnswer | null>(null);
  const [score, setScore] = useState({ current: 0, shadow: 0 });
  const [outcome, setOutcome] = useState<DuelOutcome | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setStep('loading');
    setError(null);
    setDuel(null);
    setOutcome(null);
    try {
      setStatus(await api.get<DuelStatus>('/shadow-duel/status'));
      setStep('idle');
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('error');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const start = async () => {
    setError(null);
    setStep('loading');
    try {
      setDuel(await api.post<Duel>('/shadow-duel/start'));
      setIndex(0);
      setSelected(null);
      setAnswer(null);
      setScore({ current: 0, shadow: 0 });
      setStep('question_ready');
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('idle');
    }
  };

  const choose = async (optionId: string) => {
    if (!duel) return;
    setSelected(optionId);
    setStep('submitting');
    setError(null);
    try {
      const data = await api.post<DuelAnswer>('/shadow-duel/answer', {
        duel_id: duel.duel_id,
        question_index: index,
        selected_option_id: optionId,
      });
      setAnswer(data);
      setScore((value) => ({
        current: value.current + Number(data.is_correct),
        shadow: value.shadow + Number(data.shadow_was_correct),
      }));
      setStep('feedback');
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('question_ready');
    }
  };

  const next = async () => {
    if (!duel) return;
    if (index + 1 < duel.total_questions) {
      setIndex(index + 1);
      setSelected(null);
      setAnswer(null);
      setStep('question_ready');
      return;
    }
    setStep('loading');
    try {
      setOutcome(await api.post<DuelOutcome>('/shadow-duel/finish', { duel_id: duel.duel_id }));
      setStep('completed');
    } catch (cause) {
      setError(errorMessage(cause));
      setStep('feedback');
    }
  };

  useKeys((key) => {
    if (step !== 'feedback' || key !== 'Enter') return false;
    void next();
    return true;
  });

  const question = duel?.questions[index];

  return (
    <Stack spacing={2}>
      <PageTitle title="影子对决" />
      {error && <ErrorAlert message={error} onRetry={step === 'error' ? load : undefined} />}
      {step === 'loading' && <Loading />}

      {step === 'idle' && status?.status === 'unavailable' && (
        <Card sx={{ p: 4, textAlign: 'center' }}>
          <Typography variant="h6">暂无可对决的影子</Typography>
          <Typography color="text.secondary">{status.unavailable_reason}</Typography>
        </Card>
      )}
      {step === 'idle' && status?.status === 'available' && (
        <>
          <Box sx={grid(200)}>
            <StatCard label="影子日期" hue="hueViolet" value={status.shadow_date} />
            <StatCard label="题数" hue="hueBlue" value={status.shadow_question_count} />
            <StatCard label="影子答对" hue="hueTeal" value={status.shadow_correct_count} />
          </Box>
          <Box>
            <Button variant="contained" color="secondary" size="large" onClick={start}>
              开始对决
            </Button>
          </Box>
        </>
      )}

      {question && duel && ['question_ready', 'submitting', 'feedback'].includes(step) && (
        <>
          <LinearProgress
            variant="determinate"
            color="secondary"
            value={((index + (answer ? 1 : 0)) / duel.total_questions) * 100}
            sx={{ height: 8, borderRadius: 9999 }}
          />
          <Typography variant="body2" color="text.secondary">
            {index + 1} / {duel.total_questions} · 你 {score.current} : {score.shadow} 影子
          </Typography>
          <Card sx={{ p: 4, textAlign: 'center', bgcolor: (t) => t.md.surfaceContainerLowest }}>
            <Typography variant="h3" component="p" fontWeight={700} sx={{ overflowWrap: 'anywhere' }}>
              {question.word}
            </Typography>
            <Phonetics us={question.us_phonetic} uk={question.uk_phonetic} />
          </Card>
          <OptionList
            key={question.question_index}
            options={question.options}
            selected={selected}
            correct={answer?.correct_option_id}
            disabled={step !== 'question_ready'}
            onSelect={choose}
          />
          {step === 'feedback' && answer && (
            <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={2}>
              <Typography fontWeight={700}>
                你{answer.is_correct ? '答对' : '答错'} · 影子{answer.shadow_was_correct ? '答对' : '答错'}
              </Typography>
              <Button variant="contained" onClick={next}>
                {index + 1 < duel.total_questions ? '下一题' : '结算'}（Enter）
              </Button>
            </Stack>
          )}
        </>
      )}

      {step === 'completed' && outcome && (
        <>
          <Box sx={grid(200)}>
            <StatCard
              label="结果"
              hue={outcome.result === 'lose' ? 'hueAmber' : 'hueTeal'}
              value={RESULT_TEXT[outcome.result]}
            />
            <StatCard label="你答对" hue="hueBlue" value={`${outcome.current_correct_count} / ${outcome.total_questions}`} />
            <StatCard label="影子答对" hue="hueViolet" value={`${outcome.shadow_correct_count} / ${outcome.total_questions}`} />
          </Box>
          <Box>
            <Button variant="outlined" onClick={load}>
              返回
            </Button>
          </Box>
        </>
      )}
    </Stack>
  );
}
