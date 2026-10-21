type UserRatingProps = {
  filmId: number;
  rating?: string | number | null;
  onRate: () => void;
};

function UserRating({ filmId, rating, onRate }: UserRatingProps) {
  const hasRating = rating != null && rating !== "";

  return (
    <div className="user-rating">
      <div className="user-rating-value">
        <span className="user-rating-label">Moja ocjena</span>
        <span className="user-rating-stars">
          {hasRating ? Number(rating).toFixed(1) : "Nije ocijenjeno"}
        </span>
      </div>

      <button
        type="button"
        className="edit-button rating-edit-button"
        aria-label={hasRating ? "Uredi ocjenu" : "Ocijeni film"}
        aria-haspopup="dialog"
        aria-controls={`rating-dialog-${filmId}`}
        title={hasRating ? "Uredi ocjenu" : "Ocijeni film"}
        onClick={onRate}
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
  );
}

export default UserRating;
