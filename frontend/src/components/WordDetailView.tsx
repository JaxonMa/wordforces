// AI 辅助生成，见根目录 README.md
import { Box, Chip, Stack, Typography } from '@mui/material';
import type { WordDetail } from '../api/types';

export function Phonetics({ us, uk }: { us: string | null; uk: string | null }) {
  return (
    <Typography color="text.secondary">
      {us && `美 /${us}/`}
      {us && uk && ' · '}
      {uk && `英 /${uk}/`}
    </Typography>
  );
}

export function WordDetailView({ detail }: { detail: WordDetail }) {
  return (
    <Stack spacing={1.5} textAlign="left">
      <Stack direction="row" gap={1} flexWrap="wrap">
        <Chip size="small" label={`Rating ${detail.rating}`} />
        {detail.books.map((book) => (
          <Chip key={book} size="small" variant="outlined" label={book.toUpperCase()} />
        ))}
      </Stack>
      <Box>
        {detail.translations.slice(0, 5).map((item) => (
          <Typography key={item.type + item.translation}>
            <Box component="span" color="text.secondary" mr={1}>
              {item.type}.
            </Box>
            {item.translation}
          </Typography>
        ))}
      </Box>
      {detail.phrases.slice(0, 3).map((item) => (
        <Typography key={item.phrase} variant="body2">
          <b>{item.phrase}</b> {item.translation}
        </Typography>
      ))}
      {detail.sentences.slice(0, 2).map((item) => (
        <Box key={item.sentence}>
          <Typography variant="body2">{item.sentence}</Typography>
          <Typography variant="body2" color="text.secondary">
            {item.translation}
          </Typography>
        </Box>
      ))}
    </Stack>
  );
}
