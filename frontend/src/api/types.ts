// AI 辅助生成，见根目录 README.md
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

export interface PracticeItem {
  word_detail: WordDetail;
  is_review: boolean;
  predicted_familiarity: number;
  stability_days: number | null;
  repetition: number;
  last_reviewed_at: string | null;
}

export interface PracticeQueue {
  due_count: number;
  new_count: number;
  items: PracticeItem[];
}

export interface ReviewResult {
  stability_days: number;
  repetition: number;
  lapses: number;
  next_review_at: string;
}

export interface PracticeStats {
  total_learned: number;
  due_now: number;
  average_familiarity: number;
  by_book: Record<string, { learned: number; mastered: number }>;
}

export interface Option {
  option_id: string;
  translation: string;
}

export interface RankedQuestion {
  match_id: string;
  word: string;
  word_rating: number;
  us_phonetic: string | null;
  uk_phonetic: string | null;
  options: Option[];
}

export interface ChampionshipQuestion {
  match_id: string;
  word_rating: number;
  word_length: number;
  first_letter: string;
  translations: { type: string; translation: string }[];
}

export interface MatchResult {
  is_correct: boolean;
  correct_option_id?: string;
  expected_word?: string;
  word_detail: WordDetail;
  rating_before: number;
  rating_after: number;
  delta: number;
  expected_score: number;
  k_factor: number;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface LeaderboardRow {
  position: number;
  user_id: number;
  username: string;
  rating: number;
  rank: RankInfo;
  is_calibrated: boolean;
}

export interface RatingPoint {
  id: number;
  mode: string;
  word: string | null;
  rating_after: number;
  delta: number;
  created_at: string;
}

export interface Conversion {
  direction: 'rating_to_vocab' | 'vocab_to_rating';
  vocab_range: Range | null;
  rating_range: Range | null;
  rank: RankInfo;
}

export interface DuelStatus {
  status: 'available' | 'unavailable';
  shadow_date: string | null;
  shadow_question_count: number | null;
  shadow_correct_count: number | null;
  unavailable_reason: string | null;
}

export interface DuelQuestion extends Omit<RankedQuestion, 'match_id'> {
  question_index: number;
}

export interface Duel {
  duel_id: string;
  shadow_date: string;
  total_questions: number;
  questions: DuelQuestion[];
}

export interface DuelAnswer {
  is_correct: boolean;
  correct_option_id: string;
  shadow_was_correct: boolean;
}

export interface DuelOutcome {
  total_questions: number;
  current_correct_count: number;
  shadow_correct_count: number;
  result: 'win' | 'lose' | 'draw';
}
