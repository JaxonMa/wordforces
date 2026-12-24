// AI 辅助生成，见根目录 README.md
import { Button, Stack } from '@mui/material';
import type { Option } from '../api/types';
import { useKeys } from './answering';

interface Props {
  options: Option[];
  selected: string | null;
  correct?: string;
  disabled: boolean;
  onSelect: (optionId: string) => void;
}

export function OptionList({ options, selected, correct, disabled, onSelect }: Props) {
  useKeys((key) => {
    const option = options[Number(key) - 1];
    if (!option || disabled) return false;
    onSelect(option.option_id);
    return true;
  });

  const color = (optionId: string) => {
    if (correct === optionId) return 'success';
    if (correct && selected === optionId) return 'error';
    return undefined;
  };

  return (
    <Stack spacing={1}>
      {options.map((option, index) => (
        <Button
          key={option.option_id}
          variant={color(option.option_id) ? 'contained' : 'outlined'}
          color={color(option.option_id) ?? 'primary'}
          onClick={() => !disabled && onSelect(option.option_id)}
          sx={{ justifyContent: 'flex-start', textAlign: 'left', py: 1.5, pointerEvents: disabled ? 'none' : 'auto' }}
        >
          {index + 1}. {option.translation}
        </Button>
      ))}
    </Stack>
  );
}
