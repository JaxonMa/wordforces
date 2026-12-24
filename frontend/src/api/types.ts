export type Judgment = 'known' | 'fuzzy' | 'unknown';
export type BookId = 'cet4' | 'cet6' | 'ielts' | 'toefl' | 'all';
export type Step = 'idle' | 'loading' | 'question_ready' | 'submitting' | 'feedback' | 'completed' | 'error';

export interface Range {
  min: number;
  max: number;
}

export interface RankInfo {
  tier_key: string;
  tier_name: string;
  color_hex: string;
  min_rating: number;
  max_rating: number | null;
}

export interface UserProfile {
  id: number;
  username: string;
  rating: number;
  max_rating: number;
  is_calibrated: boolean;
  championship_unlocked: boolean;
  vocab_estimate: Range;
  rank: RankInfo;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  user: UserProfile;
}

export interface WordDetail {
  word: string;
  rating: number;
  books: string[];
  us_phonetic: string | null;
  uk_phonetic: string | null;
  translations: { type: string; translation: string }[];
  phrases: { phrase: string; translation: string }[];
  sentences: { sentence: string; translation: string }[];
}

export interface PlacementQuestion {
  question_index: number;
  word: string;
  word_rating: number;
  us_phonetic: string | null;
  uk_phonetic: string | null;
}

export interface PlacementStart {
  session_id: string;
  total_questions: number;
  current_index: number;
  current_estimated_rating: number;
  question: PlacementQuestion | null;
}

export interface PlacementAnswer {
  word_detail: WordDetail;
  rating_before: number;
  rating_after: number;
  delta: number;
  is_completed: boolean;
  next_question: PlacementQuestion | null;
}

export interface PlacementResult {
  final_rating: number;
  vocab_estimate: Range;
  rank: RankInfo;
  known_count: number;
  fuzzy_count: number;
  unknown_count: number;
}
