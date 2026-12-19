from datetime import datetime
from pydantic import BaseModel, HttpUrl


class NewsItem(BaseModel):
    id: str
    source: str
    title: str
    summary: str | None = None
    url: HttpUrl
    published_at: datetime | None = None
    collected_at: datetime