
import { useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import FilmCard from "../components/FilmCard";
import FilmSearch from "../components/FilmSearch";
import RatingDialog from "../components/RatingDialog";

import {
  filterAndSortFilms,
  type FilmSort,
  type LengthFilter,
  type RatedFilter,
} from "../utils/filmFilters";

import type { Film, User } from "../types/api";

type CinetekaPageProps = {
  films: Film[];
  user: User;
  onRatingSaved: () => Promise<void>;
};


const FILTERS_KEY = "cineteka-filters";

type SavedFilters = {
  searchQuery: string;
  lengthFilter: LengthFilter;
  ratedFilter: RatedFilter;
  sortBy: FilmSort;
};

function loadFilters(): SavedFilters {
  const defaults: SavedFilters = {
    searchQuery: "",
    lengthFilter: "all",
    ratedFilter: "all",
    sortBy: "watched-desc",
  };

  try {
    const saved = sessionStorage.getItem(FILTERS_KEY);
    return saved ? { ...defaults, ...JSON.parse(saved) } : defaults;
  } catch {
    return defaults;
  }
}


function CinetekaPage({
  films,
  user,
  onRatingSaved,
}: CinetekaPageProps) {
const [initialFilters] = useState(loadFilters);

const [searchQuery, setSearchQuery] = useState(
  initialFilters.searchQuery,
);
const [lengthFilter, setLengthFilter] = useState<LengthFilter>(
  initialFilters.lengthFilter,
);
const [ratedFilter, setRatedFilter] = useState<RatedFilter>(
  initialFilters.ratedFilter,
);
const [sortBy, setSortBy] = useState<FilmSort>(
  initialFilters.sortBy,
);

const [searchFocused, setSearchFocused] = useState(false);
const [ratingFilmId, setRatingFilmId] = useState<number | null>(null);


const location = useLocation();
const navigate = useNavigate();
const ratingFilm = films.find((film) => film.id === ratingFilmId) ?? null;

useEffect(() => {
  function handleResetFilters() {
    setSearchQuery("");
    setLengthFilter("all");
    setRatedFilter("all");
    setSortBy("watched-desc");
    setSearchFocused(false);
    sessionStorage.removeItem(FILTERS_KEY);
  }

  window.addEventListener("reset-cineteka-filters", handleResetFilters);

  return () => {
    window.removeEventListener("reset-cineteka-filters", handleResetFilters);
  };
}, []);


  useEffect(() => {
    sessionStorage.setItem(
      FILTERS_KEY,
      JSON.stringify({
        searchQuery,
        lengthFilter,
        ratedFilter,
        sortBy,
      }),
    );
  }, [searchQuery, lengthFilter, ratedFilter, sortBy]);

  // Scroll to the top when requested by navigation state.
  useEffect(() => {
    if (!location.state?.scrollToTop) {
      return;
    }

    window.scrollTo(0, 0);

    navigate(location.pathname, {
      replace: true,
      state: null,
    });
  }, [location.pathname, location.state, navigate]);

  // Filter and sort films whenever the relevant inputs change.
  const filteredFilms = useMemo(
    () =>
      filterAndSortFilms(
        films,
        searchQuery,
        lengthFilter,
        ratedFilter,
        sortBy,
      ),
    [
      films,
      searchQuery,
      lengthFilter,
      ratedFilter,
      sortBy,
    ],
  );

  return (
    <div className="app-page">
      <main className="cineteka-page">
        <div className="page-heading">
          <h1>Cineteka</h1>

              {user.capabilities.add_films && (
                <button
                  className="primary-button"
                  onClick={() => navigate("/films/new")}
                >
                  Dodaj film
                </button>
              )}
        </div>

        <FilmSearch
          query={searchQuery}
          onQueryChange={setSearchQuery}
          lengthFilter={lengthFilter}
          onLengthFilterChange={setLengthFilter}
          ratedFilter={ratedFilter}
          onRatedFilterChange={setRatedFilter}
          sortBy={sortBy}
          onSortChange={setSortBy}
          searchFocused={searchFocused}
          onSearchFocusedChange={setSearchFocused}
          canSortByRating={user.capabilities.rate_films}
        />

        <section
          className={`film-results ${
            searchFocused ? "search-focused" : ""
          }`}
        >
          {filteredFilms.length > 0 ? (
            <div className="film-grid">
              {filteredFilms.map((film) => (
                <FilmCard
                  key={film.id}
                  user={user}
                  film={film}
                  userRating={film.my_rating}
                  onRate={setRatingFilmId}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <p>Nema filmova koji odgovaraju pretrazi.</p>
            </div>
          )}
        </section>
      </main>

      {ratingFilm && (
        <RatingDialog
          film={ratingFilm}
          films={films}
          onClose={() => setRatingFilmId(null)}
          onRatingSaved={onRatingSaved}
        />
      )}
    </div>
  );
}

export default CinetekaPage;