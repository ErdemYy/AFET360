import StatusPanel from "./status-panel";

export default function Page() {
  return (
    <main>
      <header className="heading">
        <p className="brand">AFET360</p>
        <h1>Platform Foundation</h1>
        <p>Yerel geliştirme ortamının bağlantı ve sistem durumu.</p>
      </header>
      <StatusPanel />
      <footer>Araştırma prototipi. Resmî afet uyarısı veya risk tahmini sunmaz.</footer>
    </main>
  );
}
