import { useCallback, useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import "./styles/index.css";

import AppHeader from "./components/AppHeader";
import RatingDialog from "./components/RatingDialog";
import CinetekaPage from "./pages/CinetekaPage";
import FilmFormPage from "./pages/FilmFormPage";
import LoginPage from "./pages/LoginPage";
import AccountSettingsPage from "./pages/AccountSettingsPage";
import CalendarPage from "./pages/CalendarPage";
import FilmDetailsPage from "./pages/FilmDetailsPage";
import VotingPage from "./pages/VotingPage";
import AnalyticsPage from "./pages/AnalyticsPage";


import {
  getCurrentUser,
  getFilms,
  logout,
} from "./services/api";

import type { Film, User } from "./types/api";

function AppContent() {
  const [user, setUser] = useState<User | null>(null);
  const [films, setFilms] = useState<Film[]>([]);
  const [ratingFilmId, setRatingFilmId] = useState<number | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [loadingApp, setLoadingApp] = useState(true);
  const ratingFilm = films.find((film) => film.id === ratingFilmId) ?? null;

  function openRating(filmId: number) {
    setRatingFilmId(filmId);
  }

  // Check whether the user has an active session.
  useEffect(() => {
    let cancelled = false;

    async function checkSession() {
      try {
        const currentUser = await getCurrentUser();

        if (!cancelled) {
          setUser(currentUser);
        }
      } catch {
        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setCheckingSession(false);
        }
      }
    }

    void checkSession();

    return () => {
      cancelled = true;
    };
  }, []);

  // Fetch catalogue data.
  const fetchCatalogue = useCallback(async () => {
    return getFilms();
  }, []);

  // Refresh the catalogue after a film or rating is saved.
  const refreshCatalogue = useCallback(async () => {
    const updatedFilms = await fetchCatalogue();
    setFilms(updatedFilms);
  }, [fetchCatalogue]);

  function handleLogin(user: User) {
    setLoadingApp(true);
    setUser(user);
  }

  // Load catalogue data when a user is authenticated.
  useEffect(() => {
    if (!user) {
      return;
    }

    let cancelled = false;

    async function loadCatalogue() {
      setLoadingApp(true);

      try {
        const updatedFilms = await fetchCatalogue();

        if (!cancelled) {
          setFilms(updatedFilms);
        }
      } catch {
        // TODO: Add application-level error handling.
      } finally {
        if (!cancelled) {
          setLoadingApp(false);
        }
      }
    }

    void loadCatalogue();

    return () => {
      cancelled = true;
    };
  }, [user, fetchCatalogue]);



  async function handleLogout() {
    try {
      await logout();
    } finally {
      sessionStorage.clear();
      setRatingFilmId(null);
      setUser(null);
      setFilms([]);
    }
  }

  if (checkingSession) {
    return null;
  }

  if (!user) {
    return <LoginPage onLogin={handleLogin} />;
  }

  if (loadingApp) {
    return (
      <div className="app-loading">
        <div className="loading-spinner" />
      </div>
    );
  }

  return (
    <>
      <AppHeader user={user} onLogout={handleLogout} />

      <Routes>
        <Route
          path="/"
          element={
            <CinetekaPage
              films={films}
              user={user}
              onRate={openRating}
            />
          }
        />

        <Route
          path="/calendar"
          element={<CalendarPage films={films} />}
        />

        <Route path="/voting" element={<VotingPage />} />

        <Route
          path="/films/:id"
          element={
            <FilmDetailsPage
              user={user}
              films={films}
              onRate={openRating}
            />
          }
        />


        <Route
          path="/films/new"
          element={
            user.capabilities.add_films ? (
              <FilmFormPage
                mode="create"
                onSaved={refreshCatalogue}
              />
            ) : (
              <Navigate to="/" replace />
            )
          }
        />



        <Route
          path="/films/:id/edit"
          element={
            user.capabilities.edit_films ? (
              <FilmFormPage
                mode="edit"
                onSaved={refreshCatalogue}
              />
            ) : (
              <Navigate to="/" replace />
            )
          }
        />


      <Route
        path="/analytics"
        element={<AnalyticsPage user={user} />}
      />

        <Route
          path="/account-settings"
          element={
            user.capabilities.change_password ? (
              <AccountSettingsPage user={user} />
            ) : (
              <Navigate to="/" replace />
            )
          }
        />


        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />


      </Routes>

      {ratingFilm && (
        <RatingDialog
          film={ratingFilm}
          films={films}
          onClose={() => setRatingFilmId(null)}
          onRatingSaved={refreshCatalogue}
        />
      )}
    </>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  );
}

export default App;