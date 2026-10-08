import { useState } from "react";
import { createRating, updateRating } from "../services/api";

type UserRatingProps = {
  filmId: number;
  rating?: string | number | null;
  onRatingSaved: () => Promise<void>;
};

function UserRating({
  filmId,
  rating,
  onRatingSaved,
}: UserRatingProps) {  const [savedRating, setSavedRating] = useState<
    string | number | null | undefined
  >(undefined);

  const displayedRating = savedRating !== undefined ? savedRating : rating;

  const [selectedRating, setSelectedRating] = useState(
    rating == null ? "5.0" : String(rating),
  );
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSave() {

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
      if (displayedRating == null || displayedRating === "") {
        await createRating(filmId, normalizedRating);
      } else {
        await updateRating(filmId, normalizedRating);
      }

      setSavedRating(normalizedRating);
      setIsEditing(false);

      await onRatingSaved();
    } catch {
      setError("Ocjena je spremljena, ali katalog nije moguće osvježiti.");
    } finally {
      setIsSaving(false);
    }
      }

  function handleEdit() {
    setSelectedRating(
      displayedRating == null || displayedRating === ""
        ? ""
        : Number(displayedRating).toFixed(1),
    );
    setError("");
    setIsEditing((editing) => !editing);
  }

  return (
    <div className="user-rating">
      <div className="user-rating-value">
        <span className="user-rating-label">Moja ocjena</span>
        <span className="user-rating-stars">
          {displayedRating != null && displayedRating !== ""
            ? `${displayedRating} / 5`
            : "Nije ocijenjeno"}
        </span>
      </div>

      {!isEditing && (
        <button
          type="button"
          className="edit-button rating-edit-button"
          aria-label="Uredi ocjenu"
          title="Uredi ocjenu"
          onClick={handleEdit}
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


      {isEditing && (
        <div className="rating-editor">
          <label htmlFor={`rating-${filmId}`}>Odaberite ocjenu</label>

<input
  id={`rating-${filmId}`}
  type="text"
  inputMode="decimal"
  value={selectedRating}
  onChange={(event) => setSelectedRating(event.target.value)}
  onKeyDown={(event) => {
    if (event.key === "Enter" && !isSaving) {
      event.preventDefault();
      handleSave();
    }
  }}
  disabled={isSaving}
  placeholder="0,5 – 5,0"
/>
          {error && <p className="rating-editor-error">{error}</p>}

          <div className="rating-editor-actions">
            <button
              type="button"
              className="rating-cancel-button"
              onClick={() => setIsEditing(false)}
              disabled={isSaving}
            >
              Odustani
            </button>

            <button
              type="button"
              className="rating-save-button"
              onClick={handleSave}
              disabled={isSaving}
            >
              {isSaving ? "Spremanje..." : "Spremi"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default UserRating;