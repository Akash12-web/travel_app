import math
from typing import Iterable, List, Sequence, TypeVar

from app.schemas.state import AttractionPlace, Coordinates, HotelPlace, RestaurantPlace

TPlace = TypeVar("TPlace", AttractionPlace, HotelPlace, RestaurantPlace)


class RecommendationScoringEngine:
    """Ranks places deterministically before LLM generation to reduce token spend."""

    def rank_attractions(
        self,
        places: Sequence[AttractionPlace],
        destination_coords: Coordinates,
        preferences: Iterable[str],
        limit: int,
    ) -> List[AttractionPlace]:
        pref_terms = self._normalize_terms(preferences)
        return self._rank(places, destination_coords, pref_terms, limit)

    def rank_hotels(
        self,
        places: Sequence[HotelPlace],
        destination_coords: Coordinates,
        preferences: Iterable[str],
        limit: int,
    ) -> List[HotelPlace]:
        pref_terms = self._normalize_terms(preferences)
        return self._rank(places, destination_coords, pref_terms, limit)

    def rank_restaurants(
        self,
        places: Sequence[RestaurantPlace],
        destination_coords: Coordinates,
        preferences: Iterable[str],
        limit: int,
    ) -> List[RestaurantPlace]:
        pref_terms = self._normalize_terms(preferences)
        return self._rank(places, destination_coords, pref_terms, limit)

    def _rank(
        self,
        places: Sequence[TPlace],
        destination_coords: Coordinates,
        preference_terms: set[str],
        limit: int,
    ) -> List[TPlace]:
        ranked = sorted(
            places,
            key=lambda place: self._score(place, destination_coords, preference_terms),
            reverse=True,
        )
        return ranked[:limit]

    def _score(self, place: TPlace, destination_coords: Coordinates, preference_terms: set[str]) -> float:
        rating_score = (place.rating or 0.0) * 20.0
        distance_km = self._haversine_km(destination_coords.lat, destination_coords.lng, place.lat, place.lng)
        proximity_score = max(0.0, 45.0 - min(distance_km, 45.0))
        text = " ".join(
            [
                place.name,
                getattr(place, "description", ""),
                getattr(place, "address", ""),
                " ".join(getattr(place, "types", [])),
                getattr(place, "famous_dish", ""),
            ]
        ).lower()
        preference_score = sum(8.0 for term in preference_terms if term in text)
        cost_penalty = min(getattr(place, "estimated_cost", 0.0) or 0.0, 5000.0) / 1000.0
        return rating_score + proximity_score + preference_score - cost_penalty

    def _normalize_terms(self, preferences: Iterable[str]) -> set[str]:
        terms: set[str] = set()
        for pref in preferences:
            terms.update(part.strip().lower() for part in pref.replace("-", " ").split() if len(part) > 2)
        return terms

    def _haversine_km(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        radius_km = 6371.0
        d_lat = math.radians(lat2 - lat1)
        d_lng = math.radians(lng2 - lng1)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lng / 2) ** 2
        )
        return radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
