type FilmCoverPlaceholderProps = {
  className?: string;
  director: string;
  releaseYear: number;
  countries: (string | { id: number; name: string })[];
};

function FilmCoverPlaceholder({
  className = "",
  director,
  releaseYear,
  countries,
}: FilmCoverPlaceholderProps) {
    const country =
      countries.length > 0
        ? typeof countries[0] === "string"
          ? countries[0]
          : countries[0].name
        : null;
      return (
    <div className={`film-cover-placeholder ${className}`}>
      <span className="film-cover-brand">Cinesrijeda</span>

      <div className="film-cover-overlay">
        <p>{director}</p>
        <p>{releaseYear}</p>
        {country && <p>{country}</p>}
      </div>
    </div>
  );
}

export default FilmCoverPlaceholder;