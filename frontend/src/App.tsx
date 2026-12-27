
import { useEffect, useState } from "react";

import NewsMap from "./components/NewsMap";
import { fetchNews } from "./services/newsApi";

import type { NewsItem } from "./types/news";

import "./App.css";



function App() {
  const [news, setNews] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadNews() {
      try {
        setLoading(true);

        const result = await fetchNews();

        setNews(result.items);
        setError(null);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Uutisten lataaminen epäonnistui."
        );
      } finally {
        setLoading(false);
      }
    }

    loadNews();
  }, []);

  return (
    <main className="app">
      <header className="app-header">
        <div>
          <h1>Suomi News Map</h1>
          <p>Suomen uutiset visuaalisella kartalla</p>
        </div>

        <div className="header-stats">
          <span>{news.length} uutista</span>
        </div>
      </header>

      <section className="map-section">
        {loading && (
          <div className="status-message">
            Ladataan uutisia...
          </div>
        )}

        {error && (
          <div className="status-message error">
            <h2>Uutisten lataaminen epäonnistui</h2>
            <p>{error}</p>
            <p>Varmista, että Docker-backend on käynnissä.</p>
          </div>
        )}

        {!loading && !error && (
          <NewsMap news={news} />
        )}
      </section>
    </main>
  );
}

export default App;
