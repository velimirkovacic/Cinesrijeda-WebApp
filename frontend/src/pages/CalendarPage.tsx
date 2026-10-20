
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { Film, Theme } from "../types/api";
import { getThemes } from "../services/api";

type CalendarPageProps = {
  films: Film[];
};

const WEEKDAYS = [
  "Ponedjeljak",
  "Utorak",
  "Srijeda",
  "Četvrtak",
  "Petak",
  "Subota",
  "Nedjelja",
];

const SHORT_WEEKDAYS = ["Pon", "Uto", "Sri", "Čet", "Pet", "Sub", "Ned"];

function toDateKey(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
}

function getMondayFirstOffset(year: number, month: number): number {
  return (new Date(year, month, 1).getDay() + 6) % 7;
}

function formatMonth(year: number, month: number): string {
  const formatted = new Intl.DateTimeFormat("hr-HR", {
    month: "long",
    year: "numeric",
  }).format(new Date(year, month, 1));

  return formatted.charAt(0).toLocaleUpperCase("hr-HR") + formatted.slice(1);
}

function formatScreeningDate(dateKey: string): string {
  const [year, month, day] = dateKey.split("-").map(Number);

  return new Intl.DateTimeFormat("hr-HR", {
    day: "numeric",
    month: "short",
  }).format(new Date(year, month - 1, day));
}

function formatFilmCount(count: number): string {
  const lastTwoDigits = count % 100;
  const lastDigit = count % 10;

  if (lastTwoDigits >= 11 && lastTwoDigits <= 14) {
    return `filmova`;
  }

  if (lastDigit === 1) {
    return `film`;
  }

  if (lastDigit >= 2 && lastDigit <= 4) {
    return `filma`;
  }

  return `filmova`;
}

export default function CalendarPage({ films }: CalendarPageProps) {
  const todayKey = toDateKey(new Date());

  const [visibleYear, setVisibleYear] = useState(() => new Date().getFullYear());
  const [visibleMonth, setVisibleMonth] = useState(() => new Date().getMonth());
  const [themes, setThemes] = useState<Theme[]>([]);
  const [themeError, setThemeError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadThemes() {
      try {
        const result = await getThemes();

        if (!cancelled) {
          setThemes(result);
          setThemeError("");
        }
      } catch {
        if (!cancelled) {
          setThemeError("Nije moguće učitati temu mjeseca.");
        }
      }
    }

    void loadThemes();

    return () => {
      cancelled = true;
    };
  }, []);

  const monthLabel = formatMonth(visibleYear, visibleMonth);

  const monthTheme = useMemo(
    () =>
      themes.find(
        (theme) =>
          theme.year === visibleYear && theme.month === visibleMonth + 1,
      ) ?? null,
    [themes, visibleYear, visibleMonth],
  );

  const screeningsByDate = useMemo(() => {
    const grouped = new Map<string, Film[]>();

    for (const film of films) {
      if (!film.date_watched) continue;

      // Keep date-only values as strings to avoid timezone shifts.
      const dateKey = film.date_watched.slice(0, 10);

      if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) continue;

      const existing = grouped.get(dateKey) ?? [];
      existing.push(film);
      grouped.set(dateKey, existing);
    }

    for (const dayFilms of grouped.values()) {
      dayFilms.sort((a, b) => a.ordinal_number - b.ordinal_number);
    }

    return grouped;
  }, [films]);

  const daysInMonth = new Date(visibleYear, visibleMonth + 1, 0).getDate();
  const leadingEmptyDays = getMondayFirstOffset(visibleYear, visibleMonth);
  const totalCells =
    Math.ceil((leadingEmptyDays + daysInMonth) / 7) * 7;

  const calendarCells = Array.from({ length: totalCells }, (_, index) => {
    const day = index - leadingEmptyDays + 1;
    return day < 1 || day > daysInMonth ? null : day;
  });

  const monthFilmCount = useMemo(() => {
    let count = 0;

    for (const [dateKey, dayFilms] of screeningsByDate) {
      const [year, month] = dateKey.split("-").map(Number);

      if (year === visibleYear && month === visibleMonth + 1) {
        count += dayFilms.length;
      }
    }

    return count;
  }, [screeningsByDate, visibleYear, visibleMonth]);

  function changeMonth(offset: number) {
    const nextDate = new Date(visibleYear, visibleMonth + offset, 1);
    setVisibleYear(nextDate.getFullYear());
    setVisibleMonth(nextDate.getMonth());
  }

  function goToToday() {
    const now = new Date();
    setVisibleYear(now.getFullYear());
    setVisibleMonth(now.getMonth());
  }

  return (
    <div className="app-page">
      <main className="cineteka-page calendar-page">
        <header className="page-heading calendar-heading">
          <h1>Kalendar</h1>

          
        </header>

<div className="calendar-month-overview">
  <section className="calendar-theme" aria-labelledby="theme-title">
    <span className="calendar-theme-mark" aria-hidden="true">
      ✦
    </span>

    <div className="calendar-theme-content">
      <p className="eyebrow">Tema mjeseca</p>

      <h2 id="theme-title">
        {monthTheme?.name ?? (themeError ? "Greška pri učitavanju" : "Bez teme")}
      </h2>

      {monthTheme?.description && (
        <div className="calendar-theme-tooltip" role="tooltip">
          {monthTheme.description}
        </div>
      )}
    </div>
  </section>

  <div
    className="calendar-month-summary"
    aria-label={`${monthFilmCount} ${formatFilmCount(monthFilmCount)} ovog mjeseca`}
  >
    <span className="calendar-summary-number">{monthFilmCount}</span>
    <span className="calendar-summary-label">
      {formatFilmCount(monthFilmCount)} ovog mjeseca
    </span>
  </div>
</div>
        <section className="calendar-panel" aria-label="Kalendar projekcija">
          <div className="calendar-toolbar">
            <div className="calendar-month-controls">
              <button
                type="button"
                className="calendar-icon-button"
                onClick={() => changeMonth(-1)}
                aria-label="Prethodni mjesec"
              >
                <span aria-hidden="true">‹</span>
              </button>

              <h2 className="calendar-month-title" aria-live="polite">
                {monthLabel}
              </h2>

              <button
                type="button"
                className="calendar-icon-button"
                onClick={() => changeMonth(1)}
                aria-label="Sljedeći mjesec"
              >
                <span aria-hidden="true">›</span>
              </button>
            </div>

            <button
              type="button"
              className="calendar-today-button"
              onClick={goToToday}
            >
              Danas
            </button>
          </div>

          <div className="calendar-weekdays" aria-hidden="true">
            {WEEKDAYS.map((weekday, index) => (
              <div className="calendar-weekday" key={weekday}>
                <span className="calendar-weekday-long">{weekday}</span>
                <span className="calendar-weekday-short">
                  {SHORT_WEEKDAYS[index]}
                </span>
              </div>
            ))}
          </div>

          <div className="calendar-grid">
            {calendarCells.map((day, index) => {
              if (day === null) {
                return (
                  <div
                    key={`empty-${index}`}
                    className="calendar-day calendar-day-empty"
                    aria-hidden="true"
                  />
                );
              }

              const dateKey = [
                visibleYear,
                String(visibleMonth + 1).padStart(2, "0"),
                String(day).padStart(2, "0"),
              ].join("-");

              const dayFilms = screeningsByDate.get(dateKey) ?? [];
              const isToday = dateKey === todayKey;
              const isPast = dateKey < todayKey;
              const weekday = WEEKDAYS[index % 7];
              const dateLabel = `${weekday}, ${formatScreeningDate(dateKey)}`;

              return (
                <div
                  key={dateKey}
                  className={[
                    "calendar-day",
                    isToday ? "calendar-day-today" : "",
                    isPast ? "calendar-day-past" : "calendar-day-upcoming",
                    dayFilms.length > 0 ? "calendar-day-has-films" : "",
                  ]
                    .filter(Boolean)
                    .join(" ")}
                  aria-label={dateLabel}
                >
                  <div className="calendar-day-header">
                    <span className="calendar-day-number">{day}</span>
                    {isToday && (
                      <span className="calendar-today-label">Danas</span>
                    )}
                  </div>

                  {dayFilms.length > 0 && (
                    <div className="calendar-day-films">
                      {dayFilms.map((film) => (
                        <Link
                          key={film.id}
                          to={`/films/${film.id}`}
                          className={[
                            "calendar-film-link",
                            isPast
                              ? "calendar-film-past"
                              : "calendar-film-upcoming",
                          ].join(" ")}
                          title={`${film.name_croatian} (${film.release_year})`}
                        >
                          <span className="calendar-film-title">
                            {film.name_croatian}
                          </span>

                          {film.release_year > 0 && (
                            <span className="calendar-film-year">
                              {film.release_year}
                            </span>
                          )}
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <footer className="calendar-legend" aria-label="Legenda kalendara">
            <span className="calendar-legend-item">
              <span
                className="calendar-legend-dot calendar-legend-past"
                aria-hidden="true"
              />
              Prijašnje projekcije
            </span>

            <span className="calendar-legend-item">
              <span
                className="calendar-legend-dot calendar-legend-upcoming"
                aria-hidden="true"
              />
              Nadolazeće projekcije
            </span>
          </footer>
        </section>
      </main>
    </div>
  );
}
