import { useState } from "react";
import { login } from "../services/api";
import type { User } from "../types/api";

type LoginPageProps = {
  onLogin: (user: User) => void;
};

function LoginPage({ onLogin }: LoginPageProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  
async function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
  console.log("LOGIN FORM SUBMITTED");
  event.preventDefault();
  console.log("DEFAULT FORM SUBMISSION PREVENTED");

  // Keep the rest of your existing function unchanged.    event.preventDefault();

    setError("");
    setIsLoading(true);

    try {
      const user = await login(username, password);
      onLogin(user);
    } catch {
      setError("Korisničko ime ili lozinka nisu ispravni.");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <form className="login-form" onSubmit={handleSubmit}>
          <h1>Cinesrijeda</h1>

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

          {error && <p className="login-error">{error}</p>}

          <button
            type="submit"
            className="login-button"
            disabled={isLoading}
          >
            {isLoading ? "Prijava..." : "Prijava"}
          </button>
        </form>
      </section>
    </main>
  );
}

export default LoginPage;