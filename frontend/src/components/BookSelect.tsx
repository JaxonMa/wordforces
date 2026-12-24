// AI 辅助生成，见根目录 README.md
import { Chip, Stack } from '@mui/material';
import type { BookId } from '../api/types';

const BOOKS: [BookId, string][] = [
  ['all', '全部'],
  ['cet4', '四级'],
  ['cet6', '六级'],
  ['ielts', '雅思'],
  ['toefl', '托福'],
];

export function BookSelect({ value, onChange }: { value: BookId; onChange: (book: BookId) => void }) {
  return (
    <Stack direction="row" gap={1} flexWrap="wrap">
      {BOOKS.map(([id, label]) => (
        <Chip
          key={id}
          label={label}
          color={value === id ? 'secondary' : 'default'}
          variant={value === id ? 'filled' : 'outlined'}
          onClick={() => onChange(id)}
        />
      ))}
    </Stack>
  );
}
