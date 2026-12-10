import type { User } from "../types/api";

type AnalyticsPageProps = {
  user: User;
};

function AnalyticsPage({ user }: AnalyticsPageProps) {
  const dashboardUrl = user.capabilities.rate_films
    ?     "https://cinesrijeda-analytics.velimir-kovacic.from.hr/public/dashboard/5b07618a-e56a-4de8-82e0-e2a1266f5759?dr%25C5%25BEava=&format_filma=&izgovoren_naziv%253F=&maks=10&min=0&ocjenjiva%25C4%258D=&predlagatelj=&tab=10-pravila#theme=night&bordered=false&titled=false"
    : "https://cinesrijeda-analytics.velimir-kovacic.from.hr/public/dashboard/dfec2b0c-74c4-4289-bae9-a2cf4218e0b5?dr%25C5%25BEava=&format_filma=&izgovoren_naziv%253F=&maks=10&min=0&ocjenjiva%25C4%258D=&predlagatelj=&tab=10-pravila#theme=night&bordered=false&titled=false"
;

  return (
    <main className="analytics-page">
        <div className="page-heading">
          <div className="analytics-page-heading">
          <h1>Analitika</h1>
          <p className="voting-muted">Podaci se osvježavaju svakih 10 minuta.</p>

          </div>
        </div>


      <div className="analytics-dashboard">
        <iframe
          src={dashboardUrl}
          title="Cinesrijeda analitika"
          loading="lazy"
          allowFullScreen
        />
      </div>
    </main>
  );
}

export default AnalyticsPage;