"""
Discovery module: finds local businesses via Google Places API.
Returns businesses with missing or potentially outdated websites.
"""

import os
import googlemaps
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Business:
    name: str
    place_id: str
    address: str
    phone: Optional[str] = None
    website: Optional[str] = None
    rating: Optional[float] = None
    types: list = field(default_factory=list)
    email: Optional[str] = None  # filled later by analyzer


def find_businesses(niche: str, city: str, limit: int = 20) -> list[Business]:
    """
    Search Google Places for businesses matching niche + city.
    Returns those with no website listed first, then those with a website
    (so the analyzer can score them).
    """
    api_key = os.environ["GOOGLE_PLACES_API_KEY"]
    gmaps = googlemaps.Client(key=api_key)

    query = f"{niche} in {city}"
    results = []
    page_token = None

    while len(results) < limit:
        if page_token:
            response = gmaps.places(query, page_token=page_token)
        else:
            response = gmaps.places(query)

        for place in response.get("results", []):
            # Fetch details to get phone + website
            details = gmaps.place(
                place["place_id"],
                fields=["name", "formatted_address", "formatted_phone_number",
                        "website", "rating", "type"]
            )["result"]

            biz = Business(
                name=details.get("name", ""),
                place_id=place["place_id"],
                address=details.get("formatted_address", ""),
                phone=details.get("formatted_phone_number"),
                website=details.get("website"),
                rating=details.get("rating"),
                types=details.get("type", []),
            )
            results.append(biz)

            if len(results) >= limit:
                break

        page_token = response.get("next_page_token")
        if not page_token:
            break

    # Prioritize: no website first
    results.sort(key=lambda b: (b.website is not None))
    return results
