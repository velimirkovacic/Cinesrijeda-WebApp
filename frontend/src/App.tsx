import { useCallback, useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import "./App.css";

import AppHeader from "./components/AppHeader";
import CinetekaPage from "./pages/CinetekaPage";
import FilmFormPage from "./pages/FilmFormPage";
import LoginPage from "./pages/LoginPage";
import AccountSettingsPage from "./pages/AccountSettingsPage";

import {
  getCurrentUser,
  getFilms,
  logout,
} from "./services/api";

import type { Film, User } from "./types/api";

function AppContent() {
  const [user, setUser] = useState<User | null>(null);
  const [films, setFilms] = useState<Film[]>([]);
  const [checkingSession, setCheckingSession] = useState(true);
  const [loadingApp, setLoadingApp] = useState(true);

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
              onRatingSaved={refreshCatalogue}
            />
          }
        />

        <Route
          path="/films/new"
          element={
            <FilmFormPage
              mode="create"
              onSaved={refreshCatalogue}
            />
          }
        />

        <Route
          path="/films/:id/edit"
          element={
            <FilmFormPage
              mode="edit"
              onSaved={refreshCatalogue}
            />
          }
        />

        <Route
          path="/account-settings"
          element={<AccountSettingsPage user={user} />}
        />

        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />


      </Routes>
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