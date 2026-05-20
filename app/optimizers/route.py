import math
import random
from typing import List, Dict, Any, Tuple
from app.schemas.state import AttractionPlace

class RouteOptimizer:
    def optimize_routes(self, attractions: List[AttractionPlace], days: int, is_high_altitude: bool = False, elevation: float = 0.0, is_island: bool = False, is_theme_park: bool = False, is_wine_region: bool = False) -> List[Dict[str, Any]]:
        """
        Geographically clusters attractions into N clusters (N = days) 
        and sequences them using a Nearest Neighbor (TSP) path heuristic.
        If it's a high altitude region (elevation > 3000m and days > 1),
        Day 1 is reserved strictly for light acclimatization walks.
        If it's an island region, daily attraction density is capped at 2.
        If it's a theme park region, daily allocation is exactly 1 park per day.
        If it's a wine region, daily winery/vineyard attraction density is capped at 2.
        """
        if not attractions:
            return [{"day": i + 1, "attractions": []} for i in range(days)]

        if is_wine_region:
            # 1. Sort all attractions by rating descending to prioritize premium estate selections
            sorted_attractions = sorted(attractions, key=lambda p: p.rating or 4.0, reverse=True)
            # 2. Hard-cap the pool to at most 2 * days highest-rated spots
            target_count = min(len(sorted_attractions), days * 2)
            wine_attractions = sorted_attractions[:target_count]
            
            # 3. Cluster the filtered attractions using K-Means (Pure Python implementation)
            clusters = self._kmeans(wine_attractions, min(days, len(wine_attractions)))
            
            day_plans = []
            for i in range(days):
                day_num = i + 1
                cluster_idx = i % len(clusters)
                cluster_places = clusters[cluster_idx]
                
                # Hard-cap at at most 2 wineries/vineyards per day for a leisurely and safe tasting pace
                if len(cluster_places) > 2:
                    cluster_places = sorted(cluster_places, key=lambda p: p.rating or 4.0, reverse=True)[:2]
                
                sequenced_places = self._nearest_neighbor(cluster_places)
                day_plans.append({
                    "day": day_num,
                    "attractions": sequenced_places,
                    "centroid": self._calculate_centroid(sequenced_places) if sequenced_places else None
                })
            return day_plans

        if is_theme_park:
            # Sort all attractions by rating descending to prioritize highest-rated ones
            sorted_attractions = sorted(attractions, key=lambda p: p.rating or 4.0, reverse=True)
            day_plans = []
            for i in range(days):
                day_num = i + 1
                if i < len(sorted_attractions):
                    day_attractions = [sorted_attractions[i]]
                else:
                    day_attractions = []
                
                day_plans.append({
                    "day": day_num,
                    "attractions": day_attractions,
                    "centroid": self._calculate_centroid(day_attractions) if day_attractions else None
                })
            return day_plans

        if is_island:
            # 1. Sort all attractions by rating descending to prioritize highest-rated ones
            sorted_attractions = sorted(attractions, key=lambda p: p.rating or 4.0, reverse=True)
            # 2. Hard-cap the pool to at most 2 * days highest-rated spots
            target_count = min(len(sorted_attractions), days * 2)
            island_attractions = sorted_attractions[:target_count]
            
            # 3. Cluster the filtered attractions using K-Means (Pure Python implementation)
            clusters = self._kmeans(island_attractions, min(days, len(island_attractions)))
            
            day_plans = []
            for i in range(days):
                day_num = i + 1
                cluster_idx = i % len(clusters)
                cluster_places = clusters[cluster_idx]
                
                # Cap at 2 highest-rated attractions for a relaxed coastal pace
                if len(cluster_places) > 2:
                    cluster_places = sorted(cluster_places, key=lambda p: p.rating or 4.0, reverse=True)[:2]
                
                sequenced_places = self._nearest_neighbor(cluster_places)
                day_plans.append({
                    "day": day_num,
                    "attractions": sequenced_places,
                    "centroid": self._calculate_centroid(sequenced_places) if sequenced_places else None
                })
            return day_plans

        if is_high_altitude and elevation > 3000.0 and days > 1:
            acclimatization_attractions = []
            remaining_attractions = []
            
            acclimatization_keywords = ["acclimatization", "rest walk", "leisure market", "acclimatise", "market walk", "palace & market"]
            for p in attractions:
                p_name_lower = p.name.lower()
                if any(kw in p_name_lower for kw in acclimatization_keywords):
                    acclimatization_attractions.append(p)
                else:
                    remaining_attractions.append(p)
            
            num_remaining_days = days - 1
            clusters = self._kmeans(remaining_attractions, min(num_remaining_days, len(remaining_attractions))) if remaining_attractions else []
            
            day_plans = []
            # Day 1: Acclimatization/Rest
            day_plans.append({
                "day": 1,
                "attractions": self._nearest_neighbor(acclimatization_attractions),
                "centroid": self._calculate_centroid(acclimatization_attractions) if acclimatization_attractions else None
            })
            
            # Days 2 to N
            for i in range(1, days):
                day_num = i + 1
                if clusters:
                    cluster_idx = (i - 1) % len(clusters)
                    cluster_places = clusters[cluster_idx]
                else:
                    cluster_places = []
                
                sequenced_places = self._nearest_neighbor(cluster_places)
                day_plans.append({
                    "day": day_num,
                    "attractions": sequenced_places,
                    "centroid": self._calculate_centroid(sequenced_places) if sequenced_places else None
                })
            return day_plans

        # 1. Cluster Attractions using K-Means (Pure Python implementation)
        clusters = self._kmeans(attractions, min(days, len(attractions)))

        # 2. Assign Clusters to days and sequence each day
        day_plans = []
        for i in range(days):
            day_num = i + 1
            # If we have fewer clusters than days, some days get empty or shared
            cluster_idx = i % len(clusters)
            cluster_places = clusters[cluster_idx]
            
            # Sequence the attractions within this cluster using Nearest Neighbor
            sequenced_places = self._nearest_neighbor(cluster_places)
            
            day_plans.append({
                "day": day_num,
                "attractions": sequenced_places,
                "centroid": self._calculate_centroid(sequenced_places) if sequenced_places else None
            })

        return day_plans

    def _kmeans(self, places: List[AttractionPlace], k: int, max_iters: int = 20) -> List[List[AttractionPlace]]:
        """Standard K-Means clustering algorithm in pure Python."""
        if k <= 1:
            return [places]

        # Initialize centroids randomly choosing places
        random.seed(42)  # Deterministic seed for consistency
        sample_centroids = random.sample(places, k)
        centroids: List[Tuple[float, float]] = [(p.lat, p.lng) for p in sample_centroids]

        assignments: List[int] = [0] * len(places)
        
        for _ in range(max_iters):
            # Step 1: Assign places to closest centroid
            changed = False
            for idx, place in enumerate(places):
                min_dist = float('inf')
                best_centroid = 0
                for c_idx, centroid in enumerate(centroids):
                    dist = self._euclidean_distance(place.lat, place.lng, centroid[0], centroid[1])
                    if dist < min_dist:
                        min_dist = dist
                        best_centroid = c_idx
                if assignments[idx] != best_centroid:
                    assignments[idx] = best_centroid
                    changed = True
            
            if not changed:
                break
                
            # Step 2: Recompute centroids
            new_centroids = []
            for c_idx in range(k):
                assigned_places = [places[i] for i, a in enumerate(assignments) if a == c_idx]
                if assigned_places:
                    mean_lat = sum(p.lat for p in assigned_places) / len(assigned_places)
                    mean_lng = sum(p.lng for p in assigned_places) / len(assigned_places)
                    new_centroids.append((mean_lat, mean_lng))
                else:
                    # Fallback to random point if a centroid has no assignments
                    fallback = random.choice(places)
                    new_centroids.append((fallback.lat, fallback.lng))
            centroids = new_centroids

        # Formulate clusters
        clusters: List[List[AttractionPlace]] = [[] for _ in range(k)]
        for idx, c_idx in enumerate(assignments):
            clusters[c_idx].append(places[idx])

        return [c for c in clusters if c]  # filter out empty clusters if any

    def _nearest_neighbor(self, places: List[AttractionPlace]) -> List[AttractionPlace]:
        """Nearest Neighbor heuristic to solve Travelling Salesman Problem (TSP)."""
        if len(places) <= 2:
            return places

        unvisited = list(places)
        # Start at the attraction closest to the center (centroid) of all places
        centroid_lat = sum(p.lat for p in places) / len(places)
        centroid_lng = sum(p.lng for p in places) / len(places)
        
        start_place = min(unvisited, key=lambda p: self._euclidean_distance(p.lat, p.lng, centroid_lat, centroid_lng))
        
        visited = [start_place]
        unvisited.remove(start_place)

        current = start_place
        while unvisited:
            next_place = min(unvisited, key=lambda p: self._euclidean_distance(current.lat, current.lng, p.lat, p.lng))
            visited.append(next_place)
            unvisited.remove(next_place)
            current = next_place

        return visited

    def _euclidean_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Straight-line approximation distance (fast for clustering)."""
        return math.sqrt((lat1 - lat2) ** 2 + (lng1 - lng2) ** 2)

    def _calculate_centroid(self, places: List[AttractionPlace]) -> Tuple[float, float]:
        """Calculates center coordinate of a list of attractions."""
        if not places:
            return (0.0, 0.0)
        return (
            sum(p.lat for p in places) / len(places),
            sum(p.lng for p in places) / len(places)
        )
