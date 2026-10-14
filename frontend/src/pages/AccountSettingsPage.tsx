import { useState, type FormEvent } from "react";
import { changePassword } from "../services/api";
import type { User } from "../types/api";


type AccountSettingsPageProps = {
  user: User;
};

function AccountSettingsPage({ user }: AccountSettingsPageProps) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setSuccess("");

    if (newPassword !== confirmPassword) {
      setError("Nova lozinka i potvrda lozinke se ne podudaraju.");
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });

      setSuccess(response.detail || "Lozinka je uspješno promijenjena.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Promjena lozinke nije uspjela. Pokušajte ponovno.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="account-settings-page">
      <div className="account-settings-container">

        <header className="account-settings-heading">
            <p className="account-settings-eyebrow">KORISNIČKI RAČUN</p>
            <h1>
                {user.first_name || user.last_name
                ? `${user.first_name} ${user.last_name}`.trim()
                : user.username}
            </h1>
        </header>

        <section className="account-settings-card">
          <div className="account-settings-card-heading">
            <h2>Promjena lozinke</h2>

          </div>

          <form onSubmit={handleSubmit}>
            <div className="account-settings-field">
              <label htmlFor="current-password">
                Trenutačna lozinka
              </label>
              <input
                id="current-password"
                type="password"
                autoComplete="current-password"
                value={currentPassword}
                onChange={(event) =>
                  setCurrentPassword(event.target.value)
                }
                required
              />
            </div>

            <div className="account-settings-field">
              <label htmlFor="new-password">Nova lozinka</label>
              <input
                id="new-password"
                type="password"
                autoComplete="new-password"
                value={newPassword}
                onChange={(event) =>
                  setNewPassword(event.target.value)
                }
                required
              />
            </div>

            <div className="account-settings-field">
              <label htmlFor="confirm-password">
                Potvrdite novu lozinku
              </label>
              <input
                id="confirm-password"
                type="password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) =>
                  setConfirmPassword(event.target.value)
                }
                required
              />
            </div>

            {error && (
              <p className="account-settings-message account-settings-error" role="alert">
                {error}
              </p>
            )}

            {success && (
              <p className="account-settings-message account-settings-success" role="status">
                {success}
              </p>
            )}

            <button
              type="submit"
              className="account-settings-submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? "Spremanje..." : "Promijeni lozinku"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}

export default AccountSettingsPage;