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
}: FilmCardProps) {
  const viewingStatus = getViewingStatus(film.date_watched);
  const rating = userRating ?? film.my_rating;
  const navigate = useNavigate();

  function openFilmDetails() {
    navigate(`/films/${film.id}`);
  }

  function handleCardKeyDown(
    event: React.KeyboardEvent<HTMLElement>,
  ) {
    if (event.target !== event.currentTarget) return;

    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openFilmDetails();
    }
  }

  return (
    <article
      className="film-card"
      role="link"
      tabIndex={0}
      aria-label={`Detalji filma ${film.name_croatian}`}
      onClick={openFilmDetails}
      onKeyDown={handleCardKeyDown}
    >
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
            alt={`Poster filma ${film.name_original}`}
            loading="lazy"
            decoding="async"
          />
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
              <p className="film-original-title">
                {film.name_original}
              </p>
            </div>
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
          <div
            className="film-card-rating"
            onClick={(event) => event.stopPropagation()}
            onKeyDown={(event) => event.stopPropagation()}
          >
            <UserRating
              filmId={film.id}
              rating={rating}
              onRate={() => onRate(film.id)}
            />
          </div>
        )}
      </div>
    </article>
  );
}

export default FilmCard;