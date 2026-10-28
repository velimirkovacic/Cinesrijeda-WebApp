import {
  memo,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react";

import {
  createRating,
  getOtherFilmRatings,
  updateRating,
} from "../services/api";
import type { Film, FilmRating } from "../types/api";

type RatingDialogProps = {
  film: Film;
  films: Film[];
  onClose: () => void;
  onRatingSaved: () => Promise<void>;
};

function formatRating(rating: string | number | null) {
  if (rating == null || rating === "") {
    return "Nije ocijenjeno";
  }

  const value = Number(rating);
  return Number.isFinite(value) ? value.toFixed(1) : String(rating);
}

const RATING_ROW_HEIGHT = 64;
const MAX_VISIBLE_RATING_ROWS = 4;
const VISIBLE_RATING_ROWS = 12;
const RATING_LIST_OVERSCAN = 6;

type RatingListItem = {
  id: number;
  title: string;
  subtitle?: string;
  rating: string | number | null;
};

const RatingList = memo(function RatingList({
  items,
  fillAvailableHeight = false,
}: {
  items: RatingListItem[];
  fillAvailableHeight?: boolean;
}) {
  const [firstVisibleIndex, setFirstVisibleIndex] = useState(0);
  const startIndex = Math.max(
    0,
    firstVisibleIndex - RATING_LIST_OVERSCAN,
  );
  const endIndex = Math.min(
    items.length,
    firstVisibleIndex + VISIBLE_RATING_ROWS + RATING_LIST_OVERSCAN,
  );

  return (
    <div
      className={`rating-dialog-list-viewport ${
        fillAvailableHeight ? "rating-dialog-list-viewport-fill" : ""
      }`}
      style={
        fillAvailableHeight
          ? undefined
          : {
              height:
                Math.min(items.length, MAX_VISIBLE_RATING_ROWS) *
                RATING_ROW_HEIGHT,
            }
      }
      onScroll={(event) => {
        setFirstVisibleIndex(
          Math.floor(event.currentTarget.scrollTop / RATING_ROW_HEIGHT),
        );
      }}
    >
      <ul
        className="rating-dialog-list"
        style={{
          paddingBlockStart: startIndex * RATING_ROW_HEIGHT,
          paddingBlockEnd: (items.length - endIndex) * RATING_ROW_HEIGHT,
        }}
      >
        {items.slice(startIndex, endIndex).map((item) => (
          <li key={item.id}>
            <div>
              <strong>{item.title}</strong>
              {item.subtitle && <span>{item.subtitle}</span>}
            </div>
            <span className="rating-dialog-list-score">
              {formatRating(item.rating)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
});

function RatingDialog({
  film,
  films,
  onClose,
  onRatingSaved,
}: RatingDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [selectedRating, setSelectedRating] = useState(
    film.my_rating == null ? "5.0" : Number(film.my_rating).toFixed(1),
  );
  const [savedRating, setSavedRating] = useState<string | null>(null);
  const [hasSavedRating, setHasSavedRating] = useState(
    film.my_rating != null,
  );
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [otherRatings, setOtherRatings] = useState<FilmRating[]>([]);
  const [isLoadingOtherRatings, setIsLoadingOtherRatings] = useState(false);
  const [otherRatingsError, setOtherRatingsError] = useState("");
  const [isCommunityRatingsVisible, setIsCommunityRatingsVisible] =
    useState(false);
  const [hasLoadedOtherRatings, setHasLoadedOtherRatings] = useState(false);

  const currentRating = savedRating ?? film.my_rating;
  const ratedFilms = useMemo(
    () =>
      films
        .map((ratedFilm) =>
          ratedFilm.id === film.id
            ? { ...ratedFilm, my_rating: currentRating }
            : ratedFilm,
        )
        .filter((ratedFilm) => ratedFilm.my_rating != null)
        .sort((first, second) => {
          const ratingDifference =
            Number(second.my_rating) - Number(first.my_rating);

          return ratingDifference ||
            first.name_croatian.localeCompare(second.name_croatian, "hr");
        }),
    [films, film.id, currentRating],
  );
  const otherRatingItems = useMemo(
    () =>
      otherRatings.map((rating) => ({
        id: rating.id,
        title: rating.rater_name,
        rating: rating.rating,
      })),
    [otherRatings],
  );
  const personalRatingItems = useMemo(
    () =>
      ratedFilms.map((ratedFilm) => ({
        id: ratedFilm.id,
        title: ratedFilm.name_croatian,
        subtitle: ratedFilm.name_original,
        rating: ratedFilm.my_rating,
      })),
    [ratedFilms],
  );

  useEffect(() => {
    const dialog = dialogRef.current;

    if (!dialog) {
      return;
    }

    dialog.showModal();

    return () => {
      if (dialog.open) {
        dialog.close();
      }
    };
  }, []);

  useEffect(() => {
    if (!isCommunityRatingsVisible || hasLoadedOtherRatings) {
      return;
    }

    let cancelled = false;

    async function loadOtherRatings() {
      setIsLoadingOtherRatings(true);
      setOtherRatingsError("");

      try {
        const ratings = await getOtherFilmRatings(film.id);

        if (!cancelled) {
          setOtherRatings(ratings);
          setHasLoadedOtherRatings(true);
        }
      } catch (loadError) {
        if (!cancelled) {
          setOtherRatingsError(
            loadError instanceof Error
              ? loadError.message
              : "Nije moguće učitati ocjene drugih korisnika.",
          );
        }
      } finally {
        if (!cancelled) {
          setIsLoadingOtherRatings(false);
        }
      }
    }

    void loadOtherRatings();

    return () => {
      cancelled = true;
    };
  }, [film.id, hasLoadedOtherRatings, isCommunityRatingsVisible]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const normalizedRating = selectedRating.trim().replace(",", ".");
    const value = Number(normalizedRating);

    if (
      !/^\d+(?:\.\d)?$/.test(normalizedRating) ||
      !Number.isFinite(value) ||
      value < 0.5 ||
      value > 5
    ) {
      setError("Unesite ocjenu od 0.5 do 5.0 s najviše jednom decimalom.");
      return;
    }

    setIsSaving(true);
    setError("");

    try {
      if (hasSavedRating) {
        await updateRating(film.id, normalizedRating);
      } else {
        await createRating(film.id, normalizedRating);
      }
    } catch (saveError) {
      setError(
        saveError instanceof Error
          ? saveError.message
          : "Spremanje ocjene nije uspjelo. Pokušajte ponovno.",
      );
      setIsSaving(false);
      return;
    }

    setSavedRating(normalizedRating);
    setHasSavedRating(true);

    try {
      await onRatingSaved();
      onClose();
    } catch {
      setError("Ocjena je spremljena, ali katalog nije moguće osvježiti.");
    } finally {
      setIsSaving(false);
    }
  }

  function closeDialog() {
    if (!isSaving) {
      onClose();
    }
  }

  return (
    <dialog
      ref={dialogRef}
      id={`rating-dialog-${film.id}`}
      className="rating-dialog"
      aria-labelledby={`rating-dialog-title-${film.id}`}
      onCancel={(event) => {
        event.preventDefault();
        closeDialog();
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) {
          closeDialog();
        }
      }}
    >
      <header className="rating-dialog-header">
        <div>
          <p className="rating-dialog-eyebrow">Ocjenjivanje filma</p>
          <h2 id={`rating-dialog-title-${film.id}`}>{film.name_croatian}</h2>
          <p className="rating-dialog-original-title">{film.name_original}</p>
        </div>

        <div className="rating-dialog-scores">
          {isCommunityRatingsVisible && (
            <div className="rating-dialog-cinerating">
              <span>CineRating</span>
              <strong>{formatRating(film.cinerating)}</strong>
            </div>
          )}
          <div className="rating-dialog-cinerating">
            <span>Moja ocjena</span>
            <strong>{formatRating(currentRating)}</strong>
          </div>
        </div>

        <div className="rating-dialog-header-actions">
          <button
            type="button"
            className="rating-dialog-reveal-button"
            aria-expanded={isCommunityRatingsVisible}
            aria-controls={`other-rating-list-${film.id}`}
            onClick={() =>
              setIsCommunityRatingsVisible((visible) => !visible)
            }
          >
            {isCommunityRatingsVisible ? "Sakrij ocjene" : "Prikaži ocjene"}
          </button>

          <button
            type="button"
            className="rating-dialog-close"
            aria-label="Zatvori prozor za ocjenjivanje"
            onClick={closeDialog}
            disabled={isSaving}
          >
            <span aria-hidden="true">&times;</span>
          </button>
        </div>
      </header>

      <div
        className={`rating-dialog-lists ${
          isCommunityRatingsVisible
            ? ""
            : "rating-dialog-lists-community-hidden"
        }`}
      >
        <section
          className="rating-dialog-list-section"
          id={`other-rating-list-${film.id}`}
          aria-labelledby={`other-rating-list-title-${film.id}`}
          hidden={!isCommunityRatingsVisible}
        >
          <div className="rating-dialog-list-heading">
            <h3 id={`other-rating-list-title-${film.id}`}>
              Ocjene drugih korisnika
            </h3>
            <span>{otherRatings.length}</span>
          </div>

          {isLoadingOtherRatings ? (
            <p className="rating-dialog-empty" role="status">
              Učitavanje ocjena...
            </p>
          ) : otherRatingsError ? (
            <p className="rating-dialog-error" role="alert">
              {otherRatingsError}
            </p>
          ) : otherRatingItems.length > 0 ? (
            <RatingList items={otherRatingItems} />
          ) : (
            <p className="rating-dialog-empty">
              Još nema ocjena drugih korisnika.
            </p>
          )}
        </section>

        <section
          className="rating-dialog-list-section rating-dialog-list-section-personal"
          aria-labelledby={`personal-rating-list-title-${film.id}`}
        >
          <div className="rating-dialog-list-heading">
            <h3 id={`personal-rating-list-title-${film.id}`}>Moje ocjene</h3>
            <span>{personalRatingItems.length}</span>
          </div>

          {personalRatingItems.length > 0 ? (
            <RatingList items={personalRatingItems} fillAvailableHeight />
          ) : (
            <p className="rating-dialog-empty">
              Još nema spremljenih ocjena.
            </p>
          )}
        </section>
      </div>

      <form className="rating-dialog-form" onSubmit={handleSubmit}>
        <label htmlFor={`rating-input-${film.id}`}>Upišite ocjenu</label>
        <div className="rating-dialog-form-row">
          <input
            id={`rating-input-${film.id}`}
            type="text"
            inputMode="decimal"
            value={selectedRating}
            onChange={(event) => {
              setSelectedRating(event.target.value);
              setError("");
            }}
            disabled={isSaving}
            placeholder="0,5 – 5,0"
            autoFocus
          />
          <button
            type="submit"
            className="rating-save-button"
            disabled={isSaving}
          >
            {isSaving ? "Spremanje..." : "Spremi"}
          </button>
        </div>
        {error && (
          <p className="rating-dialog-error" role="alert">
            {error}
          </p>
        )}
      </form>
    </dialog>
  );
}

export default RatingDialog;
