import type { Film } from "../types/api";

export type LengthFilter = "all" | "short" | "feature";

export type RatedFilter = "all" | "rated" | "unrated";

export type FilmSort =
  | "watched-desc"
  | "title-asc"
  | "title-desc"
  | "year-desc"
  | "year-asc"
  | "rating-desc"
  | "rating-asc";

function normalizeSearchText(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLocaleLowerCase();
}

function getRating(film: Film): number | null {
  if (film.my_rating == null) {
    return null;
  }

  const rating = Number(film.my_rating);

  return Number.isFinite(rating) ? rating : null;
}

function getWatchedTime(film: Film): number {
  if (!film.date_watched) {
    return Number.NEGATIVE_INFINITY;
  }

  const time = new Date(film.date_watched).getTime();

  return Number.isNaN(time) ? Number.NEGATIVE_INFINITY : time;
}

/** Sorts rated films before unrated films, in the requested direction. */
function compareRatings(
  a: Film,
  b: Film,
  direction: "asc" | "desc",
): number {
  const ratingA = getRating(a);
  const ratingB = getRating(b);

  // Keep unrated films at the end for both sort directions.
  if (ratingA === null && ratingB === null) return 0;
  if (ratingA === null) return 1;
  if (ratingB === null) return -1;

  return direction === "asc"
    ? ratingA - ratingB
    : ratingB - ratingA;
}

export function filterAndSortFilms(
  films: Film[],
  searchQuery: string,
  lengthFilter: LengthFilter,
  ratedFilter: RatedFilter,
  sortBy: FilmSort,
): Film[] {
  const normalizedQuery = normalizeSearchText(searchQuery.trim());

  const filtered = films.filter((film) => {
    if (normalizedQuery) {
      const searchableText = [
        film.name_croatian,
        film.name_original,
        film.director,
        String(film.release_year),
      ]
        .filter(Boolean)
        .map(normalizeSearchText)
        .join(" ");

      if (!searchableText.includes(normalizedQuery)) {
        return false;
      }
    }

    if (lengthFilter === "short" && !film.short_film) return false;
    if (lengthFilter === "feature" && film.short_film) return false;

    const rating = getRating(film);

    if (ratedFilter === "rated" && rating === null) return false;
    if (ratedFilter === "unrated" && rating !== null) return false;

    return true;
  });

  return [...filtered].sort((a, b) => {
    switch (sortBy) {
      case "title-asc":
        return normalizeSearchText(a.name_croatian).localeCompare(
          normalizeSearchText(b.name_croatian),
        );

      case "title-desc":
        return normalizeSearchText(b.name_croatian).localeCompare(
          normalizeSearchText(a.name_croatian),
        );

      case "year-desc":
        return b.release_year - a.release_year;

      case "year-asc":
        return a.release_year - b.release_year;

      case "rating-desc":
        return compareRatings(a, b, "desc");

      case "rating-asc":
        return compareRatings(a, b, "asc");

      case "watched-desc":
      default: {
        const watchedA = getWatchedTime(a);
        const watchedB = getWatchedTime(b);

        if (watchedA !== watchedB) {
          return watchedB - watchedA;
        }

        // Same watched date: larger ordinal number comes first.
        const ordinalA = Number(a.ordinal_number) || 0;
        const ordinalB = Number(b.ordinal_number) || 0;

        return ordinalB - ordinalA;

      } 
    }
  });
}