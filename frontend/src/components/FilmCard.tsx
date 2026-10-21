import type { Film, User } from "../types/api";
import FilmCoverPlaceholder from "./FilmCoverPlaceholder";
import UserRating from "./UserRating";
import { getPosterUrl } from "../services/api";
import { useNavigate } from "react-router-dom";

type FilmCardProps = {
  film: Film;
  user: User;
  userRating?: string | number | null;
  onRate: (filmId: number) => void;
};

function getViewingStatus(dateWatched: string | null | undefined) {
  if (!dateWatched) return null;

  // Compare calendar dates in the user's local time zone.
  const today = new Date();
  const todayString = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  const watchedDate = dateWatched.slice(0, 10);

  return {
    label: watchedDate < todayString ? "Gledano" : "Gleda se",
    date: watchedDate,
  };
}

function formatDate(dateString: string) {
  const parts = dateString.split("-");

  if (parts.length !== 3) return dateString;

  return `${parts[2]}.${parts[1]}.${parts[0]}.`;
}

function FilmCard({
  film,
  user,
  userRating,
  onRate,
}: FilmCardProps) {  const viewingStatus = getViewingStatus(film.date_watched);
  const rating = userRating ?? film.my_rating;
  const navigate = useNavigate();
  return (
    <article className="film-card">
      {getPosterUrl(film.poster) ? (
        
        <div className="film-poster-container">
          <img
            className="film-poster-background"
            src={getPosterUrl(film.poster)!}
            alt=""
            aria-hidden="true"
            loading="lazy"
            decoding="async"
          />
          <img
            className="film-poster"
            src={getPosterUrl(film.poster)!}
            alt={`Poster for ${film.name_original}`}
            loading="lazy"
            decoding="async"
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

      <div className="film-card-content">
        <div className="film-card-heading">
          
        <div className="film-title-row">
          <div>
            <h3>{film.name_croatian}</h3>
            <p className="film-original-title">{film.name_original}</p>
          </div>

          {user.capabilities.edit_films && (
            <button
              type="button"
              className="edit-button film-edit-button"
              aria-label="Uredi film"
              title="Uredi film"
              onClick={() => navigate(`/films/${film.id}/edit`)}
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
          )}
        </div>
      </div>

        <div className="film-card-details">
          {film.proposer && (
            <p className="film-proposer">
              {film.proposer.first_name} {film.proposer.last_name}
              {viewingStatus && (
                <>
                  {" | "}
                  {formatDate(viewingStatus.date)}
                </>
              )}
            </p>
          )}
        </div>

      {user.capabilities.rate_films && (
        <UserRating
          filmId={film.id}
          rating={rating}
          onRate={() => onRate(film.id)}
        />
      )}
      </div>
    </article>
  );
}

export default FilmCard;