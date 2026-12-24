// AI 辅助生成，见根目录 README.md
import { Box, Button } from '@mui/material';
import { useEffect, useRef } from 'react';
import type { Judgment } from '../api/types';
import { grid } from './common';

const CHOICES: { judgment: Judgment; label: string; color: 'success' | 'warning' | 'error' }[] = [
  { judgment: 'known', label: '认识', color: 'success' },
  { judgment: 'fuzzy', label: '模糊', color: 'warning' },
  { judgment: 'unknown', label: '不认识', color: 'error' },
];

/** 全局按键监听；输入框内的按键与长按重复会被忽略。 */
export function useKeys(handler: (key: string) => boolean) {
  const latest = useRef(handler);
  latest.current = handler;
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey) return;
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
      if (latest.current(event.key)) event.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
}

export function JudgmentButtons({ disabled, onSelect }: { disabled: boolean; onSelect: (value: Judgment) => void }) {
  useKeys((key) => {
    const choice = CHOICES[Number(key) - 1];
    if (!choice || disabled) return false;
    onSelect(choice.judgment);
    return true;
  });
  return (
    <Box sx={grid(160)}>
      {CHOICES.map((choice, index) => (
        <Button
          key={choice.judgment}
          variant="contained"
          color={choice.color}
          size="large"
          disabled={disabled}
          onClick={() => onSelect(choice.judgment)}
        >
          {choice.label}（{index + 1}）
        </Button>
      ))}
    </Box>
  );
}
