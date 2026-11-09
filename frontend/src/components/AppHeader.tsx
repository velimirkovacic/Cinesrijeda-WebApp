
import { useEffect, useRef, useState } from "react";
import {
  Link,
  NavLink,
  useNavigate,
} from "react-router-dom";

import type { User } from "../types/api";

type AppHeaderProps = {
  user: User;
  onLogout: () => void;
};

function AppHeader({ user, onLogout }: AppHeaderProps) {
  const initials = (
    user.first_name && user.last_name
      ? `${user.first_name[0]}${user.last_name[0]}`
      : user.username.slice(0, 1)
  ).toUpperCase();

  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const drawerRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!menuOpen) return;

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    drawerRef.current
      ?.querySelector<HTMLElement>("a, button")
      ?.focus();

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setMenuOpen(false);
        menuButtonRef.current?.focus();
      }
    }

    document.addEventListener("keydown", handleKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [menuOpen]);

  function goToCineteka() {
    window.dispatchEvent(new Event("reset-cineteka-filters"));
    navigate("/");
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
    setMenuOpen(false);
  }

  function renderNavigation(mobile = false) {
    const linkClass = ({ isActive }: { isActive: boolean }) =>
      [
        "app-nav-button",
        isActive ? "app-nav-button-active" : "",
        mobile ? "app-nav-button-mobile" : "",
      ]
        .filter(Boolean)
        .join(" ");

    return (
      <>
        <NavLink
          to="/"
          end
          className={linkClass}
          onClick={(event) => {
            event.preventDefault();
            goToCineteka();
          }}
        >
          Cineteka
        </NavLink>

        <NavLink
          to="/calendar"
          className={linkClass}
          onClick={() => setMenuOpen(false)}
        >
          Kalendar
        </NavLink>

        <NavLink
          to="/voting"
          className={linkClass}
          onClick={() => setMenuOpen(false)}
        >
          Glasanje
        </NavLink>

        <NavLink
          to="/analytics"
          className={linkClass}
          onClick={() => setMenuOpen(false)}
        >
          Analitika
        </NavLink>
      </>
    );
  }

  return (
    <header className="app-header">
      <div className="app-header-inner">
        <div className="app-header-left">
          <Link
            to="/"
            className="app-logo"
            onClick={(event) => {
              event.preventDefault();
              goToCineteka();
            }}
          >
            Cinesrijeda{import.meta.env.DEV ? " DEV" : ""}
          </Link>

          <nav className="app-navigation" aria-label="Glavna navigacija">
            {renderNavigation()}
          </nav>
        </div>

        <div className="app-header-user">
          {user.capabilities.change_password ? (
            <Link
              to="/account-settings"
              className="app-user-avatar"
              title="Postavke računa"
              aria-label="Otvori postavke računa"
            >
              {initials}
            </Link>
          ) : (
            <span
              className="app-user-avatar"
              title="Gost"
              aria-label="Prijavljeni ste kao gost"
            >
              {initials}
            </span>
          )}

          <button className="logout-button" onClick={onLogout}>
            Odjavi se
          </button>
        </div>

        <button
          ref={menuButtonRef}
          type="button"
          className="app-mobile-menu-button"
          aria-label={menuOpen ? "Zatvori izbornik" : "Otvori izbornik"}
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? "×" : "☰"}
        </button>
      </div>

      {menuOpen && (
        <div className="app-mobile-menu-layer">
          <button
            type="button"
            className="app-mobile-menu-backdrop"
            aria-label="Zatvori izbornik"
            onClick={() => setMenuOpen(false)}
          />

          <nav
            ref={drawerRef}
            className="app-mobile-menu-drawer"
            aria-label="Mobilna navigacija"
          >
            <div className="app-mobile-menu-heading">
              <span>Cinesrijeda</span>

              <button
                type="button"
                className="app-mobile-menu-close"
                aria-label="Zatvori izbornik"
                onClick={() => setMenuOpen(false)}
              >
                ×
              </button>
            </div>

            <div className="app-mobile-menu-links">
              {renderNavigation(true)}
            </div>

            <div className="app-mobile-menu-account">
              {user.capabilities.change_password && (
                <Link
                  to="/account-settings"
                  className="app-user-avatar"
                  title="Postavke računa"
                  aria-label="Otvori postavke računa"
                  onClick={() => setMenuOpen(false)}
                >
                  {initials}
                </Link>
              )}

              <button
                className="logout-button"
                onClick={onLogout}
              >
                Odjavi se
              </button>
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}

export default AppHeader;
