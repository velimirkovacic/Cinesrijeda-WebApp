
import { useState } from "react";
import { guestLogin, login } from "../services/api";
import type { User } from "../types/api";

type LoginPageProps = {
  onLogin: (user: User) => void;
};

function LoginPage({ onLogin }: LoginPageProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [loadingMode, setLoadingMode] = useState<"login" | "guest" | null>(
    null,
  );

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    setError("");
    setIsLoading(true);
    setLoadingMode("login");

    try {
      const user = await login(username, password);
      onLogin(user);
    } catch {
      setError("Korisničko ime ili lozinka nisu ispravni.");
    } finally {
      setIsLoading(false);
      setLoadingMode(null);
    }
  }

  async function handleGuestLogin() {
    setError("");
    setIsLoading(true);
    setLoadingMode("guest");

    try {
      const user = await guestLogin();
      onLogin(user);
    } catch {
      setError(
        "Prijava kao gost trenutačno nije moguća. Pokušajte ponovno.",
      );
    } finally {
      setIsLoading(false);
      setLoadingMode(null);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <form className="login-form" onSubmit={handleSubmit}>
          <h1>Cinesrijeda{import.meta.env.DEV ? " DEV" : ""}</h1>

          <div className="form-group">
            <label htmlFor="username">Korisničko ime</label>
            <input
              id="username"
              name="username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              disabled={isLoading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Lozinka</label>
            <input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              disabled={isLoading}
            />
          </div>

          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="login-button"
            disabled={isLoading}
          >
            {loadingMode === "login" ? "Prijava..." : "Prijava"}
          </button>

          <button
            type="button"
            className="login-button guest-login-button"
            disabled={isLoading}
            onClick={handleGuestLogin}
          >
            {loadingMode === "guest"
              ? "Prijava kao gost..."
              : "Nastavi kao gost"}
          </button>
        </form>
      </section>
    </main>
  );
}

export default LoginPage;
