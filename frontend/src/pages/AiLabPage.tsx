// AI 辅助生成，见根目录 README.md
import { Box, Button, Card, Chip, Stack, TextField, Typography } from '@mui/material';
import { useState, type FormEvent, type ReactNode } from 'react';
import { API_ORIGIN, ApiError, api, errorMessage } from '../api/client';
import type { PracticeQueue } from '../api/types';
import { ErrorAlert, Loading, PageTitle, grid } from '../components/common';

interface Diagnosis {
  summary: string;
  strengths: string[];
  weaknesses: string[];
  recommended_book: string;
  model_name: string;
}
interface Mnemonic {
  word: string;
  explanation: string;
  humor_story: string;
  model_name: string;
}
interface Quiz {
  story_passage: string;
  blanks: { index: number; expected_word: string; hint: string }[];
  model_name: string;
}
interface WordImage {
  word: string;
  image_url: string;
  model_name: string;
}

/** 单个 AI 卡片的请求状态；503 只在本卡片内降级提示。 */
function useTask<T>() {
  const [data, setData] = useState<T | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; unavailable: boolean } | null>(null);
  const run = async (task: () => Promise<T>) => {
    setBusy(true);
    setError(null);
    setData(null);
    try {
      setData(await task());
    } catch (cause) {
      setError({
        message: errorMessage(cause),
        unavailable: cause instanceof ApiError && cause.code === 'AI_SERVICE_UNAVAILABLE',
      });
    } finally {
      setBusy(false);
    }
  };
  return { data, busy, error, run };
}

function AiCard({ title, task, children }: { title: string; task: ReturnType<typeof useTask<any>>; children: ReactNode }) {
  return (
    <Card sx={{ p: 3 }}>
      <Typography variant="h6" component="h2" fontWeight={700} mb={2}>
        {title}
      </Typography>
      {task.error &&
        (task.error.unavailable ? (
          <Box p={1.5} mb={2} borderRadius={4} sx={{ bgcolor: (t) => t.md.tertiaryContainer }}>
            <Typography variant="body2">{task.error.message}</Typography>
          </Box>
        ) : (
          <ErrorAlert message={task.error.message} />
        ))}
      {children}
      {task.busy && <Loading />}
    </Card>
  );
}

function WordForm({ action, busy, onSubmit }: { action: string; busy: boolean; onSubmit: (word: string) => void }) {
  const [word, setWord] = useState('');
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (word.trim()) onSubmit(word.trim());
  };
  return (
    <Stack component="form" direction="row" spacing={1} onSubmit={submit} mb={2}>
      <TextField size="small" fullWidth label="单词" value={word} onChange={(e) => setWord(e.target.value)} />
      <Button type="submit" variant="contained" color="secondary" disabled={busy} sx={{ flexShrink: 0 }}>
        {action}
      </Button>
    </Stack>
  );
}

function QuizView({ quiz }: { quiz: Quiz }) {
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [checked, setChecked] = useState(false);
  return (
    <Stack spacing={1.5}>
      <Typography>{quiz.story_passage}</Typography>
      {quiz.blanks.map((blank) => {
        const correct = answers[blank.index]?.trim().toLowerCase() === blank.expected_word.toLowerCase();
        return (
          <TextField
            key={blank.index}
            size="small"
            label={`${blank.index}. ${blank.hint}`}
            value={answers[blank.index] ?? ''}
            onChange={(event) => {
              setAnswers({ ...answers, [blank.index]: event.target.value });
              setChecked(false);
            }}
            color={checked && correct ? 'success' : undefined}
            error={checked && !correct}
            helperText={checked ? (correct ? '正确' : `答案：${blank.expected_word}`) : undefined}
          />
        );
      })}
      <Box>
        <Button variant="outlined" onClick={() => setChecked(true)}>
          核对
        </Button>
      </Box>
    </Stack>
  );
}

export function AiLabPage() {
  const diagnosis = useTask<Diagnosis>();
  const mnemonic = useTask<Mnemonic>();
  const quiz = useTask<Quiz>();
  const image = useTask<WordImage>();
  const [targets, setTargets] = useState('');
  const [quizInputError, setQuizInputError] = useState<string | null>(null);

  const words = targets.split(/[,，\s]+/).filter(Boolean);

  const fillFromPractice = async () => {
    setQuizInputError(null);
    try {
      const queue = await api.get<PracticeQueue>('/practice/queue?book_id=all&limit=5');
      setTargets(queue.items.map((item) => item.word_detail.word).join(', '));
    } catch (cause) {
      setQuizInputError(errorMessage(cause));
    }
  };

  return (
    <Stack spacing={2}>
      <PageTitle title="AI 炼丹房" />
      <Box sx={{ ...grid(400), alignItems: 'start' }}>
        <AiCard title="水平诊断" task={diagnosis}>
          <Button
            variant="contained"
            color="secondary"
            disabled={diagnosis.busy}
            onClick={() => diagnosis.run(() => api.post('/ai/diagnose'))}
          >
            生成诊断
          </Button>
          {diagnosis.data && (
            <Stack spacing={1} mt={2}>
              <Typography>{diagnosis.data.summary}</Typography>
              <Typography variant="body2">优势：{diagnosis.data.strengths.join('；') || '无'}</Typography>
              <Typography variant="body2">弱项：{diagnosis.data.weaknesses.join('；') || '无'}</Typography>
              <Box>
                <Chip label={`推荐词库 ${diagnosis.data.recommended_book.toUpperCase()}`} />
              </Box>
            </Stack>
          )}
        </AiCard>

        <AiCard title="单词助记" task={mnemonic}>
          <WordForm
            action="解释"
            busy={mnemonic.busy}
            onSubmit={(word) => mnemonic.run(() => api.post('/ai/mnemonic', { word }))}
          />
          {mnemonic.data && (
            <Stack spacing={1}>
              <Typography fontWeight={700}>{mnemonic.data.word}</Typography>
              <Typography>{mnemonic.data.explanation}</Typography>
              <Typography color="text.secondary">{mnemonic.data.humor_story}</Typography>
            </Stack>
          )}
        </AiCard>

        <AiCard title="语境填空" task={quiz}>
          <Stack
            component="form"
            spacing={1}
            mb={2}
            onSubmit={(event: FormEvent) => {
              event.preventDefault();
              if (words.length === 0 || words.length > 10) {
                setQuizInputError('请输入 1–10 个单词');
                return;
              }
              setQuizInputError(null);
              void quiz.run(() => api.post('/ai/quiz', { target_words: words, style: 'wuxia' }));
            }}
          >
            {quizInputError && <ErrorAlert message={quizInputError} />}
            <TextField size="small" label="目标单词（逗号分隔）" value={targets} onChange={(e) => setTargets(e.target.value)} />
            <Stack direction="row" gap={1}>
              <Button type="submit" variant="contained" color="secondary" disabled={quiz.busy}>
                出题
              </Button>
              <Button onClick={fillFromPractice}>取练习队列</Button>
            </Stack>
          </Stack>
          {quiz.data && <QuizView key={quiz.data.story_passage} quiz={quiz.data} />}
        </AiCard>

        <AiCard title="记忆配图" task={image}>
          <WordForm
            action="生图"
            busy={image.busy}
            onSubmit={(word) => image.run(() => api.post('/ai/word-image', { word }))}
          />
          {image.data && (
            <Box
              component="img"
              src={API_ORIGIN + image.data.image_url}
              alt={image.data.word}
              width="100%"
              borderRadius={4}
            />
          )}
        </AiCard>
      </Box>
    </Stack>
  );
}
