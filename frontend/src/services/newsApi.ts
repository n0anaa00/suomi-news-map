
import type { NewsResponse } from "../types/news";

const API_URL = "http://localhost:8000";

export async function fetchNews(): Promise<NewsResponse> {
  const response = await fetch(`${API_URL}/api/news`);

  if (!response.ok) {
    throw new Error(
      `News API error: ${response.status} ${response.statusText}`
    );
  }

  return (await response.json()) as NewsResponse;
}
