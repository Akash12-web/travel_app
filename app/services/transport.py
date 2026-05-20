import math
from typing import List, Dict
from app.schemas.state import Coordinates
from app.schemas.response import TransportSuggestion

# Average speeds (km/h)
SPEEDS = {
    "flight": 750.0,
    "train": 65.0,
    "bus": 50.0,
    "self-drive": 60.0
}

# Fare rates (price per km in INR per traveler)
FARE_RATES = {
    "flight": 6.5,
    "train": 2.0,
    "bus": 1.5,
    "self-drive": 10.0  # fuel/car charge cost (total, not per person)
}


class TransportService:
    def get_suggestions(
        self, 
        source: str, 
        destination: str, 
        src_coords: Coordinates, 
        dest_coords: Coordinates, 
        travelers: int,
        preferred_modes: List[str]
    ) -> Dict[str, List[TransportSuggestion]]:
        """Calculates logical transportation options (outbound & return) based on physical distance."""
        
        # Calculate great-circle (Haversine) distance
        lat1, lon1 = src_coords.lat, src_coords.lng
        lat2, lon2 = dest_coords.lat, dest_coords.lng
        
        R = 6371  # Earth radius km
        d_lat = math.radians(lat2 - lat1)
        d_lon = math.radians(lon2 - lon1)
        a = math.sin(d_lat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance_km = R * c
        
        # Buffer distance for actual routes
        route_distance_km = distance_km * 1.25
        
        outbound = []
        inbound = []
        
        # Choose modes based on distance
        eligible_modes = []
        if route_distance_km > 600:
            eligible_modes = ["flight", "train"]
        elif 150 < route_distance_km <= 600:
            eligible_modes = ["train", "bus", "self-drive"]
        else:
            eligible_modes = ["bus", "self-drive"]
            
        # Overwrite with user preferences if there are overlapping eligible modes, or append preferred modes
        user_filter = [m.lower() for m in preferred_modes if m.lower() in SPEEDS]
        modes_to_evaluate = user_filter if user_filter else eligible_modes
        
        for mode in modes_to_evaluate:
            # 1. Outbound Details
            speed = SPEEDS[mode]
            
            # Duration calculation
            if mode == "flight":
                duration_hours = (route_distance_km / speed) + 1.5  # include boarding buffer
            else:
                duration_hours = route_distance_km / speed
                
            hours = int(duration_hours)
            minutes = int((duration_hours - hours) * 60)
            duration_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes} mins"
            
            # Fare calculation
            rate = FARE_RATES[mode]
            if mode == "self-drive":
                # Price is for the car itself
                total_fare = route_distance_km * rate
            else:
                # Per traveler
                total_fare = route_distance_km * rate * travelers
                
            carrier = self._get_carrier(mode, source, destination)
            
            # Formulate outbound recommendation reason
            reason = f"Comfortable and reliable {mode} choice for {travelers} travelers."
            if mode == "flight" and route_distance_km > 500:
                reason = "Highly recommended to minimize travel time and reach refreshed."
            elif mode == "train":
                reason = "Cost-effective option with beautiful scenery along the route."
            elif mode == "self-drive":
                reason = "Flexible option allowing custom breaks and luggage convenience."

            outbound.append(TransportSuggestion(
                mode=mode,
                carrier=carrier[0],
                duration=duration_str,
                estimated_fare=round(total_fare, 2),
                reason=reason
            ))

            # 2. Inbound Details
            inbound.append(TransportSuggestion(
                mode=mode,
                carrier=carrier[1],
                duration=duration_str,
                estimated_fare=round(total_fare, 2),
                reason=f"Return journey {mode} transit booking, maximizing last-day activities."
            ))

        # Sort recommendations by fare/speed logic (default cheapest first)
        outbound = sorted(outbound, key=lambda x: x.estimated_fare)
        inbound = sorted(inbound, key=lambda x: x.estimated_fare)

        return {
            "outbound": outbound,
            "return": inbound
        }

    def _get_carrier(self, mode: str, src: str, dest: str) -> List[str]:
        """Provides contextually sound carrier names based on transport mode."""
        if mode == "flight":
            return ["IndiGo Airlines", "Air India"]
        elif mode == "train":
            return ["Indian Railways (AC Express)", "Indian Railways (Superfast)"]
        elif mode == "bus":
            return ["KSRTC Premium Sleeper", "RedBus Private Operator"]
        else:
            return ["Self-Drive Rental", "Self-Drive Rental"]


# Global Singleton Instance
transport_service = TransportService()
