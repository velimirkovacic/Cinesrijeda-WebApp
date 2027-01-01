import { useEffect, useState, type FormEvent } from "react";
import { getThemeElection, saveThemeProposal, submitThemeBallot } from "../services/api";
import type { ThemeElection, ThemeScoreContribution } from "../types/api";

function monthLabel(year: number, month: number): string {
  return new Intl.DateTimeFormat("hr-HR", { month: "long", year: "numeric" }).format(new Date(year, month - 1, 1));
}

function ScoreBreakdown({ choiceId, name, score, contributions }: { choiceId: number; name: string; score: number; contributions: ThemeScoreContribution[] }) {
  const tooltipId = `score-breakdown-${choiceId}`;
  return (
    <div className="voting-score">
      <button type="button" className="voting-score-trigger" aria-label={`${name}: ${score} bodova`} aria-describedby={tooltipId}>
        {score} bod.
      </button>
      <div className="voting-score-popup" role="tooltip" id={tooltipId}>
        <strong>Bodovi po glasaču</strong>
        {contributions.length > 0 ? (
          <ul>
            {contributions.map((contribution, index) => <li key={index}><span>{contribution.proposer}</span><b>{contribution.points}</b></li>)}
          </ul>
        ) : <span>Nema glasova.</span>}
      </div>
    </div>
  );
}

export default function VotingPage() {
  const [election, setElection] = useState<ThemeElection | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [inspiration, setInspiration] = useState("");
  const [referenceFilms, setReferenceFilms] = useState("");
  const [ranking, setRanking] = useState<number[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    getThemeElection().then((result) => {
      if (!active) return;
      setElection(result);
      const own = result.proposals.find((proposal) => proposal.id === result.own_proposal_id);
      setName(own?.name ?? "");
      setDescription(own?.description ?? "");
      setInspiration(own?.inspiration ?? "");
      setReferenceFilms(own?.reference_films ?? "");
      // Proposals can change after a vote, so reconcile the saved ranking with the current choices.
      const choices = [...result.proposals.filter((proposal) => proposal.id !== result.own_proposal_id).map((proposal) => proposal.id), 0];
      const saved = (result.ranking ?? []).filter((choice) => choices.includes(choice));
      setRanking([...saved, ...choices.filter((choice) => !saved.includes(choice))]);
    }).catch(() => {
      if (active) setError("Nije moguće učitati glasanje.");
    });
    return () => { active = false; };
  }, []);

  async function saveProposal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      setElection(await saveThemeProposal({ name, description, inspiration, reference_films: referenceFilms }));
      setMessage("Prijedlog je spremljen.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nije moguće spremiti prijedlog.");
    } finally {
      setSaving(false);
    }
  }

  async function vote() {
    setSaving(true);
    setError("");
    setMessage("");
    try {
      setElection(await submitThemeBallot(ranking));
      setMessage("Vaš glas je spremljen.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nije moguće spremiti glas.");
      try {
        const latest = await getThemeElection();
        if (latest.phase === "finished") setElection(latest);
      } catch {
        // Keep the original error and the user's unsaved ranking.
      }
    } finally {
      setSaving(false);
    }
  }

  function moveChoice(index: number, offset: number) {
    setError("");
    setMessage("");
    setRanking((current) => {
      const updated = [...current];
      const target = index + offset;
      [updated[index], updated[target]] = [updated[target], updated[index]];
      return updated;
    });
  }

  const winner = election?.proposals.find((proposal) => proposal.id === election.winner_id);
  const canRank = election?.phase === "voting" && election.eligible && election.own_proposal_id !== null;

  return (
    <div className="app-page">
      <main className="cineteka-page voting-page">
        <header className="page-heading"><h1>Glasanje</h1></header>
        {error && <p className="voting-error" role="alert">{error}</p>}
        {message && <p className="voting-message" role="status">{message}</p>}
        {!election && !error && <p className="voting-muted">Učitavanje...</p>}
        {election && (
          <>
            <section className="voting-overview" aria-label="Glasanje za temu">
              <div>
                <p className="voting-eyebrow">Tema za {monthLabel(election.target_year, election.target_month)}</p>
                <h2>{election.phase === "proposals" ? "Prijedlozi tema" : election.phase === "voting" ? "Glasanje je otvoreno" : "Odabrana tema"}</h2>
                {election.phase === "finished" && <p className="voting-winner">{winner?.name ?? "Bez teme"}</p>}
              </div>
              <div className="voting-meta">
                <span>{election.proposals.length} prijedloga</span>
                {election.phase !== "proposals" && <span>{election.ballots_count} / {election.voters_count} glasova</span>}
                <span>{election.phase === "proposals" ? "Prijedlozi otvoreni" : election.phase === "voting" ? "Glasanje otvoreno" : "Glasanje završeno"}</span>
              </div>
            </section>

            <div className="voting-layout">
              <section className="voting-section" aria-labelledby="proposal-list-title">
                <h2 id="proposal-list-title">Prijedlozi</h2>
                {election.proposals.length === 0 && <p className="voting-muted">Još nema prijedloga.</p>}
                <div className="voting-proposals">
                  {election.proposals.map((proposal) => (
                    <article className="voting-proposal" key={proposal.id}>
                      <div className="voting-proposal-heading">
                        <h3>{proposal.name}</h3>
                        {election.scores && <ScoreBreakdown choiceId={proposal.id} name={proposal.name} score={election.scores[proposal.id]} contributions={election.score_breakdown?.[proposal.id] ?? []} />}
                      </div>
                      <p className="voting-byline">{proposal.proposer}{proposal.id === election.own_proposal_id ? " · Vaš prijedlog" : ""}</p>
                      <p>{proposal.description}</p>
                      {proposal.inspiration && <p className="voting-inspiration"><strong>Inspiracija:</strong> {proposal.inspiration}</p>}
                      {proposal.reference_films && <p className="voting-inspiration"><strong>Primjeri filmova:</strong> {proposal.reference_films}</p>}
                    </article>
                  ))}
                  {election.phase === "finished" && election.scores && <div className="voting-no-theme"><span>Bez teme</span><ScoreBreakdown choiceId={0} name="Bez teme" score={election.scores[0]} contributions={election.score_breakdown?.[0] ?? []} /></div>}
                </div>
              </section>

              {election.phase === "proposals" && election.eligible && (
                <section className="voting-section" aria-labelledby="proposal-form-title">
                  <h2 id="proposal-form-title">{election.own_proposal_id ? "Uredi svoj prijedlog" : "Predloži temu"}</h2>
                  <form className="voting-form" onSubmit={saveProposal}>
                    <label htmlFor="theme-name">Tema</label>
                    <input id="theme-name" value={name} onChange={(event) => setName(event.target.value)} maxLength={255} required />
                    <label htmlFor="theme-description">Opis</label>
                    <textarea id="theme-description" value={description} onChange={(event) => setDescription(event.target.value)} rows={4} required />
                    <label htmlFor="theme-inspiration">Inspiracija <span>(neobavezno)</span></label>
                    <textarea id="theme-inspiration" value={inspiration} onChange={(event) => setInspiration(event.target.value)} rows={3} />
                    <label htmlFor="theme-reference-films">Primjeri filmova <span>(neobavezno)</span></label>
                    <textarea id="theme-reference-films" value={referenceFilms} onChange={(event) => setReferenceFilms(event.target.value)} rows={3} />
                    <button className="voting-submit" disabled={saving} type="submit">{saving ? "Spremanje..." : "Spremi prijedlog"}</button>
                  </form>
                </section>
              )}

              {canRank && (
                <section className="voting-section" aria-labelledby="ballot-title">
                  <h2 id="ballot-title">{election.has_voted ? "Vaš glas" : "Vaš poredak"}</h2>
                  <ol className="voting-ranking">
                    {ranking.map((choice, index) => {
                      const title = choice === 0 ? "Bez teme" : election.proposals.find((proposal) => proposal.id === choice)?.name ?? "Tema";
                      return <li key={choice}>
                        <span className="voting-rank-number">{index + 1}</span>
                        <span className="voting-rank-title">{title}</span>
                        <div className="voting-rank-controls">
                          <button type="button" title="Pomakni gore" aria-label={`Pomakni ${title} gore`} disabled={index === 0 || saving} onClick={() => moveChoice(index, -1)}>↑</button>
                          <button type="button" title="Pomakni dolje" aria-label={`Pomakni ${title} dolje`} disabled={index === ranking.length - 1 || saving} onClick={() => moveChoice(index, 1)}>↓</button>
                        </div>
                      </li>;
                    })}
                  </ol>
                  <button className="voting-submit" type="button" disabled={saving} onClick={vote}>{saving ? "Spremanje..." : election.has_voted ? "Spremi promjene" : "Predaj glas"}</button>
                </section>
              )}
              {election.phase === "voting" && !canRank && <section className="voting-section"><h2>Glasanje</h2><p className="voting-muted">Glasati mogu članovi koji su predložili temu ovog mjeseca.</p></section>}
            </div>
          </>
        )}
      </main>
    </div>
  );
}