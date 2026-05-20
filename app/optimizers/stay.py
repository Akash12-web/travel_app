import math
from typing import List, Dict, Any, Tuple, Optional
from app.schemas.state import HotelPlace
from app.schemas.response import StayOptimization, StayZone, HotelRecommendation


class StayOptimizer:
    def optimize_stay(
        self, 
        optimized_routes: List[Dict[str, Any]], 
        hotels: List[HotelPlace],
        budget_limit: float
    ) -> StayOptimization:
        """
        Determines if hotel shifts are needed based on centroid separations.
        Suggests stay zones and matches them to suitable, high-rated hotel recommendations.
        """
        if not optimized_routes:
            return StayOptimization(
                should_shift_hotels=False,
                stay_zones=[],
                hotel_recommendations=[]
            )

        # 1. Extract valid centroids for each day
        day_centroids: Dict[int, Tuple[float, float]] = {}
        for r in optimized_routes:
            day = r["day"]
            centroid = r.get("centroid")
            if centroid:
                day_centroids[day] = centroid

        if not day_centroids:
            # Fallback if no attractions or centroids exist
            return self._build_default_stay(hotels)

        # 2. Check maximum distance between any two daily centroids to evaluate shift necessity
        should_shift = False
        max_dist_km = 0.0
        days_list = sorted(list(day_centroids.keys()))
        
        for idx1, d1 in enumerate(days_list):
            for d2 in days_list[idx1 + 1:]:
                c1 = day_centroids[d1]
                c2 = day_centroids[d2]
                dist = self._haversine_distance(c1[0], c1[1], c2[0], c2[1])
                if dist > max_dist_km:
                    max_dist_km = dist

        # Threshold of 30 km determines if hotel shift is warranted to reduce driving fatigue
        if max_dist_km > 30.0 and len(day_centroids) >= 3:
            should_shift = True

        stay_zones: List[StayZone] = []
        hotel_recs: List[HotelRecommendation] = []
        selected_hotel_names = set()

        if should_shift:
            # Group days into two stay zones: North/East and South/West (using basic coordinate split)
            # For simplicity, split by median latitude
            lats = [c[0] for c in day_centroids.values()]
            median_lat = sorted(lats)[len(lats) // 2]
            
            zone_1_days = []
            zone_2_days = []
            
            for day, coords in day_centroids.items():
                if coords[0] >= median_lat:
                    zone_1_days.append(day)
                else:
                    zone_2_days.append(day)

            # Safeguard empty lists
            if not zone_1_days or not zone_2_days:
                # Fallback to simple split
                midpoint = len(days_list) // 2
                zone_1_days = days_list[:midpoint]
                zone_2_days = days_list[midpoint:]

            # Zone 1 Details
            z1_centroid = self._average_centroid([day_centroids[d] for d in zone_1_days])
            z1_name = "Primary Stay Zone (North/Upper Core)"
            z1_hotel = self._find_best_hotel(z1_centroid, hotels, selected_hotel_names)
            
            stay_zones.append(StayZone(
                days=sorted(zone_1_days),
                zone_name=z1_name,
                reason=f"Stay positioned near North/Upper attractions (Days {zone_1_days}) to reduce commute times."
            ))
            
            if z1_hotel:
                hotel_recs.append(self._to_rec(z1_hotel, z1_name))
                selected_hotel_names.add(z1_hotel.name)

            # Zone 2 Details
            z2_centroid = self._average_centroid([day_centroids[d] for d in zone_2_days])
            z2_name = "Secondary Stay Zone (South/Lower Core)"
            z2_hotel = self._find_best_hotel(z2_centroid, hotels, selected_hotel_names)

            stay_zones.append(StayZone(
                days=sorted(zone_2_days),
                zone_name=z2_name,
                reason=f"Hotel shift scheduled here to be closer to South/Lower sights, reducing total travel fatigue."
            ))
            
            if z2_hotel:
                hotel_recs.append(self._to_rec(z2_hotel, z2_name))
                selected_hotel_names.add(z2_hotel.name)
        else:
            # Single stay zone for the entire trip
            all_coords = list(day_centroids.values())
            z_centroid = self._average_centroid(all_coords)
            z_name = "Central Stay Zone"
            best_hotel = self._find_best_hotel(z_centroid, hotels, selected_hotel_names)

            stay_zones.append(StayZone(
                days=days_list,
                zone_name=z_name,
                reason="Single base recommended to avoid the fatigue of packing and shifting hotels. All attractions are within comfortable driving range."
            ))
            
            if best_hotel:
                hotel_recs.append(self._to_rec(best_hotel, z_name))

        return StayOptimization(
            should_shift_hotels=should_shift,
            stay_zones=stay_zones,
            hotel_recommendations=hotel_recs
        )

    def _find_best_hotel(self, centroid: Tuple[float, float], hotels: List[HotelPlace], exclude: set) -> Optional[HotelPlace]:
        """Finds the hotel closest to the centroid that has a high rating and isn't excluded."""
        available_hotels = [h for h in hotels if h.name not in exclude]
        if not available_hotels:
            available_hotels = hotels
        if not available_hotels:
            return None

        # Score hotels based on rating (higher is better) and distance (lower is better)
        # Score = Rating * 10 - Distance_km
        best_hotel = None
        best_score = -float('inf')

        for h in available_hotels:
            dist = self._haversine_distance(centroid[0], centroid[1], h.lat, h.lng)
            score = (h.rating * 15.0) - dist  # Proximity and star rating weighting
            if score > best_score:
                best_score = score
                best_hotel = h

        return best_hotel

    def _to_rec(self, h: HotelPlace, zone_name: str) -> HotelRecommendation:
        """Converts intermediate HotelPlace to HotelRecommendation."""
        price_per_night = 2500.0
        if h.price_level == 3:
            price_per_night = 5500.0
        elif h.price_level >= 4:
            price_per_night = 12000.0
        elif h.price_level == 2:
            price_per_night = 3800.0

        return HotelRecommendation(
            name=h.name,
            zone=zone_name,
            rating=h.rating,
            estimated_price_per_night=price_per_night,
            description=h.description or f"High-quality hotel located in {zone_name} offering excellent services.",
            lat=h.lat,
            lng=h.lng,
            image_url=h.image_url
        )

    def _build_default_stay(self, hotels: List[HotelPlace]) -> StayOptimization:
        """Fallback builder if no geographic centroids could be determined."""
        hotel_recs = []
        if hotels:
            hotel_recs.append(self._to_rec(hotels[0], "Central Zone"))
        return StayOptimization(
            should_shift_hotels=False,
            stay_zones=[StayZone(days=[1], zone_name="Central Zone", reason="Default central hotel base.")],
            hotel_recommendations=hotel_recs
        )

    def _haversine_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Great-circle distance between coordinates in km."""
        R = 6371
        d_lat = math.radians(lat2 - lat1)
        d_lon = math.radians(lng2 - lng1)
        a = math.sin(d_lat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def _average_centroid(self, coords: List[Tuple[float, float]]) -> Tuple[float, float]:
        """Calculates average center coordinate of multiple coordinates."""
        if not coords:
            return (0.0, 0.0)
        return (
            sum(c[0] for c in coords) / len(coords),
            sum(c[1] for c in coords) / len(coords)
        )
