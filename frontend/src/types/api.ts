export type Capabilities = {
  view_films: boolean;
  add_films: boolean;
  edit_films: boolean;
  delete_films: boolean;
  rate_films: boolean;
  view_my_ratings: boolean;
  change_password: boolean;
};

export type User = {
  id: number;
  username: string;
  first_name: string | null;
  last_name: string | null;
  capabilities: Capabilities;
};

export type Country = {
  id: number;
  name: string;
};

export type Proposer = {
  id: number;
  first_name: string;
  last_name: string;
};

export type Theme = {
  id: number;
  name: string;
  year: number;
  month: number;
  description: string;
};

export type ThemeProposal = {
  id: number;
  name: string;
  description: string;
  inspiration: string;
  reference_films: string;
  proposer: string;
};

export type ThemeScoreContribution = {
  proposer: string;
  points: number;
};

export type ThemeElection = {
  year: number;
  month: number;
  target_year: number;
  target_month: number;
  phase: "proposals" | "voting" | "finished";
  eligible: boolean;
  own_proposal_id: number | null;
  has_voted: boolean;
  ranking: number[] | null;
  ballots_count: number;
  voters_count: number;
  winner_id: number | null;
  scores: Record<string, number> | null;
  score_breakdown: Record<string, ThemeScoreContribution[]> | null;
  proposals: ThemeProposal[];
};

export type Film = {
  id: number;
  ordinal_number: number;

  name_croatian: string;
  name_original: string;
  director: string;

  short_film: boolean;
  title_spoken: boolean | null;

  release_year: number;
  length_minutes: number;

  rating_imdb: string | number | null;
  rating_letterboxd: string | number | null;
  my_rating: number | string | null;
  cinerating: number | string | null;

  poster: string | null;

  countries: Country[];
  proposer: Proposer;
  theme: Theme | null;

  date_watched: string;
};

export type MyRating = {
  id: number;
  film: number;
  name_croatian: string;
  rating: string;
};

export type FilmRating = {
  id: number;
  rater_name: string;
  rating: string | number;
};