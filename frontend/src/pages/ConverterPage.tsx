// AI 辅助生成，见根目录 README.md
import { Box, Button, Card, Stack, TextField, ToggleButton, ToggleButtonGroup } from '@mui/material';
import { useState, type FormEvent } from 'react';
import { api, errorMessage } from '../api/client';
import type { Conversion } from '../api/types';
import { ErrorAlert, PageTitle, StatCard, grid } from '../components/common';
import { RankBadge } from '../components/RankBadge';

export function ConverterPage() {
  const [field, setField] = useState<'rating' | 'vocab_size'>('rating');
  const [value, setValue] = useState('1500');
  const [result, setResult] = useState<Conversion | null>(null);
  const [error, setError] = useState<string | null>(null);

  const convert = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      setResult(await api.get<Conversion>(`/vocab/convert?${field}=${encodeURIComponent(value)}`));
    } catch (cause) {
      setResult(null);
      setError(errorMessage(cause));
    }
  };

  const range = result?.vocab_range ?? result?.rating_range;

  return (
    <Stack spacing={2}>
      <PageTitle title="词汇量换算" />
      <Card sx={{ p: 3 }}>
        <Stack component="form" spacing={2} onSubmit={convert} alignItems="flex-start">
          <ToggleButtonGroup
            exclusive
            color="primary"
            value={field}
            onChange={(_, next) => {
              if (!next) return;
              setField(next);
              setValue(next === 'rating' ? '1500' : '6000');
              setResult(null);
            }}
          >
            <ToggleButton value="rating">Rating → 词汇量</ToggleButton>
            <ToggleButton value="vocab_size">词汇量 → Rating</ToggleButton>
          </ToggleButtonGroup>
          <TextField
            type="number"
            required
            label={field === 'rating' ? 'Rating' : '词汇量'}
            value={value}
            onChange={(event) => setValue(event.target.value)}
            inputProps={{ min: 0, max: field === 'rating' ? 100000 : 1000000, step: 1 }}
          />
          <Button type="submit" variant="contained">
            换算
          </Button>
        </Stack>
      </Card>
      {error && <ErrorAlert message={error} />}
      {result && range && (
        <Box sx={grid(240)}>
          <StatCard
            label={result.direction === 'rating_to_vocab' ? '词汇量区间' : 'Rating 区间'}
            hue="hueTeal"
            value={`${range.min}–${range.max}`}
          />
          <StatCard label="对应段位" hue="hueViolet" value={<RankBadge rank={result.rank} large />} />
        </Box>
      )}
    </Stack>
  );
}
