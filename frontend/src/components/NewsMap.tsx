
import { useEffect, useMemo } from "react";

import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  useMap,
} from "react-leaflet";

import MarkerClusterGroup from "react-leaflet-cluster";
import { divIcon } from "leaflet";

import type {
  NewsItem,
  MunicipalityNews,
} from "../types/news";

import "leaflet/dist/leaflet.css";
import "react-leaflet-cluster/dist/assets/MarkerCluster.css";
import "react-leaflet-cluster/dist/assets/MarkerCluster.Default.css";

const FINLAND_BOUNDS: [[number, number], [number, number]] = [
  [59.5, 19.0],
  [70.1, 31.6],
];

const MAP_BOUNDS: [[number, number], [number, number]] = [
  [58.8, 18.0],
  [70.8, 32.8],
];

interface NewsMapProps {
  news: NewsItem[];
}

function MapViewController() {
  const map = useMap();

  useEffect(() => {
    map.fitBounds(FINLAND_BOUNDS, {
      paddingTopLeft: [16, 16],
      paddingBottomRight: [16, 16],
      maxZoom: 6.5,
      animate: false,
    });
  }, [map]);

  return null;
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

// Yksittäisen kunnan uutismerkki.
function createNewsIcon(newsCount: number) {
  const size = Math.min(30 + newsCount * 2, 42);

  return divIcon({
    className: "news-marker-wrapper",
    html: `
      <div
        class="news-marker"
        style="width:${size}px;height:${size}px"
      >
        <span>${newsCount}</span>
      </div>
    `,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
  });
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
      minZoom={4.5}
      maxZoom={12}
      maxBounds={MAP_BOUNDS}
      maxBoundsViscosity={0.9}
      zoomSnap={0.25}
      className="news-map"
      scrollWheelZoom={true}
    >
      <MapViewController />

      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      <MarkerClusterGroup
        chunkedLoading
        maxClusterRadius={70}
        showCoverageOnHover={false}
        zoomToBoundsOnClick={true}
        spiderfyOnMaxZoom={true}
        animate={true}
        animateAddingMarkers={false}

      >
        {municipalities.map((municipality) => (
          <Marker
            key={municipality.municipality}
            position={[
              municipality.latitude,
              municipality.longitude,
            ]}
            icon={createNewsIcon(municipality.news.length)}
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
          </Marker>
        ))}
      </MarkerClusterGroup>
    </MapContainer>
  );
}
