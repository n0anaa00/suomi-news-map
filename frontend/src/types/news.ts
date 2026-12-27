
export interface NewsLocation {
  municipality: string;
  municipality_code: string;
  region: string;
  region_code: string;
  matched_text: string;
  location_level: string;
  latitude: number;
  longitude: number;
}

export interface NewsItem {
  id: string;
  source: string;
  title: string;
  summary: string | null;
  url: string;
  published_at: string;
  collected_at: string;
  locations: NewsLocation[];
  primary_location: string | null;
  location_status: string;
}

export interface NewsResponse {
  count: number;
  items: NewsItem[];
}

export interface MunicipalityNews {
  municipality: string;
  latitude: number;
  longitude: number;
  news: NewsItem[];
}
