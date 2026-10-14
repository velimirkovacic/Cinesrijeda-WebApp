import type { User } from "../types/api";
import { Link, useNavigate } from "react-router-dom";

type AppHeaderProps = {
  user: User;
  onLogout: () => void;

};

function AppHeader({ user, onLogout }: AppHeaderProps) {
const initials = (
  user.first_name && user.last_name
    ? `${user.first_name[0]}${user.last_name[0]}`
    : user.username.slice(0, 2)
).toUpperCase();
const navigate = useNavigate();
  return (
    <header className="app-header">
      <div className="app-header-inner">
        <div className="app-header-left">
          <Link
            to="/"
            className="app-logo"
            onClick={(event) => {
              event.preventDefault();
              window.dispatchEvent(new Event("reset-cineteka-filters"));
              navigate("/");
              window.scrollTo({ top: 0, left: 0, behavior: "instant" });
            }}
          >
            Cinesrijeda{import.meta.env.DEV ? " DEV" : ""}
          </Link>
        </div>
        <div className="app-header-user">
          <Link
            to="/account-settings"
            className="app-user-avatar"
            title="Postavke računa"
            aria-label="Otvori postavke računa"
          >
            {initials}
          </Link>
          <button className="logout-button" onClick={onLogout}>
            Odjavi se
          </button>
        </div>
      </div>
    </header>
  );
}

export default AppHeader;