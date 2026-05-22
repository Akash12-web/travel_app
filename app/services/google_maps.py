import httpx
import logging
import hashlib
import json
from typing import List, Dict, Any, Tuple, Optional
from app.config.settings import settings
from app.schemas.state import Coordinates, AttractionPlace, HotelPlace, RestaurantPlace
from app.cache.redis_client import cache_manager
from app.utils.retry import retry_async

logger = logging.getLogger(__name__)

# Highly curated local details for instant, premium mock fallback
MOCK_DATASETS: Dict[str, Dict[str, Any]] = {
    "goa": {
        "coords": {"lat": 15.2993, "lng": 74.1240},
        "attractions": [
            {
                "name": "Calangute Beach", 
                "lat": 15.5441, 
                "lng": 73.7550, 
                "rating": 4.4, 
                "types": ["beach", "tourist_attraction"], 
                "description": "Famous bustling beach with water sports, shacks, and golden sands.",
                "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Aguada Fort", 
                "lat": 15.4926, 
                "lng": 73.7738, 
                "rating": 4.5, 
                "types": ["historic_site", "fort"], 
                "description": "17th-century Portuguese lighthouse and fort offering sweeping ocean views.",
                "image_url": "https://images.unsplash.com/photo-1590001155093-a3c66ab0c3ff?w=800",
                "estimated_cost": 300.0,
                "opening_hours": "9:00 AM - 6:00 PM"
            },
            {
                "name": "Basilica of Bom Jesus", 
                "lat": 15.5009, 
                "lng": 73.9116, 
                "rating": 4.6, 
                "types": ["church", "historic_site"], 
                "description": "UNESCO world heritage site holding the sacred remains of St. Francis Xavier.",
                "image_url": "https://images.unsplash.com/photo-1548013146-72479768bada?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "8:30 AM - 8:00 PM"
            },
            {
                "name": "Dudhsagar Falls", 
                "lat": 15.3185, 
                "lng": 74.3140, 
                "rating": 4.7, 
                "types": ["waterfall", "nature"], 
                "description": "Spectacular four-tiered waterfall cascading down the rugged Western Ghats.",
                "image_url": "https://images.unsplash.com/photo-1588666309990-d68f08e3d4a6?w=800",
                "estimated_cost": 400.0,
                "opening_hours": "6:00 AM - 5:00 PM"
            },
            {
                "name": "Anjuna Flea Market", 
                "lat": 15.5802, 
                "lng": 73.7431, 
                "rating": 4.2, 
                "types": ["shopping", "tourist_attraction"], 
                "description": "Famous beachside bazaar featuring vibrant local crafts, music, and street food.",
                "image_url": "https://images.unsplash.com/photo-1596422846543-75c6fc18a523?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "9:00 AM - 6:00 PM (Wednesdays)"
            },
            {
                "name": "Baga Beach", 
                "lat": 15.5553, 
                "lng": 73.7517, 
                "rating": 4.3, 
                "types": ["beach"], 
                "description": "Vibrant beach known for nightlife, dynamic shacks, and water sports.",
                "image_url": "https://images.unsplash.com/photo-1506929562872-bb421503ef21?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Palolem Beach", 
                "lat": 15.0100, 
                "lng": 74.0232, 
                "rating": 4.6, 
                "types": ["beach"], 
                "description": "Scenic semi-circular beach in South Goa lined with cozy coconut palm groves.",
                "image_url": "https://images.unsplash.com/photo-1473186578172-c141e6798cf4?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Chapora Fort", 
                "lat": 15.6068, 
                "lng": 73.7364, 
                "rating": 4.4, 
                "types": ["historic_site"], 
                "description": "Historic hill-top ruins famous for sunsets and iconic sweeping vistas.",
                "image_url": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "9:00 AM - 6:30 PM"
            }
        ],
        "hotels": [
            {
                "name": "Lemon Tree Amarante Beach Resort", 
                "lat": 15.5255, 
                "lng": 73.7630, 
                "rating": 4.3, 
                "price_level": 3, 
                "address": "Candolim, Goa", 
                "description": "Premium 4-star resort with colonial styling, a pristine pool, and beach proximity.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            },
            {
                "name": "Taj Exotica Resort & Spa", 
                "lat": 15.2285, 
                "lng": 73.9234, 
                "rating": 4.8, 
                "price_level": 4, 
                "address": "Benaulim, South Goa", 
                "description": "Luxury 5-star Mediterranean-style resort overlooking the gorgeous Arabian Sea.",
                "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800"
            },
            {
                "name": "Zostel Goa", 
                "lat": 15.5450, 
                "lng": 73.7570, 
                "rating": 4.1, 
                "price_level": 1, 
                "address": "Calangute, Goa", 
                "description": "Lively, budget-friendly backpacker hostel perfect for solo travelers and groups.",
                "image_url": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "Souza Lobo", 
                "lat": 15.5445, 
                "lng": 73.7548, 
                "rating": 4.4, 
                "types": ["restaurant"], 
                "famous_dish": "Goan Fish Curry & Rice", 
                "description": "Legendary beach-side shack serving authentic Goan seafood since 1932.",
                "image_url": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=800"
            },
            {
                "name": "Curlies Beach Shack", 
                "lat": 15.5721, 
                "lng": 73.7424, 
                "rating": 4.2, 
                "types": ["cafe", "bar"], 
                "famous_dish": "Woodfired Pizzas & Cocktails", 
                "description": "Famous bohemian hangout on Anjuna Beach offering music, sunsets, and cocktails.",
                "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800"
            },
            {
                "name": "Gunpowder", 
                "lat": 15.5978, 
                "lng": 73.7542, 
                "rating": 4.5, 
                "types": ["restaurant"], 
                "famous_dish": "Kerala Mutton Curry & Appam", 
                "description": "Acclaimed open-air restaurant serving rich, spicy coastal South Indian food.",
                "image_url": "https://images.unsplash.com/photo-1552566626-52f8b828add9?w=800"
            }
        ]
    },
    "paris": {
        "coords": {"lat": 48.8566, "lng": 2.3522},
        "attractions": [
            {
                "name": "Eiffel Tower", 
                "lat": 48.8584, 
                "lng": 2.2945, 
                "rating": 4.7, 
                "types": ["tourist_attraction", "monument"], 
                "description": "Iconic iron lattice tower on the Champ de Mars, the defining symbol of Paris.",
                "image_url": "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=800",
                "estimated_cost": 2500.0,
                "opening_hours": "9:00 AM - 12:45 AM"
            },
            {
                "name": "Louvre Museum", 
                "lat": 48.8606, 
                "lng": 2.3376, 
                "rating": 4.7, 
                "types": ["museum", "historic_site"], 
                "description": "The world's largest art museum and historic monument, home to the Mona Lisa.",
                "image_url": "https://images.unsplash.com/photo-1499856871958-5b9627545d1a?w=800",
                "estimated_cost": 2000.0,
                "opening_hours": "9:00 AM - 6:00 PM (Closed Tuesdays)"
            },
            {
                "name": "Notre-Dame Cathedral", 
                "lat": 48.8530, 
                "lng": 2.3499, 
                "rating": 4.7, 
                "types": ["church", "historic_site"], 
                "description": "Famed medieval Catholic cathedral showcasing legendary Gothic architectural design.",
                "image_url": "https://images.unsplash.com/photo-1478147427282-58a87a120781?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "8:00 AM - 6:45 PM"
            },
            {
                "name": "Sacré-Cœur Basilica", 
                "lat": 48.8867, 
                "lng": 2.3431, 
                "rating": 4.6, 
                "types": ["church"], 
                "description": "Stunning white Roman Catholic church sitting at the scenic summit of Montmartre hill.",
                "image_url": "https://images.unsplash.com/photo-1509060464153-44667396260f?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "6:00 AM - 10:30 PM"
            }
        ],
        "hotels": [
            {
                "name": "Hôtel Plaza Athénée", 
                "lat": 48.8660, 
                "lng": 2.3023, 
                "rating": 4.7, 
                "price_level": 4, 
                "address": "Avenue Montaigne, Paris", 
                "description": "Palatial 5-star luxury hotel near Champs-Élysées featuring legendary red awnings.",
                "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800"
            },
            {
                "name": "Generator Hostel Paris", 
                "lat": 48.8785, 
                "lng": 2.3688, 
                "rating": 4.1, 
                "price_level": 1, 
                "address": "Place du Colonel Fabien, Paris", 
                "description": "Trendy design budget hostel with a spectacular rooftop bar overlooking Sacré-Cœur.",
                "image_url": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "Le Comptoir du Relais", 
                "lat": 48.8522, 
                "lng": 2.3392, 
                "rating": 4.3, 
                "types": ["restaurant"], 
                "famous_dish": "Traditional French Onion Soup", 
                "description": "Celebrated Saint-Germain bistro serving highly refined classical French fare.",
                "image_url": "https://images.unsplash.com/photo-155096687139f-1a9610e75525?w=800"
            },
            {
                "name": "Angelina", 
                "lat": 48.8622, 
                "lng": 2.3278, 
                "rating": 4.5, 
                "types": ["cafe"], 
                "famous_dish": "L'Africain Hot Chocolate", 
                "description": "Historic tea room near Louvre famous for decadent hot chocolate and pastries.",
                "image_url": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=800"
            }
        ]
    },
    "tirupati": {
        "coords": {"lat": 13.6288, "lng": 79.4192},
        "attractions": [
            {
                "name": "Sri Venkateswara Swamy Temple (Tirumala)", 
                "lat": 13.6833, 
                "lng": 79.3473, 
                "rating": 4.9, 
                "types": ["place_of_worship", "hindu_temple", "historic_site"], 
                "description": "Famed hill temple of Lord Venkateswara, one of the most prominent, sacred, and visited pilgrimage sites globally.",
                "image_url": "https://images.unsplash.com/photo-1600100397608-f010e42ec164?w=800",
                "estimated_cost": 300.0,
                "opening_hours": "3:00 AM - 11:30 PM"
            },
            {
                "name": "Sri Govindaraja Swamy Temple", 
                "lat": 13.6299, 
                "lng": 79.4163, 
                "rating": 4.7, 
                "types": ["place_of_worship", "hindu_temple"], 
                "description": "Ancient and historic temple in the heart of Tirupati featuring an majestic multi-tiered Rajagopuram entrance.",
                "image_url": "https://images.unsplash.com/photo-1548013146-72479768bada?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "5:00 AM - 9:00 PM"
            },
            {
                "name": "Kapila Theertham Waterfall & Temple", 
                "lat": 13.6564, 
                "lng": 79.4210, 
                "rating": 4.6, 
                "types": ["nature", "waterfall", "place_of_worship"], 
                "description": "Sacred temple dedicated to Lord Shiva situated next to a cascading mountain waterfall at the Tirumala foothills.",
                "image_url": "https://images.unsplash.com/photo-1608958416738-f9b699026e64?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "5:00 AM - 8:30 PM"
            },
            {
                "name": "Sri Padmavathi Ammavari Temple", 
                "lat": 13.6148, 
                "lng": 79.4522, 
                "rating": 4.8, 
                "types": ["place_of_worship", "hindu_temple"], 
                "description": "Exquisite temple dedicated to Goddess Padmavathi, the divine consort of Lord Venkateswara, situated in Tiruchanur.",
                "image_url": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800",
                "estimated_cost": 100.0,
                "opening_hours": "5:00 AM - 9:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "Fortune Select Grand Ridge", 
                "lat": 13.6234, 
                "lng": 79.4312, 
                "rating": 4.4, 
                "price_level": 3, 
                "address": "Shilparamam, Tirupati", 
                "description": "Premium 4-star upscale hotel offering fine dining, a pool, and beautiful views of the Tirumala hills.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            },
            {
                "name": "Tirupati Devasthanam Guest House", 
                "lat": 13.6305, 
                "lng": 79.4182, 
                "rating": 4.2, 
                "price_level": 1, 
                "address": "Tirupati Central, AP", 
                "description": "Extremely clean, highly affordable, and well-managed accommodation run directly by Tirumala Devasthanams.",
                "image_url": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "Bhimas Deluxe Restaurant", 
                "lat": 13.6291, 
                "lng": 79.4195, 
                "rating": 4.4, 
                "types": ["restaurant"], 
                "famous_dish": "Special South Indian Filter Coffee & Ghee Roast Dosa", 
                "description": "Renowned, historic eatery serving authentic pure vegetarian South Indian meals and snacks since generations.",
                "image_url": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=800"
            }
        ]
    },
    "shirdi": {
        "coords": {"lat": 19.7645, "lng": 74.4762},
        "attractions": [
            {
                "name": "Shri Sai Baba Samadhi Mandir", 
                "lat": 19.7662, 
                "lng": 74.4768, 
                "rating": 4.9, 
                "types": ["place_of_worship", "hindu_temple", "historic_site"], 
                "description": "The sacred, highly revered final resting shrine of Saint Sai Baba, functioning as the core devotional anchor of Shirdi.",
                "image_url": "https://images.unsplash.com/photo-1600100397608-f010e42ec164?w=800",
                "estimated_cost": 200.0,
                "opening_hours": "4:00 AM - 11:15 PM"
            },
            {
                "name": "Dwarkamai Mosque", 
                "lat": 19.7661, 
                "lng": 74.4774, 
                "rating": 4.8, 
                "types": ["place_of_worship"], 
                "description": "The sacred mosque where Sai Baba lived for over 60 years, preserving the holy dhuni (perpetual fire) and historic artifacts.",
                "image_url": "https://images.unsplash.com/photo-1590073844006-33379778ae09?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "4:00 AM - 10:00 PM"
            },
            {
                "name": "Sai Teerth Spiritual Theme Park", 
                "lat": 19.7741, 
                "lng": 74.4767, 
                "rating": 4.7, 
                "types": ["amusement_park", "tourist_attraction"], 
                "description": "India's first spiritual theme park featuring high-tech interactive 4D rides, shows, and animatronic devotionals.",
                "image_url": "https://images.unsplash.com/photo-1588666309990-d68f08e3d4a6?w=800",
                "estimated_cost": 450.0,
                "opening_hours": "10:00 AM - 6:00 PM"
            },
            {
                "name": "Gurusthan Shirdi", 
                "lat": 19.7663, 
                "lng": 74.4766, 
                "rating": 4.8, 
                "types": ["place_of_worship"], 
                "description": "The sacred neem tree spot where Sai Baba was first seen by the world as a young lad meditating in isolation.",
                "image_url": "https://images.unsplash.com/photo-1548013146-72479768bada?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "4:00 AM - 10:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "Sun N Sand Shirdi", 
                "lat": 19.7695, 
                "lng": 74.4782, 
                "rating": 4.3, 
                "price_level": 3, 
                "address": "Nighoj, Shirdi", 
                "description": "Premium luxury resort hotel offering a tranquil spa, pool, and immediate proximity to Sai Baba Temple.",
                "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800"
            },
            {
                "name": "Hotel Sai Leela", 
                "lat": 19.7672, 
                "lng": 74.4725, 
                "rating": 4.1, 
                "price_level": 2, 
                "address": "Pimpalwadi Road, Shirdi", 
                "description": "Comfortable family-friendly mid-range resort with landscaped gardens and direct temple shuttles.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "Shree Naivedya Restaurant", 
                "lat": 19.7668, 
                "lng": 74.4752, 
                "rating": 4.3, 
                "types": ["restaurant"], 
                "famous_dish": "Maharashtrian Puran Poli & Special Thali", 
                "description": "Highly recommended pure vegetarian dining spot serving excellent North Indian, South Indian, and local Maharashtrian cuisine.",
                "image_url": "https://images.unsplash.com/photo-155096687139f-1a9610e75525?w=800"
            }
        ]
    },
    "jim corbett": {
        "coords": {"lat": 29.4121, "lng": 78.8596},
        "attractions": [
            {
                "name": "Dhikala Zone (Safari & Forest Rest House)", 
                "lat": 29.5218, 
                "lng": 78.8596, 
                "rating": 4.8, 
                "types": ["park", "natural_feature"], 
                "description": "The ultimate wildlife core zone of Jim Corbett, famous for Bengal tigers and picturesque grassy meadows.",
                "image_url": "https://images.unsplash.com/photo-1615959189197-484c0fc2665a?w=800",
                "estimated_cost": 2500.0,
                "opening_hours": "6:00 AM - 10:00 AM, 2:00 PM - 6:00 PM"
            },
            {
                "name": "Bijrani Zone Safari Gate", 
                "lat": 29.4265, 
                "lng": 78.7830, 
                "rating": 4.6, 
                "types": ["park"], 
                "description": "Highly popular safari zone featuring mixed forest vegetation and outstanding leopard/tiger sightings.",
                "image_url": "https://images.unsplash.com/photo-1590483736622-39da8af75bba?w=800",
                "estimated_cost": 1500.0,
                "opening_hours": "6:00 AM - 10:00 AM, 2:00 PM - 6:00 PM"
            },
            {
                "name": "Garjiya Devi Temple (Corbett)", 
                "lat": 29.4795, 
                "lng": 78.7758, 
                "rating": 4.7, 
                "types": ["place_of_worship", "hindu_temple"], 
                "description": "Scenic sacred temple situated on a massive rock in the middle of the Kosi River.",
                "image_url": "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "6:00 AM - 6:00 PM"
            },
            {
                "name": "Corbett Waterfall", 
                "lat": 29.4121, 
                "lng": 79.1350, 
                "rating": 4.4, 
                "types": ["nature", "waterfall"], 
                "description": "Lovely tranquil waterfall surrounded by dense teak wood forests, offering peaceful picnics.",
                "image_url": "https://images.unsplash.com/photo-1588666309990-d68f08e3d4a6?w=800",
                "estimated_cost": 50.0,
                "opening_hours": "9:00 AM - 5:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "Aahana The Corbett Wilderness", 
                "lat": 29.3905, 
                "lng": 78.8020, 
                "rating": 4.8, 
                "price_level": 4, 
                "address": "Sawaldeh Village, Jim Corbett", 
                "description": "Luxury 5-star eco-resort offering premium lodges, wilderness walking paths, and wellness retreats.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            },
            {
                "name": "Clarissa Resort Jim Corbett", 
                "lat": 29.4310, 
                "lng": 78.7905, 
                "rating": 4.3, 
                "price_level": 2, 
                "address": "Choi Village, AP Road, Corbett", 
                "description": "Charming jungle resort featuring spacious lawns, outdoor pools, and immediate safari gateway connections.",
                "image_url": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "The Safari Café", 
                "lat": 29.4202, 
                "lng": 78.8011, 
                "rating": 4.5, 
                "types": ["restaurant"], 
                "famous_dish": "Kumaoni Bhat ki Churkani & Bhang ki Chutney", 
                "description": "Highly acclaimed open-air dining spot offering exquisite authentic Kumaoni mountain cuisine and thalis.",
                "image_url": "https://images.unsplash.com/photo-1552566626-52f8b828add9?w=800"
            }
        ]
    },
    "leh ladakh": {
        "coords": {"lat": 34.1526, "lng": 77.5771},
        "elevation": 3524.0,
        "attractions": [
            {
                "name": "Leh Palace & Market (Acclimatization Walk)", 
                "lat": 34.1654, 
                "lng": 77.5862, 
                "rating": 4.5, 
                "types": ["historic_site", "tourist_attraction"], 
                "description": "Leisurely acclimatization walk around the historic 17th-century royal palace overlooking Leh city.",
                "image_url": "https://images.unsplash.com/photo-1596422846543-75c6fc18a523?w=800",
                "estimated_cost": 250.0,
                "opening_hours": "8:00 AM - 5:00 PM"
            },
            {
                "name": "Pangong Tso Lake (High Altitude)", 
                "lat": 33.7291, 
                "lng": 78.4719, 
                "rating": 4.9, 
                "types": ["natural_feature", "lake"], 
                "description": "Breathtaking high-altitude endorheic lake extending from India to Tibet, famous for changing hues.",
                "image_url": "https://images.unsplash.com/photo-1605649487212-47bdab064df7?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Khardung La Pass (High Altitude)", 
                "lat": 34.2787, 
                "lng": 77.6047, 
                "rating": 4.8, 
                "types": ["mountain_pass", "tourist_attraction"], 
                "description": "One of the world's highest motorable passes offering panoramic views of Karakoram Range.",
                "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Shanti Stupa (Leh)", 
                "lat": 34.1722, 
                "lng": 77.5744, 
                "rating": 4.7, 
                "types": ["place_of_worship", "tourist_attraction"], 
                "description": "White-domed Buddhist stupa on a hilltop, built for world peace, offering golden sunset vistas.",
                "image_url": "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "5:00 AM - 9:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "The Grand Dragon Ladakh", 
                "lat": 34.1502, 
                "lng": 77.5805, 
                "rating": 4.8, 
                "price_level": 4, 
                "address": "Old Road, Sheynam, Leh", 
                "description": "Premier luxury eco-hotel offering heated rooms, fine Koshur/Ladakhi dining, and breathtaking mountain views.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            },
            {
                "name": "Gomang Boutique Hotel Leh", 
                "lat": 34.1585, 
                "lng": 77.5702, 
                "rating": 4.6, 
                "price_level": 3, 
                "address": "Changspa Road, Leh", 
                "description": "Charming boutique hotel featuring beautiful local woodcraft, library, and panoramic valley decks.",
                "image_url": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "The Tibetan Kitchen", 
                "lat": 34.1610, 
                "lng": 77.5840, 
                "rating": 4.7, 
                "types": ["restaurant"], 
                "famous_dish": "Ladakhi Thukpa & Spinach Cheese Momos", 
                "description": "Famous open-air courtyard restaurant serving the finest authentic Tibetan and Ladakhi mountain food.",
                "image_url": "https://images.unsplash.com/photo-1552566626-52f8b828add9?w=800"
            }
        ]
    },
    "andaman": {
        "coords": {"lat": 11.6234, "lng": 92.7265},
        "attractions": [
            {
                "name": "Havelock Island (Swaraj Dweep)", 
                "lat": 12.0294, 
                "lng": 92.9902, 
                "rating": 4.8, 
                "types": ["beach", "island"], 
                "description": "Island paradise known for beautiful sandy beaches like Radhanagar Beach and scuba diving.",
                "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
                "estimated_cost": 500.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Radhanagar Beach (Havelock)", 
                "lat": 11.9862, 
                "lng": 92.9520, 
                "rating": 4.9, 
                "types": ["beach", "tourist_attraction"], 
                "description": "Stunning crescent-shaped beach with turquoise waters and white sand, ideal for sunsets.",
                "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800",
                "estimated_cost": 0.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Neil Island (Shaheed Dweep)", 
                "lat": 11.8322, 
                "lng": 93.0510, 
                "rating": 4.6, 
                "types": ["beach", "island"], 
                "description": "Tranquil island known for scenic coral reefs, marine biodiversity, and snorkeling spots.",
                "image_url": "https://images.unsplash.com/photo-1506929562872-bb421503ef21?w=800",
                "estimated_cost": 400.0,
                "opening_hours": "Open 24 Hours"
            },
            {
                "name": "Cellular Jail National Memorial", 
                "lat": 11.6738, 
                "lng": 92.7479, 
                "rating": 4.7, 
                "types": ["historic_site", "museum"], 
                "description": "Historic colonial prison monument where freedom fighters were exiled, showcasing light & sound show.",
                "image_url": "https://images.unsplash.com/photo-1548013146-72479768bada?w=800",
                "estimated_cost": 100.0,
                "opening_hours": "9:00 AM - 5:00 PM"
            },
            {
                "name": "Baratang Island (Caves & Mangroves)", 
                "lat": 12.2227, 
                "lng": 92.7876, 
                "rating": 4.5, 
                "types": ["nature", "caves"], 
                "description": "Known for unique mud volcanoes, limestone caves, and dense mangrove boat rides.",
                "image_url": "https://images.unsplash.com/photo-1588666309990-d68f08e3d4a6?w=800",
                "estimated_cost": 800.0,
                "opening_hours": "7:00 AM - 3:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "Taj Exotica Resort & Spa, Andamans", 
                "lat": 11.9870, 
                "lng": 92.9515, 
                "rating": 4.9, 
                "price_level": 4, 
                "address": "Radhanagar Beach, Havelock Island", 
                "description": "Luxury 5-star beachfront resort featuring private villas, direct beach access, and premium spa.",
                "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800"
            },
            {
                "name": "Barefoot at Havelock", 
                "lat": 11.9845, 
                "lng": 92.9535, 
                "rating": 4.6, 
                "price_level": 3, 
                "address": "Radhanagar Beach, Havelock Island", 
                "description": "Rustic luxury eco-resort nestled in tropical rainforests right next to the pristine beach.",
                "image_url": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"
            },
            {
                "name": "Symphony Palms Beach Resort", 
                "lat": 12.0305, 
                "lng": 92.9850, 
                "rating": 4.3, 
                "price_level": 3, 
                "address": "Govind Nagar Beach, Havelock Island", 
                "description": "Charming beachfront resort featuring private cottages, coconut groves, and sea-view dining.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "Something Different - A Beachside Cafe", 
                "lat": 12.0320, 
                "lng": 92.9860, 
                "rating": 4.5, 
                "types": ["cafe", "restaurant"], 
                "famous_dish": "Grilled Lobster & Coastal Curry", 
                "description": "Quirky beachfront cafe serving delectable seafood, international cuisines, and refreshing mocktails.",
                "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800"
            },
            {
                "name": "Full Moon Cafe", 
                "lat": 12.0285, 
                "lng": 92.9840, 
                "rating": 4.4, 
                "types": ["restaurant"], 
                "famous_dish": "Fresh Catch & Crab Masala", 
                "description": "Famous cozy courtyard cafe near the beach, specializing in fresh local seafood, juices, and desserts.",
                "image_url": "https://images.unsplash.com/photo-1552566626-52f8b828add9?w=800"
            }
        ]
    },
    "orlando": {
        "coords": {"lat": 28.5383, "lng": -81.3792},
        "attractions": [
            {
                "name": "Magic Kingdom Park", 
                "lat": 28.4178, 
                "lng": -81.5812, 
                "rating": 4.9, 
                "types": ["theme_park", "tourist_attraction"], 
                "description": "Iconic fairy-tale park featuring Cinderella Castle, classic rides, and spectacular fireworks.",
                "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
                "estimated_cost": 12000.0,
                "opening_hours": "9:00 AM - 10:00 PM"
            },
            {
                "name": "Universal Studios Florida", 
                "lat": 28.4754, 
                "lng": -81.4684, 
                "rating": 4.8, 
                "types": ["theme_park", "tourist_attraction"], 
                "description": "Dynamic production-themed park with movie-themed simulator rides, shows, and coasters.",
                "image_url": "https://images.unsplash.com/photo-1596422846543-75c6fc18a523?w=800",
                "estimated_cost": 11000.0,
                "opening_hours": "9:00 AM - 9:00 PM"
            },
            {
                "name": "Disney's Epcot", 
                "lat": 28.3747, 
                "lng": -81.5494, 
                "rating": 4.7, 
                "types": ["theme_park", "tourist_attraction"], 
                "description": "Futuristic park showcasing global culture at the World Showcase and high-tech innovations.",
                "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800",
                "estimated_cost": 11500.0,
                "opening_hours": "9:00 AM - 9:00 PM"
            },
            {
                "name": "Disney's Hollywood Studios", 
                "lat": 28.3575, 
                "lng": -81.5583, 
                "rating": 4.7, 
                "types": ["theme_park", "tourist_attraction"], 
                "description": "Dedicated to show business and movies, featuring Star Wars: Galaxy's Edge and Toy Story Land.",
                "image_url": "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800",
                "estimated_cost": 11500.0,
                "opening_hours": "9:00 AM - 9:00 PM"
            },
            {
                "name": "Universal's Islands of Adventure", 
                "lat": 28.4716, 
                "lng": -81.4707, 
                "rating": 4.8, 
                "types": ["theme_park", "tourist_attraction"], 
                "description": "Action-packed park featuring themed lands with cutting-edge rides, superheroes, and Harry Potter.",
                "image_url": "https://images.unsplash.com/photo-1588666309990-d68f08e3d4a6?w=800",
                "estimated_cost": 11000.0,
                "opening_hours": "9:00 AM - 8:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "Disney's Grand Floridian Resort & Spa", 
                "lat": 28.4109, 
                "lng": -81.5886, 
                "rating": 4.8, 
                "price_level": 4, 
                "address": "Orlando, FL", 
                "description": "Luxury 5-star themed resort offering elegant Victorian-style details and premium spas.",
                "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800"
            },
            {
                "name": "Universal's Cabana Bay Beach Resort", 
                "lat": 28.4655, 
                "lng": -81.4735, 
                "rating": 4.4, 
                "price_level": 2, 
                "address": "Orlando, FL", 
                "description": "Retro-themed resort with family suites, bowling alley, and two massive sand beaches.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "Mythos Restaurant", 
                "lat": 28.4718, 
                "lng": -81.4712, 
                "rating": 4.6, 
                "types": ["restaurant"], 
                "famous_dish": "Mediterranean Beef Kebab Skewers", 
                "description": "Unique award-winning themed eatery offering cavernous cave walls and beautiful indoor waterfalls.",
                "image_url": "https://images.unsplash.com/photo-155096687139f-1a9610e75525?w=800"
            },
            {
                "name": "Be Our Guest Restaurant", 
                "lat": 28.4208, 
                "lng": -81.5815, 
                "rating": 4.5, 
                "types": ["restaurant"], 
                "famous_dish": "French-inspired Castle Dinner", 
                "description": "Regal French dining inside the grand ballroom of the Beast's Castle in Fantasyland.",
                "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800"
            }
        ]
    },
    "napa valley": {
        "coords": {"lat": 38.2976, "lng": -122.2864},
        "attractions": [
            {
                "name": "Castello di Amorosa", 
                "lat": 38.5582, 
                "lng": -122.5430, 
                "rating": 4.8, 
                "types": ["winery", "tourist_attraction"], 
                "description": "Stunning authentically styled 13th-century Tuscan castle winery offering cellar tours and tastings.",
                "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
                "estimated_cost": 5000.0,
                "opening_hours": "10:00 AM - 5:00 PM"
            },
            {
                "name": "Robert Mondavi Winery", 
                "lat": 38.4320, 
                "lng": -122.3980, 
                "rating": 4.7, 
                "types": ["winery", "tourist_attraction"], 
                "description": "Historic winery estate offering highly acclaimed educational vineyard walks and reserve tastings.",
                "image_url": "https://images.unsplash.com/photo-1596422846543-75c6fc18a523?w=800",
                "estimated_cost": 4500.0,
                "opening_hours": "10:00 AM - 5:00 PM"
            },
            {
                "name": "Domaine Carneros", 
                "lat": 38.2435, 
                "lng": -122.2980, 
                "rating": 4.7, 
                "types": ["winery"], 
                "description": "Stunning French-style chateau specializing in organic sparkling wines, featuring outdoor tasting terraces.",
                "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800",
                "estimated_cost": 4000.0,
                "opening_hours": "10:00 AM - 5:30 PM"
            },
            {
                "name": "Opus One Winery", 
                "lat": 38.4390, 
                "lng": -122.3995, 
                "rating": 4.8, 
                "types": ["winery"], 
                "description": "Ultra-premium architecturally striking winery focusing exclusively on single legendary proprietary red blends.",
                "image_url": "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800",
                "estimated_cost": 9000.0,
                "opening_hours": "10:00 AM - 4:00 PM"
            },
            {
                "name": "Inglenook Winery", 
                "lat": 38.4554, 
                "lng": -122.4210, 
                "rating": 4.6, 
                "types": ["winery", "tourist_attraction"], 
                "description": "Historic chateau estate with a rich heritage, showcasing gorgeous stone caves and premium tastings.",
                "image_url": "https://images.unsplash.com/photo-1588666309990-d68f08e3d4a6?w=800",
                "estimated_cost": 6000.0,
                "opening_hours": "10:00 AM - 5:00 PM"
            }
        ],
        "hotels": [
            {
                "name": "Auberge du Soleil", 
                "lat": 38.4800, 
                "lng": -122.3480, 
                "rating": 4.8, 
                "price_level": 4, 
                "address": "Rutherford, CA", 
                "description": "Luxury 5-star hillside resort offering private maisons, Michelin-starred dining, and epic valley vistas.",
                "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800"
            },
            {
                "name": "Senza Hotel", 
                "lat": 38.3475, 
                "lng": -122.3245, 
                "rating": 4.4, 
                "price_level": 3, 
                "address": "Napa, CA", 
                "description": "Stylish 4-star boutique hotel combining modern architecture with peaceful vineyard surrounding paths.",
                "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800"
            }
        ],
        "restaurants": [
            {
                "name": "The French Laundry", 
                "lat": 38.4042, 
                "lng": -122.3648, 
                "rating": 4.8, 
                "types": ["restaurant"], 
                "famous_dish": "Chef's Nine-Course Tasting Menu", 
                "description": "Legendary 3-Michelin-star landmark institution offering unparalleled French gastronomy by Thomas Keller.",
                "image_url": "https://images.unsplash.com/photo-155096687139f-1a9610e75525?w=800"
            },
            {
                "name": "Bouchon Bistro", 
                "lat": 38.4045, 
                "lng": -122.3652, 
                "rating": 4.6, 
                "types": ["restaurant"], 
                "famous_dish": "Steak Frites & Escargots", 
                "description": "Thomas Keller's classic French bistro serving spectacular, authentic fare in a vibrant setting.",
                "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800"
            }
        ]
    }
}


class GoogleMapsService:
    def __init__(self):
        self.api_key = settings.GOOGLE_MAPS_API_KEY
        self.client = httpx.AsyncClient()

    def _cache_key(self, namespace: str, payload: Dict[str, Any]) -> str:
        stable = json.dumps(payload, sort_keys=True, default=str)
        digest = hashlib.sha256(stable.encode("utf-8")).hexdigest()[:24]
        return f"google:{namespace}:{digest}"

    async def _get_cached_json(self, key: str) -> Optional[Any]:
        raw = await cache_manager.get(key)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Invalid cache payload for key=%s", key)
            return None

    async def _set_cached_json(self, key: str, value: Any) -> None:
        await cache_manager.set(key, value, expire_seconds=settings.EXTERNAL_API_CACHE_TTL_SECONDS)

    async def _get_json_with_retry(self, url: str, params: Dict[str, Any], operation_name: str) -> Dict[str, Any]:
        async def _request() -> Dict[str, Any]:
            response = await self.client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            return response.json()

        return await retry_async(_request, operation_name=operation_name)

    def _is_high_altitude(self, destination: Optional[str]) -> bool:
        """Helper to check if destination is in a high-altitude / remote mountain region."""
        if not destination:
            return False
        lower_dest = destination.lower()
        mountain_keywords = {
            "leh", "ladakh", "spiti", "lahaul", "keylong", "kaza", "glacier", "alps", 
            "swiss alps", "zermatt", "chamonix", "everest", "annapurna", "himalayas", 
            "gulmarg", "sonamarg", "pahalgam"
        }
        return any(kw in lower_dest for kw in mountain_keywords)

    def _is_island_coastal(self, destination: Optional[str]) -> bool:
        """Helper to check if destination is an island or coastal resort region."""
        if not destination:
            return False
        lower_dest = destination.lower()
        island_keywords = {
            "andaman", "maldives", "havelock", "port blair", "neil island", "boracay", 
            "phuket", "koh samui", "bali", "santorini", "hawaii", "seychelles", "maui", "oahu"
        }
        return any(kw in lower_dest for kw in island_keywords)

    def _is_theme_park(self, destination: Optional[str]) -> bool:
        """Helper to check if destination is a major theme park hub."""
        if not destination:
            return False
        lower_dest = destination.lower()
        theme_park_keywords = {
            "orlando", "sentosa", "disney", "universal studios", "disneyland", "disneyworld", 
            "six flags", "cedar point", "europa park", "amusement park", "theme park"
        }
        return any(kw in lower_dest for kw in theme_park_keywords)

    def _is_wine_region(self, destination: Optional[str]) -> bool:
        """Helper to check if destination is a major wine region / culinary hub."""
        if not destination:
            return False
        lower_dest = destination.lower()
        wine_keywords = {
            "napa", "sonoma", "tuscany", "nashik", "vineyard", "winery", "wine region", 
            "bordeaux", "mendoza", "champagne", "rioja", "barolo"
        }
        return any(kw in lower_dest for kw in wine_keywords)

    def _get_mock_key(self, name: str) -> Optional[str]:
        """Resolves a destination or location name to a standard mock dataset key with fuzzy matching."""
        from typing import Optional
        lower_name = name.lower()
        for key in MOCK_DATASETS.keys():
            if key in lower_name:
                return key
            # Spelling variation fallbacks
            if key == "shirdi" and ("shird" in lower_name or "sai baba" in lower_name):
                return key
            if key == "tirupati" and ("tirupat" in lower_name or "venkateswara" in lower_name):
                return key
            if key == "jim corbett" and ("corbett" in lower_name or "jimcorbett" in lower_name):
                return key
            if key == "leh ladakh" and ("leh" in lower_name or "ladakh" in lower_name):
                return key
            if key == "andaman" and ("andaman" in lower_name or "port blair" in lower_name or "havelock" in lower_name or "neil island" in lower_name):
                return key
            if key == "orlando" and ("orlando" in lower_name or "disney" in lower_name or "universal" in lower_name or "sentosa" in lower_name):
                return key
            if key == "napa valley" and ("napa" in lower_name or "sonoma" in lower_name or "tuscany" in lower_name or "nashik" in lower_name):
                return key
        return None

    async def get_elevation(self, coords: Coordinates, destination: Optional[str] = None) -> float:
        """Fetches the elevation in meters for a given coordinate or destination name."""
        mock_key = self._get_mock_key(destination) if destination else None
        if not self.api_key:
            if mock_key and "elevation" in MOCK_DATASETS[mock_key]:
                return MOCK_DATASETS[mock_key]["elevation"]
            return 0.0
            
        url = "https://maps.googleapis.com/maps/api/elevation/json"
        params = {"locations": f"{coords.lat},{coords.lng}", "key": self.api_key}
        cache_key = self._cache_key("elevation", {"lat": coords.lat, "lng": coords.lng, "destination": destination})
        cached = await self._get_cached_json(cache_key)
        if cached is not None:
            return float(cached)

        try:
            data = await self._get_json_with_retry(url, params, "google_elevation")
            if data.get("status") == "OK" and data.get("results"):
                elevation = data["results"][0]["elevation"]
                await self._set_cached_json(cache_key, elevation)
                return elevation
        except Exception as e:
            logger.error(f"Elevation API error: {str(e)}")
            
        # Fallback to mock elevation if API fails but mock key is available
        if mock_key and "elevation" in MOCK_DATASETS[mock_key]:
            return MOCK_DATASETS[mock_key]["elevation"]
            
        return 0.0

    async def geocode(self, location_name: str) -> Coordinates:
        """Resolves a string location to its lat/lng coordinates."""
        if not self.api_key:
            # Check mock fallbacks first
            mock_key = self._get_mock_key(location_name)
            if mock_key:
                coords = MOCK_DATASETS[mock_key]["coords"]
                return Coordinates(lat=coords["lat"], lng=coords["lng"])
            
            # General fallback if key matches nothing specific
            logger.info(f"Using general geocode fallback for: {location_name}")
            return Coordinates(lat=15.2993, lng=74.1240)  # Default Goa coords

        url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {"address": location_name, "key": self.api_key}
        cache_key = self._cache_key("geocode", {"location": location_name})
        cached = await self._get_cached_json(cache_key)
        if cached:
            return Coordinates(**cached)
        
        try:
            data = await self._get_json_with_retry(url, params, "google_geocode")
            if data.get("status") == "OK" and data.get("results"):
                loc = data["results"][0]["geometry"]["location"]
                coords = Coordinates(lat=loc["lat"], lng=loc["lng"])
                await self._set_cached_json(cache_key, coords)
                return coords
            logger.warning(f"Geocode API returned status: {data.get('status')}. Using fallback.")
        except Exception as e:
            logger.error(f"Geocode error: {str(e)}. Using fallback.")
            
        return Coordinates(lat=15.2993, lng=74.1240)

    async def get_attractions(self, destination: str, coords: Coordinates, preferences: List[str]) -> List[AttractionPlace]:
        """Fetches top attraction places near coordinates matching preferences."""
        mock_key = self._get_mock_key(destination)
        if not self.api_key:
            if mock_key:
                return [AttractionPlace(**place) for place in MOCK_DATASETS[mock_key]["attractions"]]
            # General default
            return [AttractionPlace(**place) for place in MOCK_DATASETS["goa"]["attractions"]]

        # Google Maps Text Search API
        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        
        pilgrimage_keywords = {
            "shirdi", "shirdhi", "tirupati", "tirupathi", "tirumala", "varanasi", "rishikesh", "haridwar", 
            "kedarnath", "badrinath", "amarnath", "amritsar", "puri", "madurai", 
            "rameshwaram", "dwarka", "ayodhya", "mathura", "vrindavan", "kashi", 
            "bodhgaya", "vaishno", "shrine", "pilgrimage", "spiritual", "vatican", 
            "mecca", "medina", "lourdes", "jerusalem"
        }
        
        lower_dest = destination.lower()
        safari_keywords = {
            "safari", "national park", "wildlife", "reserve", "corbett", "ranthambore", "gir", "kaziranga", 
            "serengeti", "yellowstone", "kruger"
        }
        
        is_pilgrimage = any(k in lower_dest for k in pilgrimage_keywords) or any(
            any(k in p.lower() for k in ["temple", "spiritual", "pilgrimage", "religious", "shrine", "worship", "church", "mosque"]) 
            for p in preferences
        )
        is_safari = any(k in lower_dest for k in safari_keywords) or any(
            any(k in p.lower() for k in ["safari", "wildlife", "nature", "national park", "jungle"]) 
            for p in preferences
        )
        is_mountain = self._is_high_altitude(destination)
        is_island = self._is_island_coastal(destination)
        is_theme_park = self._is_theme_park(destination)
        is_wine_region = self._is_wine_region(destination)
        
        if is_safari:
            query = f"famous safari gates, national park zones, wildlife sanctuaries, viewpoints, tourist attractions in {destination}"
        elif is_mountain:
            query = f"mountain passes, valley viewpoints, high-altitude lakes, monasteries, tourist attractions in {destination}"
        elif is_island:
            query = f"scuba diving centers, boat tours, beaches, water sports in {destination}"
        elif is_theme_park:
            query = f"theme parks, amusement parks, water parks, major entertainment complexes, tourist attractions in {destination}"
        elif is_wine_region:
            query = f"wineries, vineyards, wine tasting cellars, estate tours, points of interest in {destination}"
        elif is_pilgrimage:
            query = f"famous temples, shrines, points of interest, tourist attractions in {destination}"
        else:
            query = f"tourist attractions, landmarks, top points of interest in {destination}"
            
        if preferences:
            query += " for " + " ".join(preferences)
            
        params = {
            "query": query,
            "location": f"{coords.lat},{coords.lng}",
            "radius": "20000",
            "key": self.api_key
        }
        cache_key = self._cache_key(
            "attractions",
            {"destination": destination, "lat": coords.lat, "lng": coords.lng, "preferences": preferences},
        )
        cached = await self._get_cached_json(cache_key)
        if cached:
            return [AttractionPlace(**place) for place in cached]
        
        try:
            data = await self._get_json_with_retry(url, params, "google_places_attractions")
            places = []
            if data.get("status") in ("OK", "ZERO_RESULTS"):
                for result in data.get("results", [])[:10]: # Cap at 10 to limit token usage and keep high quality
                    geom = result["geometry"]["location"]
                    
                    # Resolve Google Places CDN Photo URL
                    photo_url = None
                    if "photos" in result and result["photos"]:
                        photo_ref = result["photos"][0]["photo_reference"]
                        photo_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photo_reference={photo_ref}&key={self.api_key}"
                    
                    places.append(AttractionPlace(
                        name=result["name"],
                        lat=geom["lat"],
                        lng=geom["lng"],
                        rating=result.get("rating", 4.0),
                        types=result.get("types", []),
                        address=result.get("formatted_address", ""),
                        description=f"Popular sightseeing spot in {destination} rated {result.get('rating', '')} stars.",
                        image_url=photo_url,
                        estimated_cost=0.0,  # General fallback
                        opening_hours="9:00 AM - 6:00 PM"
                    ))
                await self._set_cached_json(cache_key, places)
                return places
            logger.warning(f"Places API status: {data.get('status')}")
        except Exception as e:
            logger.error(f"Error fetching attractions: {str(e)}")

        return [AttractionPlace(**place) for place in MOCK_DATASETS["goa"]["attractions"]]

    async def get_hotels(self, destination: str, coords: Coordinates, hotel_class: List[str]) -> List[HotelPlace]:
        """Fetches hotel recommendations matching user hotel preferences."""
        mock_key = self._get_mock_key(destination)
        if not self.api_key:
            if mock_key:
                return [HotelPlace(**hotel) for hotel in MOCK_DATASETS[mock_key]["hotels"]]
            return [HotelPlace(**hotel) for hotel in MOCK_DATASETS["goa"]["hotels"]]

        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        lower_dest = destination.lower()
        safari_keywords = {"safari", "national park", "wildlife", "reserve", "corbett", "ranthambore", "gir", "kaziranga", "serengeti", "yellowstone", "kruger"}
        is_safari = any(k in lower_dest for k in safari_keywords) or any(
            any(k in hc.lower() for k in ["safari", "wildlife", "nature", "lodge", "jungle"])
            for hc in hotel_class
        )
        is_mountain = self._is_high_altitude(destination)
        is_island = self._is_island_coastal(destination)
        is_theme_park = self._is_theme_park(destination)
        is_wine_region = self._is_wine_region(destination)
        if is_safari:
            query = f"wilderness resorts, forest lodges, nature stays in {destination}"
        elif is_mountain:
            query = f"heated hotels, cozy resorts, warm stays, mountain homestays in {destination}"
        elif is_island:
            query = f"beachfront resorts, overwater villas, luxury beach stays in {destination}"
        elif is_theme_park:
            query = f"family resorts, themed hotels, theme park hotels in {destination}"
        elif is_wine_region:
            query = f"boutique winery hotels, luxury vineyard resorts, estate stays in {destination}"
        else:
            query = f"hotels resorts in {destination}"
        if hotel_class:
            query += " " + " ".join(hotel_class)

        params = {
            "query": query,
            "location": f"{coords.lat},{coords.lng}",
            "radius": "15000",
            "key": self.api_key
        }
        cache_key = self._cache_key(
            "hotels",
            {"destination": destination, "lat": coords.lat, "lng": coords.lng, "hotel_class": hotel_class},
        )
        cached = await self._get_cached_json(cache_key)
        if cached:
            return [HotelPlace(**hotel) for hotel in cached]

        try:
            data = await self._get_json_with_retry(url, params, "google_places_hotels")
            hotels = []
            if data.get("status") in ("OK", "ZERO_RESULTS"):
                for result in data.get("results", [])[:6]:
                    geom = result["geometry"]["location"]
                    
                    # Resolve Google Places CDN Photo URL
                    photo_url = None
                    if "photos" in result and result["photos"]:
                        photo_ref = result["photos"][0]["photo_reference"]
                        photo_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photo_reference={photo_ref}&key={self.api_key}"
                    
                    hotels.append(HotelPlace(
                        name=result["name"],
                        lat=geom["lat"],
                        lng=geom["lng"],
                        rating=result.get("rating", 4.0),
                        price_level=result.get("price_level", 2),
                        address=result.get("formatted_address", ""),
                        description=f"Highly rated accommodation option in {destination}.",
                        image_url=photo_url
                    ))
                await self._set_cached_json(cache_key, hotels)
                return hotels
        except Exception as e:
            logger.error(f"Error fetching hotels: {str(e)}")

        return [HotelPlace(**hotel) for hotel in MOCK_DATASETS["goa"]["hotels"]]

    async def get_restaurants(self, destination: str, coords: Coordinates, food_preferences: List[str]) -> List[RestaurantPlace]:
        """Fetches famous food spots and restaurants matching preferences."""
        mock_key = self._get_mock_key(destination)
        if not self.api_key:
            if mock_key:
                return [RestaurantPlace(**rest) for rest in MOCK_DATASETS[mock_key]["restaurants"]]
            return [RestaurantPlace(**rest) for rest in MOCK_DATASETS["goa"]["restaurants"]]

        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        lower_dest = destination.lower()
        safari_keywords = {"safari", "national park", "wildlife", "reserve", "corbett", "ranthambore", "gir", "kaziranga", "serengeti", "yellowstone", "kruger"}
        is_safari = any(k in lower_dest for k in safari_keywords) or any(
            any(k in fp.lower() for k in ["safari", "wildlife", "nature", "lodge", "jungle", "local"])
            for fp in food_preferences
        )
        is_mountain = self._is_high_altitude(destination)
        is_island = self._is_island_coastal(destination)
        is_theme_park = self._is_theme_park(destination)
        is_wine_region = self._is_wine_region(destination)
        if is_safari:
            query = f"famous dining, local restaurants, resort cafes near {destination}"
        elif is_mountain:
            query = f"warm cafes, local mountain dining, tibetan restaurants, hot food spots in {destination}"
        elif is_island:
            query = f"beachside cafes, seafood restaurants, ocean view dining near {destination}"
        elif is_theme_park:
            query = f"famous restaurants, themed dining, family restaurants near {destination}"
        elif is_wine_region:
            query = f"gourmet restaurants, farm-to-table dining, wine-pairing dining near {destination}"
        else:
            query = f"famous restaurants dining in {destination}"
        if food_preferences:
            query += " " + " ".join(food_preferences)

        params = {
            "query": query,
            "location": f"{coords.lat},{coords.lng}",
            "radius": "15000",
            "key": self.api_key
        }
        cache_key = self._cache_key(
            "restaurants",
            {"destination": destination, "lat": coords.lat, "lng": coords.lng, "food_preferences": food_preferences},
        )
        cached = await self._get_cached_json(cache_key)
        if cached:
            return [RestaurantPlace(**rest) for rest in cached]

        try:
            data = await self._get_json_with_retry(url, params, "google_places_restaurants")
            rests = []
            if data.get("status") in ("OK", "ZERO_RESULTS"):
                for result in data.get("results", [])[:6]:
                    geom = result["geometry"]["location"]
                    
                    # Resolve Google Places CDN Photo URL
                    photo_url = None
                    if "photos" in result and result["photos"]:
                        photo_ref = result["photos"][0]["photo_reference"]
                        photo_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photo_reference={photo_ref}&key={self.api_key}"
                    
                    rests.append(RestaurantPlace(
                        name=result["name"],
                        lat=geom["lat"],
                        lng=geom["lng"],
                        rating=result.get("rating", 4.0),
                        types=result.get("types", []),
                        address=result.get("formatted_address", ""),
                        famous_dish="Local delicacies",
                        description=f"Recommended dining experience offering great local food.",
                        image_url=photo_url
                    ))
                await self._set_cached_json(cache_key, rests)
                return rests
        except Exception as e:
            logger.error(f"Error fetching restaurants: {str(e)}")

        return [RestaurantPlace(**rest) for rest in MOCK_DATASETS["goa"]["restaurants"]]

    async def get_distance_matrix(self, origin: Tuple[float, float], destination: Tuple[float, float], destination_name: Optional[str] = None) -> Tuple[float, float]:
        """Calculates distance (km) and travel duration (hours) between two points with mountain/island region scaling."""
        is_mountain = self._is_high_altitude(destination_name) if destination_name else False
        is_island = self._is_island_coastal(destination_name) if destination_name else False
        if not self.api_key:
            # Deterministic distance calculation using spherical geometry (Haversine approximation)
            import math
            lat1, lon1 = origin
            lat2, lon2 = destination
            R = 6371  # Radius of earth in km
            d_lat = math.radians(lat2 - lat1)
            d_lon = math.radians(lon2 - lon1)
            a = math.sin(d_lat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            dist_km = R * c
            
            if is_island:
                if dist_km > 8.0:
                    duration_hours = (dist_km / 30.0) + 1.5
                else:
                    duration_hours = dist_km / 35.0
            else:
                speed = 20.0 if is_mountain else 45.0
                duration_hours = dist_km / speed
            return dist_km, duration_hours

        url = "https://maps.googleapis.com/maps/api/distancematrix/json"
        params = {
            "origins": f"{origin[0]},{origin[1]}",
            "destinations": f"{destination[0]},{destination[1]}",
            "key": self.api_key
        }
        cache_key = self._cache_key(
            "distance_matrix",
            {"origin": origin, "destination": destination, "destination_name": destination_name},
        )
        cached = await self._get_cached_json(cache_key)
        if cached:
            return float(cached["distance_km"]), float(cached["duration_hours"])

        try:
            data = await self._get_json_with_retry(url, params, "google_distance_matrix")
            if data.get("status") == "OK" and data["rows"][0]["elements"][0]["status"] == "OK":
                elem = data["rows"][0]["elements"][0]
                dist_km = elem["distance"]["value"] / 1000.0
                duration_hours = elem["duration"]["value"] / 3600.0
                if is_island:
                    if dist_km > 8.0:
                        duration_hours = (dist_km / 30.0) + 1.5
                    else:
                        duration_hours = dist_km / 35.0
                elif is_mountain:
                    duration_hours *= 1.6
                await self._set_cached_json(
                    cache_key,
                    {"distance_km": dist_km, "duration_hours": duration_hours},
                )
                return dist_km, duration_hours
        except Exception as e:
            logger.error(f"Distance matrix calculation failed: {str(e)}")

        # Fallback Haversine calculation if API error
        import math
        lat1, lon1 = origin
        lat2, lon2 = destination
        R = 6371
        d_lat = math.radians(lat2 - lat1)
        d_lon = math.radians(lon2 - lon1)
        a = math.sin(d_lat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        dist_km = R * c
        if is_island:
            if dist_km > 8.0:
                duration_hours = (dist_km / 30.0) + 1.5
            else:
                duration_hours = dist_km / 35.0
        else:
            speed = 20.0 if is_mountain else 45.0
            duration_hours = dist_km / speed
        return dist_km, duration_hours

    async def close(self):
        await self.client.aclose()


# Global Singleton Instance
maps_service = GoogleMapsService()
