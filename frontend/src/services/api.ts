
import type {
  Country,
  Film,
  FilmRating,
  Proposer,
  Theme,
  ThemeElection,
  User,
} from "../types/api";

const API_BASE = "/api";
const MEDIA_BASE_URL = "";

export async function ensureCsrfCookie(): Promise<string> {
  await apiRequest<{ detail: string }>("/auth/csrf/", {
    method: "GET",
  });

  const token = getCookie("csrftoken");

  if (!token) {
    throw new Error(
      "CSRF cookie was not set. Check the Django CSRF endpoint and cookie settings."
    );
  }

  return token;
}

// Shared response handling
async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null);

    const message =
      body?.current_password?.[0] ??
      body?.new_password?.[0] ??
      body?.confirm_password?.[0] ??
      body?.detail ??
      body?.non_field_errors?.[0] ??
      body?.poster?.[0] ??
      `Došlo je do greške (${response.status}). Pokušajte ponovno.`;

    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

// Shared request configuration
async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: "include",
  });

  return handleResponse<T>(response);
}

// CSRF helpers
function getCookie(name: string): string | null {
  const prefix = `${name}=`;

  const cookie = document.cookie
    .split(";")
    .map((item) => item.trim())
    .find((item) => item.startsWith(prefix));

  return cookie
    ? decodeURIComponent(cookie.slice(prefix.length))
    : null;
}

function csrfHeaders(): HeadersInit {
  const token = getCookie("csrftoken");

  return token ? { "X-CSRFToken": token } : {};
}

function jsonHeaders(): HeadersInit {
  return {
    "Content-Type": "application/json",
    ...csrfHeaders(),
  };
}

// Authentication
export function getCurrentUser(): Promise<User> {
  return apiRequest<User>("/auth/me/");
}

export async function login(
  username: string,
  password: string
): Promise<User> {
  const csrfToken = await ensureCsrfCookie();

  return apiRequest<User>("/auth/login/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
    body: JSON.stringify({ username, password }),
  });
}

export async function guestLogin(): Promise<User> {
  const csrfToken = await ensureCsrfCookie();

  return apiRequest<User>("/auth/guest/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
  });
}

export function logout(): Promise<void> {
  return apiRequest<void>("/auth/logout/", {
    method: "POST",
    headers: csrfHeaders(),
  });
}

// Films
export function getFilms(): Promise<Film[]> {
  return apiRequest<Film[]>("/films/");
}

export function getFilm(filmId: number): Promise<Film> {
  return apiRequest<Film>(`/films/${filmId}/`);
}

export function getOtherFilmRatings(filmId: number): Promise<FilmRating[]> {
  return apiRequest<FilmRating[]>(`/films/${filmId}/ratings/`);
}


export function updateRating(
  filmId: number,
  rating: string,
): Promise<void> {
  return apiRequest<void>(`/ratings/${filmId}/`, {
    method: "PATCH",
    headers: jsonHeaders(),
    body: JSON.stringify({ rating }),
  });
}

export function createRating(
  filmId: number,
  rating: string,
): Promise<void> {
  return apiRequest<void>("/ratings/", {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify({
      film: filmId,
      rating,
    }),
  });
}

// Film write data
export type FilmWriteData = {
  name_croatian: string;
  name_original: string;
  director: string;
  short_film: boolean;
  title_spoken: boolean | null;
  release_year: number;
  length_minutes: number;
  rating_imdb: string | null;
  rating_letterboxd: string | null;
  poster?: File | null;
  countries: number[];
  proposer: number;
  theme: number | null;
  date_watched: string;
};

type FilmRequest = {
  body: BodyInit;
  headers: HeadersInit;
};

function buildFilmRequestBody(
  data: Partial<FilmWriteData>,
): FilmRequest {
  // JSON is used when no new poster is uploaded.
  if (!data.poster) {
    const jsonData = { ...data };
    delete jsonData.poster;

    return {
      body: JSON.stringify(jsonData),
      headers: jsonHeaders(),
    };
  }

  // Multipart form data is required for poster uploads.
  const formData = new FormData();

  Object.entries(data).forEach(([key, value]) => {
    if (key === "poster" || value === undefined) {
      return;
    }

    if (key === "countries" && Array.isArray(value)) {
      value.forEach((countryId) => {
        formData.append("countries", String(countryId));
      });

      return;
    }

    formData.append(
      key,
      value === null ? "" : String(value),
    );
  });

  formData.append("poster", data.poster);

  return {
    body: formData,
    headers: csrfHeaders(),
  };
}

export function createFilm(
  data: FilmWriteData,
): Promise<Film> {
  const request = buildFilmRequestBody(data);

  return apiRequest<Film>("/films/", {
    method: "POST",
    headers: request.headers,
    body: request.body,
  });
}

export function updateFilm(
  filmId: number,
  data: Partial<FilmWriteData>,
): Promise<Film> {
  const request = buildFilmRequestBody(data);

  return apiRequest<Film>(`/films/${filmId}/`, {
    method: "PATCH",
    headers: request.headers,
    body: request.body,
  });
}

// Poster URLs
export function getPosterUrl(
  poster: string | null,
): string | null {
  if (!poster) {
    return null;
  }

  if (/^https?:\/\//.test(poster)) {
    return poster;
  }

  return `${MEDIA_BASE_URL}${poster.startsWith("/") ? "" : "/"}${poster}`;
}

// Reference data
export function getCountries(): Promise<Country[]> {
  return apiRequest<Country[]>("/countries/");
}

export function getProposers(): Promise<Proposer[]> {
  return apiRequest<Proposer[]>("/proposers/");
}

export function getThemes(): Promise<Theme[]> {
  return apiRequest<Theme[]>("/themes/");
}

export function getThemeElection(): Promise<ThemeElection> {
  return apiRequest<ThemeElection>("/theme-voting/");
}

export function saveThemeProposal(data: {
  name: string;
  description: string;
  inspiration: string;
  reference_films: string;
}): Promise<ThemeElection> {
  return apiRequest<ThemeElection>("/theme-voting/", {
    method: "PUT",
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
}

export function submitThemeBallot(ranking: number[]): Promise<ThemeElection> {
  return apiRequest<ThemeElection>("/theme-voting/ballot/", {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify({ ranking }),
  });
}


export type ChangePasswordData = {
  current_password: string;
  new_password: string;
  confirm_password: string;
};

export async function changePassword(
  data: ChangePasswordData,
): Promise<{ detail: string }> {
  const csrfToken = await ensureCsrfCookie();

  return apiRequest<{ detail: string }>("/auth/change-password/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },
    body: JSON.stringify(data),
  });
}