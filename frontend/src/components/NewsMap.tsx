
import { useMemo } from "react";

import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Popup,
} from "react-leaflet";

import type {
  NewsItem,
  MunicipalityNews,
} from "../types/news";

import "leaflet/dist/leaflet.css";

interface NewsMapProps {
  news: NewsItem[];
}

function groupNewsByMunicipality(
  news: NewsItem[]
): MunicipalityNews[] {
  const municipalities = new Map<string, MunicipalityNews>();

  news.forEach((item) => {
    if (!Array.isArray(item.locations)) {
      return;
    }

    item.locations.forEach((location) => {
      if (
        location.location_level !== "municipality" ||
        !location.municipality ||
        !location.municipality_code ||
        !Number.isFinite(location.latitude) ||
        !Number.isFinite(location.longitude)
      ) {
        return;
      }

      const key = location.municipality_code;

      if (!municipalities.has(key)) {
        municipalities.set(key, {
          municipality: location.municipality,
          latitude: location.latitude,
          longitude: location.longitude,
          news: [],
        });
      }

      const municipality = municipalities.get(key)!;

      // Estetään saman uutisen lisääminen kahdesti samaan kuntaan.
      if (
        !municipality.news.some(
          (existing) => existing.id === item.id
        )
      ) {
        municipality.news.push(item);
      }
    });
  });

  return Array.from(municipalities.values());
}

function formatDate(date: string): string {
  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return "Julkaisupäivä ei saatavilla";
  }

  return parsedDate.toLocaleString("fi-FI", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

export default function NewsMap({ news }: NewsMapProps) {
  const municipalities = useMemo(
    () => groupNewsByMunicipality(news),
    [news]
  );

  return (
    <MapContainer
      center={[64.5, 26]}
      zoom={5}
      minZoom={4}
      maxZoom={12}
      maxBounds={[
        [58, 18],
        [71.8, 33],
      ]}
      className="news-map"
      scrollWheelZoom={true}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      {municipalities.map((municipality) => (
        <CircleMarker
          key={municipality.municipality}
          center={[
            municipality.latitude,
            municipality.longitude,
          ]}
          radius={Math.min(
            9 + municipality.news.length * 2,
            20
          )}
          pathOptions={{
            color: "#ffffff",
            weight: 2,
            fillColor: "#2563eb",
            fillOpacity: 0.85,
          }}
        >
          <Popup minWidth={280} maxWidth={360}>
            <div className="municipality-popup">
              <h2>{municipality.municipality}</h2>

              <p className="news-count">
                {municipality.news.length} uutista
              </p>

              {municipality.news.map((item) => (
                <article
                  key={item.id}
                  className="popup-news"
                >
                  <h3>{item.title}</h3>

                  {item.summary && (
                    <p>{item.summary}</p>
                  )}

                  <div className="popup-meta">
                    <span>{item.source}</span>
                    <span>
                      {formatDate(item.published_at)}
                    </span>
                  </div>

                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Lue alkuperäinen uutinen →
                  </a>
                </article>
              ))}
            </div>
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
