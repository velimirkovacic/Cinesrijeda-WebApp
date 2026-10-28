import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import FilmCoverPlaceholder from "../components/FilmCoverPlaceholder";
import UserRating from "../components/UserRating";
import { getFilm, getPosterUrl } from "../services/api";
import type { Film, User } from "../types/api";

type FilmDetailsPageProps = {
  user: User;
  films: Film[];
  onRate: (filmId: number) => void;
};

function formatDate(date: string | null | undefined): string {
  if (!date) return "Nije navedeno";

  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return "Nije navedeno";
  }

  const day = String(parsedDate.getDate());
    const month = String(parsedDate.getMonth() + 1);
    const year = parsedDate.getFullYear();

    return `${day}.${month}.${year}.`;
}

function formatCountries(countries: unknown): string {
  if (!Array.isArray(countries)) return "";

  return countries
    .map((country: unknown) => {
      if (typeof country === "string") {
        return country;
      }

      if (country && typeof country === "object") {
        const item = country as Record<string, unknown>;

        const name =
          item.name_croatian ??
          item.name ??
          item.name_original ??
          item.country_name ??
          item.label;

        if (typeof name === "string") {
          return name;
        }

        if (item.country && typeof item.country === "object") {
          const nested = item.country as Record<string, unknown>;
          const nestedName = nested.name_croatian ?? nested.name;

          if (typeof nestedName === "string") {
            return nestedName;
          }
        }
      }

      return "";
    })
    .filter((name: string) => name.trim() !== "")
    .join(", ");
}

function FilmDetailsPage({
  user,
  films,
  onRate,
}: FilmDetailsPageProps) {
  const { id } = useParams<{ id: string }>();

  const [film, setFilm] = useState<Film | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;

    async function loadFilm() {
      if (!id || !Number.isInteger(Number(id)) || Number(id) <= 0) {
        if (isMounted) {
          setError("Neispravan ID filma.");
          setIsLoading(false);
        }
        return;
      }

      try {
        const result = await getFilm(Number(id));

        if (isMounted) {
          setFilm(result);
          setError("");
        }
      } catch {
        if (isMounted) {
          setError(
            "Film nije pronađen ili ga trenutno nije moguće učitati.",
          );
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    loadFilm();

    return () => {
      isMounted = false;
    };
  }, [id]);

  const currentFilm =
    films.find((catalogueEntry) => catalogueEntry.id === Number(id)) ?? film;

  if (isLoading) {
    return (
      <main className="film-details-page">
        <header className="film-details-page-header">
          <p className="film-details-eyebrow">CINETЕKA</p>
          <h1>Detalji filma</h1>
        </header>

        <p className="film-details-message">Učitavanje filma...</p>
      </main>
    );
  }

  if (error || !currentFilm) {
    return (
      <main className="film-details-page">
        <header className="film-details-page-header">
          <p className="film-details-eyebrow">CINETЕКА</p>
          <h1>Detalji filma</h1>
        </header>

        <div className="film-details-error" role="alert">
          {error || "Film nije pronađen."}
        </div>

      </main>
    );
  }

  const posterUrl = getPosterUrl(currentFilm.poster);
  const countries = formatCountries(currentFilm.countries);

  return (
    <main className="film-details-page">
      <header className="film-details-page-header">
        <p className="film-details-eyebrow">CINETЕКА</p>
        <h1>Detalji filma</h1>
      </header>

      <article className="film-details-card">
        <div className="film-details-poster">
          {posterUrl ? (
            <img
              src={posterUrl}
              alt={`Poster filma ${currentFilm.name_original}`}
            />
          ) : (
            <FilmCoverPlaceholder
              className="film-details-placeholder"
              director={currentFilm.director}
              releaseYear={currentFilm.release_year}
              countries={currentFilm.countries}
            />
          )}
        </div>

        <div className="film-details-content">
          <div className="film-details-title-row">
            <div className="film-details-heading">
              <h2>{currentFilm.name_croatian}</h2>

              {currentFilm.name_original !== currentFilm.name_croatian && (
                <p className="film-details-original-title">
                  {currentFilm.name_original}
                </p>
              )}
            </div>

            {user.capabilities.edit_films && (
              <Link
                to={`/films/${currentFilm.id}/edit`}
                className="edit-button film-edit-button film-details-edit"
                aria-label="Uredi film"
                title="Uredi film"
              >
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M12 20h9" />
                  <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L8 18l-4 1 1-4Z" />
                </svg>
              </Link>
            )}
          </div>

          {currentFilm.director && (
            <p className="film-details-director">{currentFilm.director}</p>
          )}

          <dl className="film-details-metadata">
            <div>
              <dt>Godina</dt>
              <dd>{currentFilm.release_year || "Nije navedeno"}</dd>
            </div>

            <div>
              <dt>Trajanje</dt>
              <dd>
                {currentFilm.length_minutes > 0
                  ? `${currentFilm.length_minutes} min`
                  : "Nije navedeno"}
              </dd>
            </div>

            <div>
              <dt>Zemlje</dt>
              <dd>{countries || "Nije navedeno"}</dd>
            </div>

            <div>
              <dt>Projekcija</dt>
              <dd>{formatDate(currentFilm.date_watched)}</dd>
            </div>

            {currentFilm.proposer && (
              <div>
                <dt>Predlagatelj</dt>
                <dd>
                  {currentFilm.proposer.first_name} {currentFilm.proposer.last_name}
                </dd>
              </div>
            )}

            <div>
              <dt>Tema</dt>
              <dd>
                {currentFilm.theme ? (
                  <>
                    {currentFilm.theme.name}
                    <span className="film-details-theme-year">
                      {" "}
                      ({currentFilm.theme.month}/{currentFilm.theme.year})
                    </span>
                  </>
                ) : (
                  "Nije navedena"
                )}
              </dd>
            </div>

<div className="film-details-rating-row">
  <div>
    <dt>IMDb</dt>
    <dd>{currentFilm.rating_imdb ?? "Nije navedeno"}</dd>
  </div>

  <div>
    <dt>Letterboxd</dt>
    <dd>{currentFilm.rating_letterboxd ?? "Nije navedeno"}</dd>
  </div>
</div>

{user.capabilities.rate_films && (
  <div className="film-details-own-rating">
    <UserRating
      filmId={currentFilm.id}
      rating={currentFilm.my_rating}
      onRate={() => onRate(currentFilm.id)}
    />
  </div>
)}          </dl>
        </div>
      </article>
    </main>
  );
}

export default FilmDetailsPage;