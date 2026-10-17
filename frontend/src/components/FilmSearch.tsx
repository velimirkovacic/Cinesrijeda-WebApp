import type {
  FilmSort,
  LengthFilter,
  RatedFilter,
} from "../utils/filmFilters";

type FilmSearchProps = {
  query: string;
  onQueryChange: (value: string) => void;

  lengthFilter: LengthFilter;
  onLengthFilterChange: (value: LengthFilter) => void;

  ratedFilter: RatedFilter;
  onRatedFilterChange: (value: RatedFilter) => void;

  canSortByRating: boolean;

  sortBy: FilmSort;
  onSortChange: (value: FilmSort) => void;

  searchFocused: boolean;
  onSearchFocusedChange: (focused: boolean) => void;

};

function FilmSearch({
  query,
  onQueryChange,
  lengthFilter,
  onLengthFilterChange,
  ratedFilter,
  canSortByRating,
  onRatedFilterChange,
  sortBy,
  onSortChange,
  searchFocused,
onSearchFocusedChange,
}: FilmSearchProps) {
  return (
    <section
  className={`film-search ${searchFocused ? "search-active" : ""}`}
>
      <div className="film-search-main">
        <label htmlFor="film-search-input">
          Pretraži filmove
        </label>

<input
  id="film-search-input"
  type="search"
  value={query}
  onChange={(event) => onQueryChange(event.target.value)}
  onFocus={() => onSearchFocusedChange(true)}
  onBlur={() => onSearchFocusedChange(false)}
  placeholder="Naslov, redatelj ili godina..."
/>
      </div>

      <div
  className={`film-search-filters ${
    searchFocused ? "filters-collapsed" : ""
  }`}
>
        <div className="film-filter">
          <span>Duljina filma</span>

          <div className="film-filter-options">
            <button
              type="button"
              className={lengthFilter === "short" ? "active" : ""}
              onClick={() => onLengthFilterChange("short")}
            >
              Kratki
            </button>

            <button
              type="button"
              className={lengthFilter === "feature" ? "active" : ""}
              onClick={() => onLengthFilterChange("feature")}
            >
              Dugi
            </button>

            <button
              type="button"
              className={lengthFilter === "all" ? "active" : ""}
              onClick={() => onLengthFilterChange("all")}
            >
              Svi
            </button>
          </div>
        </div>
          {canSortByRating && (
            <div className="film-filter">
              <span>Ocijenjeno</span>

              <div className="film-filter-options">
                <button
                  type="button"
                  className={ratedFilter === "rated" ? "active" : ""}
                  onClick={() => onRatedFilterChange("rated")}
                >
                  Da
                </button>

                <button
                  type="button"
                  className={ratedFilter === "unrated" ? "active" : ""}
                  onClick={() => onRatedFilterChange("unrated")}
                >
                  Ne
                </button>

                <button
                  type="button"
                  className={ratedFilter === "all" ? "active" : ""}
                  onClick={() => onRatedFilterChange("all")}
                >
                  Svi
                </button>
              </div>
            </div>
          )}

        <div className="film-filter">
          <span>Poredaj</span>

          <div className="film-filter-options film-sort-options">
            <button
              type="button"
              className={sortBy === "watched-desc" ? "active" : ""}
              onClick={() => onSortChange("watched-desc")}
            >
              Nedavno gledano
            </button>

            <button
              type="button"
              className={sortBy === "year-desc" ? "active" : ""}
              onClick={() => onSortChange("year-desc")}
            >
              Najnoviji
            </button>

            <button
              type="button"
              className={sortBy === "year-asc" ? "active" : ""}
              onClick={() => onSortChange("year-asc")}
            >
              Najstariji
            </button>

            {canSortByRating && (
              <>
                <button
                  type="button"
                  className={sortBy === "rating-desc" ? "active" : ""}
                  onClick={() => onSortChange("rating-desc")}
                >
                  Ocjena ↓
                </button>

                <button
                  type="button"
                  className={sortBy === "rating-asc" ? "active" : ""}
                  onClick={() => onSortChange("rating-asc")}
                >
                  Ocjena ↑
                </button>
              </>
            )}          
          </div>
        </div>
      </div>
    </section>
  );
}

export default FilmSearch;