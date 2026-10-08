import type { Film } from "../types/api";
import FilmCoverPlaceholder from "./FilmCoverPlaceholder";
import UserRating from "./UserRating";
import { getPosterUrl } from "../services/api";
import { useNavigate } from "react-router-dom";

type FeaturedFilmProps = {
  film: Film;
  userRating?: string | number | null;
  onRatingSaved: () => Promise<void>;
};

function FeaturedFilm({
  film,
  userRating,
  onRatingSaved,
}: FeaturedFilmProps) {  
  const posterUrl = getPosterUrl(film.poster);
  const navigate = useNavigate();

  return (
    <article className="featured-film">
      <div className="featured-film-cover">
        {posterUrl ? (
          <div className="film-poster-container">
            <img
              className="film-poster-background"
              src={posterUrl}
              alt=""
              aria-hidden="true"
            />
            <img
              className="film-poster"
              src={posterUrl}
              alt={`Poster for ${film.name_original}`}
            />

            <div className="film-cover-overlay film-poster-overlay">
              <p>{film.director}</p>
              <p>{film.release_year}</p>
              {film.countries.length > 0 && (
              <p>
                {typeof film.countries[0] === "string"
                  ? film.countries[0]
                  : (film.countries[0] as { id: number; name: string }).name}
              </p>
              )}
            </div>
          </div>
        ) : (
          <FilmCoverPlaceholder
            director={film.director}
            releaseYear={film.release_year}
            countries={film.countries}
          />
        )}
      </div>

      <div className="featured-film-content">
        <p className="featured-film-label">Najnoviji film</p>

        <div className="featured-film-title-row">
          <h2>{film.name_croatian}</h2>

          <button
            type="button"
            className="edit-button film-edit-button"
            aria-label="Uredi film"
            title="Uredi film"
onClick={() => {
  window.scrollTo(0, 0);
  navigate(`/films/${film.id}/edit`);
}}          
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
          </button>
        </div>

        <p className="featured-film-original">{film.name_original}</p>
        <p className="featured-film-director">{film.director}</p>

        <div className="featured-film-meta">
          <span>{film.release_year}</span>
          <span>|</span>
          <span>{film.director}</span>
          <span>|</span>
          <span>{film.length_minutes} min</span>
        </div>

<UserRating
  filmId={film.id}
  rating={userRating}
  onRatingSaved={onRatingSaved}
/>     

 </div>
    </article>
  );
}

export default FeaturedFilm;