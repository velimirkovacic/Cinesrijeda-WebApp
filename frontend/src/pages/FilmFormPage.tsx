import { useEffect, useState, useMemo } from "react";
import type { FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  createFilm,
  getFilm,
  getCountries,
  getProposers,
  getThemes,
  getPosterUrl,
  updateFilm,
} from "../services/api";

import type { Country, Proposer, Theme } from "../types/api";

type FilmFormPageProps = {
  mode: "create" | "edit";
  onSaved: () => Promise<void>;
};

type FormData = {
  name_croatian: string;
  name_original: string;
  director: string;
  short_film: boolean;
  title_spoken: boolean | null;
  release_year: string;
  length_minutes: string;
  rating_imdb: string;
  rating_letterboxd: string;
  countries: number[];
  proposer: string;
  theme: string;
  date_watched: string;
};

const emptyForm: FormData = {
  name_croatian: "",
  name_original: "",
  director: "",
  short_film: false,
  title_spoken: null,
  release_year: "",
  length_minutes: "",
  rating_imdb: "",
  rating_letterboxd: "",
  countries: [],
  proposer: "",
  theme: "",
  date_watched: "",
};



function FilmFormPage({ mode, onSaved }: FilmFormPageProps) {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEditing = mode === "edit";

  const invalidFilmId =
    isEditing && (!id || !Number.isInteger(Number(id)) || Number(id) < 1);

  const [form, setForm] = useState<FormData>(emptyForm);
  const [countries, setCountries] = useState<Country[]>([]);
  const [proposers, setProposers] = useState<Proposer[]>([]);
  const [themes, setThemes] = useState<Theme[]>([]);
  const [countrySearch, setCountrySearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [selectedPoster, setSelectedPoster] = useState<File | null>(null);
  const [existingPoster, setExistingPoster] = useState<string | null>(null);


const selectedPosterPreview = useMemo(() => {
  if (!selectedPoster) return null;
  return URL.createObjectURL(selectedPoster);
}, [selectedPoster]);

useEffect(() => {
  return () => {
    if (selectedPosterPreview) {
      URL.revokeObjectURL(selectedPosterPreview);
    }
  };
}, [selectedPosterPreview]);


  useEffect(() => {
    if (invalidFilmId) return;

    let cancelled = false;

    async function loadData() {
      try {
        const [countryData, proposerData, themeData, film] = await Promise.all([
          getCountries(),
          getProposers(),
          getThemes(),
          isEditing ? getFilm(Number(id)) : Promise.resolve(null),
        ]);

        if (cancelled) return;

        setCountries(countryData);
        setProposers(proposerData);
        setThemes(themeData);

        if (film) {
          setForm({
            name_croatian: film.name_croatian,
            name_original: film.name_original,
            director: film.director,
            short_film: film.short_film,
            title_spoken: film.title_spoken,
            release_year: String(film.release_year),
            length_minutes: String(film.length_minutes),
            rating_imdb:
              film.rating_imdb == null ? "" : String(film.rating_imdb),
            rating_letterboxd:
              film.rating_letterboxd == null
                ? ""
                : String(film.rating_letterboxd),
            countries: film.countries.map((country) => country.id),
            proposer: String(film.proposer.id),
            theme: film.theme ? String(film.theme.id) : "",
            date_watched: film.date_watched.slice(0, 10),
          });

          setExistingPoster(getPosterUrl(film.poster));
        }
      } catch {
        if (!cancelled) {
          setError("Podaci se nisu mogli učitati. Pokušajte ponovno.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadData();

    return () => {
      cancelled = true;
    };
  }, [id, isEditing, invalidFilmId]);

  function updateField<K extends keyof FormData>(
    field: K,
    value: FormData[K],
  ) {
    setForm((previous) => ({ ...previous, [field]: value }));
  }

  const selectedCountries = countries.filter((country) =>
    form.countries.includes(country.id),
  );

  const countrySuggestions = countries.filter(
    (country) =>
      !form.countries.includes(country.id) &&
      country.name.toLowerCase().includes(countrySearch.trim().toLowerCase()),
  );

  function addCountry(countryId: number) {
    updateField("countries", [...form.countries, countryId]);
    setCountrySearch("");
  }

  function removeCountry(countryId: number) {
    updateField(
      "countries",
      form.countries.filter((id) => id !== countryId),
    );
  }

function handlePosterChange(file: File | null) {
  setSelectedPoster(file);
}
  

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (selectedPoster && selectedPoster.size > 5 * 1024 * 1024) {
      setError("Slika ne smije biti veća od 5 MB.");
      return;
    }

    const year = Number(form.release_year);
    const length = Number(form.length_minutes);
    const imdb = form.rating_imdb.trim().replace(",", ".");
    const letterboxd = form.rating_letterboxd.trim().replace(",", ".");
    if (
      !form.name_croatian.trim() ||
      !form.name_original.trim() ||
      !form.director.trim()
    ) {
      setError("Unesite hrvatski naslov, originalni naslov i redatelja.");
      return;
    }

    if (!Number.isInteger(year) || year < 1874) {
      setError("Godina izdanja mora biti 1874. ili kasnija.");
      return;
    }

    if (!Number.isInteger(length) || length < 1) {
      setError("Trajanje filma mora biti pozitivan cijeli broj.");
      return;
    }

    if (imdb && !/^(10(?:\.0)?|[1-9](?:\.\d)?)$/.test(imdb)) {
      setError(
        "IMDb ocjena mora biti između 1.0 i 10.0, s najviše jednom decimalom.",
      );
      return;
    }

    if (
      letterboxd &&
      !/^(5(?:\.0)?|[1-9](?:\.\d)?)$/.test(letterboxd)
    ) {
      setError(
        "Letterboxd ocjena mora biti između 0.5 i 5.0 u koracima od 0.5.",
      );
      return;
    }

    if (!form.proposer || !form.date_watched) {
      setError("Odaberite predlagatelja i datum gledanja.");
      return;
    }


    setSaving(true);

    try {
      const payload = {
        name_croatian: form.name_croatian.trim(),
        name_original: form.name_original.trim(),
        director: form.director.trim(),
        short_film: form.short_film,
        title_spoken: form.title_spoken,
        release_year: year,
        length_minutes: length,
        rating_imdb: imdb || null,
        rating_letterboxd: letterboxd || null,
        countries: form.countries,
        proposer: Number(form.proposer),
        theme: form.theme ? Number(form.theme) : null,
        date_watched: form.date_watched,
        poster: selectedPoster,
      };

      if (isEditing) {
        await updateFilm(Number(id), payload);
      } else {
        await createFilm(payload);
      }

await onSaved();

navigate("/", { state: { scrollToTop: true } });

    } catch {
      setError(
        "Film nije spremljen. Provjerite unesene podatke i pokušajte ponovno.",
      );
    } finally {
      setSaving(false);
    }
  }
  useEffect(() => {
    if (!loading) {
      window.scrollTo(0, 0);
    }
  }, [loading]);

  if (invalidFilmId) {
    return (
      <main className="film-form-page">
        <p className="film-form-error" role="alert">
          Neispravan ID filma.
        </p>
      </main>
    );
  }


  if (loading) {
    return (
      <div className="app-loading">
        <div className="loading-spinner" />
      </div>
    );
  }

  return (
    <main className="film-form-page">
      <header className="film-form-header">
        <div>
          <p className="film-form-eyebrow">CINETЕKA</p>
          <h1>{isEditing ? "Uredi film" : "Dodaj novi film"}</h1>
        </div>

      </header>

      

      <form className="film-form" onSubmit={handleSubmit}>
        <section className="film-form-section">
          <h2>Podaci o filmu</h2>

          <label>
            Hrvatski naslov *
            <input
              required
              value={form.name_croatian}
              onChange={(e) => updateField("name_croatian", e.target.value)}
              maxLength={255}
            />
          </label>

          <label>
            Originalni naslov *
            <input
              required
              value={form.name_original}
              onChange={(e) => updateField("name_original", e.target.value)}
              maxLength={255}
            />
          </label>

          <label>
            Redatelj *
            <input
              required
              value={form.director}
              onChange={(e) => updateField("director", e.target.value)}
              maxLength={255}
            />
          </label>

          <div className="film-form-grid">
            <label>
              Godina izdanja *
              <input
                required
                type="number"
                min="1874"
                step="1"
                value={form.release_year}
                onChange={(e) => updateField("release_year", e.target.value)}
              />
            </label>

            <label>
              Trajanje (minute) *
              <input
                required
                type="number"
                min="1"
                step="1"
                value={form.length_minutes}
                onChange={(e) => updateField("length_minutes", e.target.value)}
              />
            </label>
          </div>

          <label>
            Izgovoreni naslov
            <select
              value={
                form.title_spoken == null ? "" : String(form.title_spoken)
              }
              onChange={(e) =>
                updateField(
                  "title_spoken",
                  e.target.value === ""
                    ? null
                    : e.target.value === "true",
                )
              }
            >
              <option value="">Nije navedeno</option>
              <option value="true">Da</option>
              <option value="false">Ne</option>
            </select>
          </label>

          <label className="film-form-checkbox">
            <input
              type="checkbox"
              checked={form.short_film}
              onChange={(e) => updateField("short_film", e.target.checked)}
            />
            Kratkometražni film
          </label>

          <label>
            Države
            <div className="country-selector">
              <input
                type="text"
                value={countrySearch}
                onChange={(e) => setCountrySearch(e.target.value)}
                placeholder="Upišite naziv države..."
                autoComplete="off"
                role="combobox"
                aria-expanded={countrySearch.trim().length > 0}
                aria-controls="country-suggestions"
              />

              {countrySearch.trim() && (
                <div
                  className="country-suggestions"
                  id="country-suggestions"
                  role="listbox"
                >
                  {countrySuggestions.length > 0 ? (
                    countrySuggestions.map((country) => (
                      <button
                        type="button"
                        className="country-suggestion"
                        key={country.id}
                        role="option"
                        aria-selected={false}
                        onClick={() => addCountry(country.id)}
                      >
                        {country.name}
                      </button>
                    ))
                  ) : (
                    <div className="country-no-results">
                      Nema pronađenih država.
                    </div>
                  )}
                </div>
              )}
            </div>

            {selectedCountries.length > 0 && (
              <div className="country-selected">
                {selectedCountries.map((country) => (
                  <span className="country-chip" key={country.id}>
                    {country.name}
                    <button
                      type="button"
                      aria-label={`Ukloni ${country.name}`}
                      onClick={() => removeCountry(country.id)}
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            )}

            <span className="film-form-help">
              Odaberite državu iz prijedloga. Odabrane države možete ukloniti
              klikom na ×.
            </span>
          </label>
        </section>

        <section className="film-form-section">
          <h2>Poster filma</h2>

          {existingPoster && !selectedPoster && (
            <div className="film-poster-preview">
              <img src={existingPoster} alt="Trenutni poster filma" />
            </div>
          )}

          {selectedPosterPreview && (
            <div className="film-poster-preview">
              <img
                src={selectedPosterPreview}
                alt="Pregled odabranog postera"
              />
            </div>
          )}

          <label>
            Odaberite poster
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={(e) =>
                handlePosterChange(e.target.files?.[0] ?? null)
              }
            />
          </label>


          <span className="film-form-help">
            Odaberite sliku s računala. Ako ne odaberete novu sliku, postojeći
            poster ostaje spremljen.
          </span>

          {selectedPoster && (
            <button
              type="button"
              className="rating-cancel-button"
              onClick={() => {
                setSelectedPoster(null);
                const input = document.querySelector<HTMLInputElement>(
                  'input[type="file"]',
                );
                if (input) input.value = "";
              }}
            >
              Ukloni odabranu sliku
            </button>
          )}
        </section>

        <section className="film-form-section">
          <h2>Ocjene</h2>

          <div className="film-form-grid">
            <label>
              IMDb ocjena
              <input
                type="text"
                inputMode="decimal"
                value={form.rating_imdb}
                onChange={(e) => updateField("rating_imdb", e.target.value)}
                placeholder="npr. 8,2"
              />
             </label>

            <label>
              Letterboxd ocjena
              <input
                type="text"
                inputMode="decimal"
                value={form.rating_letterboxd}
                onChange={(e) => updateField("rating_letterboxd", e.target.value)}
                placeholder="npr. 4,5"
              />
            </label>
          </div>
        </section>

        <section className="film-form-section">
          <h2>Informacije o projekciji</h2>

          <label>
            Predlagatelj *
            <select
              required
              value={form.proposer}
              onChange={(e) => updateField("proposer", e.target.value)}
            >
              <option value="">Odaberite predlagatelja</option>
              {proposers.map((proposer) => (
                <option key={proposer.id} value={proposer.id}>
                  {proposer.first_name} {proposer.last_name}
                </option>
              ))}
            </select>
          </label>

          <label>
            Tema
            <select
              value={form.theme}
              onChange={(e) => updateField("theme", e.target.value)}
            >
              <option value="">Bez teme</option>
              {themes.map((theme) => (
                <option key={theme.id} value={theme.id}>
                  {theme.name} ({theme.month}/{theme.year})
                </option>
              ))}
            </select>
          </label>

<label>
  Datum gledanja *
  <input
    required
    type="date"
    lang="en-GB"
    value={form.date_watched}
    onChange={(e) => updateField("date_watched", e.target.value)}
  />
</label>        

</section>

        <div className="film-form-actions">
          <button
            type="button"
            className="rating-cancel-button"
            onClick={() => navigate(-1)}
            disabled={saving}
          >
            Odustani
          </button>

          <button
            type="submit"
            className="rating-save-button"
            disabled={saving}
          >
            {saving
              ? "Spremanje..."
              : isEditing
                ? "Spremi promjene"
                : "Dodaj film"}
          </button>
        </div>
        {error && (
        <p className="film-form-error" role="alert">
          {error}
        </p>
      )}
      </form>
    </main>
  );
}

export default FilmFormPage;