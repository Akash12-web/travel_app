# JatayuvAI: End-to-End AI Travel Planning Engine

JatayuvAI is a production-grade, highly intelligent, and type-safe AI Travel Planning backend system built with **FastAPI, LangGraph, Pydantic, and Google APIs (Maps, Geocoding, Places, Distance Matrix)**.

It is designed to solve real-world complex travel orchestration: parsing unstructured travel queries, geocoding coordinates, parallelizing API operations, running deterministic routing (K-Means/TSP) and stay fatigue algorithms, splitting budgets precisely, and structuring a validated JSON schema ready for direct frontend ingestion.

---

## 🚀 Key Architecture Highlights

1. **Deterministic Algorithmic Separation (Hybrid Architecture)**:
   - **Gemini LLM** strictly handles intent parsing, daily narrative theme generation, attraction descriptions, and localized restaurant recommendations.
   - **Deterministic Algorithms** (in Python) handle budget allocations (split ratios), geographical route clustering (K-Means), routing sequence (TSP Nearest Neighbor), distance calculations, stay fatigue, and validation logic. This guarantees mathematical accuracy and prevents AI hallucinations.
2. **LangGraph Parallel Execution**:
   - Executes Geocoding, followed by a multi-fork branch triggering parallel fetching of **Attractions, Hotels, Food, Transport, and Weather** nodes, joining back into the budget and routing engines.
3. **Resilient Local Mock-Fallbacks**:
   - If `GEMINI_API_KEY`, `GOOGLE_MAPS_API_KEY`, `REDIS_URL`, or database connections are absent or offline, the engine automatically triggers localized mock datasets and in-memory caches. This ensures the app is **100% executable out-of-the-box on any local environment** while immediately scaling to actual external APIs as soon as environment variables are declared.

---

## 📂 Directory Layout

```text
c:\SAI\JatayuvAI\
├── app/
│   ├── main.py                 # FastAPI Application Core
│   ├── config/
│   │   └── settings.py         # Type-safe Settings Loader (Pydantic Settings)
│   ├── schemas/
│   │   ├── request.py          # Request Payloads Validation
│   │   ├── response.py         # Core Frontend Structured JSON Schema
│   │   └── state.py            # Shared State model for LangGraph (TravelState)
│   ├── services/
│   │   ├── google_maps.py      # Geocoding, TextSearch, Distance Matrix
│   │   ├── weather.py          # OpenWeather / Seasons advisories
│   │   ├── transport.py        # Distance-fare Transportation calculations
│   │   └── llm.py              # Gemini LangChain wrapper with structured output
│   ├── optimizers/
│   │   ├── budget.py           # Allocation & ratio-weightings calculator
│   │   ├── route.py            # Geographic clustering (K-Means) & TSP routing
│   │   └── stay.py             # Hotel shifting & fatigue optimizer
│   ├── graphs/
│   │   ├── nodes.py            # LangGraph Node implementations
│   │   └── workflow.py         # StateGraph builder and compilation
│   ├── db/
│   │   └── session.py          # Async Database (SQLAlchemy + asyncpg) sessions
│   ├── cache/
│   │   └── redis_client.py     # Async Redis client with memory fallback
│   ├── api/
│   │   └── endpoints.py        # API endpoints (/plan and /plan/text)
│   └── utils/
│       └── logging.py          # Console structured logger setup
├── tests/
│   ├── test_optimizers.py      # PyTest checks for budget, route and stays
│   └── test_nodes.py           # PyTest checks for modular graph nodes
├── Dockerfile                  # Slim production python container configuration
├── docker-compose.yml          # Orchestrates backend, postgres, and redis
├── requirements.txt            # Package dependencies manifest
├── .env                        # Active local configurations
└── README.md                   # System documentation
```

---

## 🛠️ Local Startup Instructions

### 0. Clone the Repository
To get started, clone the repository to your local machine:

```bash
# Clone the repository
git clone https://github.com/your-username/JatayuvAI.git
cd JatayuvAI
```

**Note**: Replace `your-username` with your actual GitHub username or the appropriate repository URL.

### 1. Prerequisite Setup
Ensure you have **Python 3.10+** and **Git** installed. Set up the project environment:

```bash
# Create a virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (PowerShell):
venv\Scripts\Activate.ps1
# On Windows (CMD):
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration
Create a `.env` file in the project root with your API keys and database configuration:

```bash
# Copy the example environment file (if available)
cp .env.example .env

# OR create manually and add your configuration:
GEMINI_API_KEY=your_gemini_api_key
GOOGLE_MAPS_API_KEY=your_google_maps_api_key
REDIS_URL=redis://localhost:6379
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/jatayuvai
```

**Note**: The application works with mock data if API keys are not provided.

### 3. Run Unit Tests
To verify all algorithms, nodes, and schemas are 100% mathematically sound:

```bash
# Run all tests
pytest -v

# Run specific test file
pytest tests/test_optimizers.py -v
pytest tests/test_nodes.py -v
```

### 4. Launch Development Server
Start the FastAPI development server:

```bash
uvicorn app.main:app --reload --port 8000
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) in your browser to view the interactive **Swagger API documentation**.

Test the endpoints directly from the Swagger UI or use `curl`:

```bash
# Test the structured plan endpoint
curl -X POST "http://localhost:8000/api/v1/plan" \
  -H "Content-Type: application/json" \
  -d '{
    "source_location": "Hyderabad",
    "destination": "Goa",
    "number_of_days": 5,
    "number_of_travelers": 2,
    "budget": 50000.0,
    "travel_preferences": ["beach", "historic"],
    "travel_mode_preferences": ["flight"],
    "hotel_preferences": ["3-star", "pool"],
    "food_preferences": ["seafood", "local-street-food"]
  }'
```

### 5. Frontend Setup (Optional)
To run the React frontend locally:

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:5173` (or the port shown in the terminal).

---

## 🐳 Docker Deployment (Production-Ready)

To launch the complete infrastructure including PostgreSQL database, Redis caching cluster, and the FastAPI application in Docker:

### Prerequisites
- Docker and Docker Compose installed on your system
- `.env` file configured with required API keys (optional for mock mode)

### Steps
```bash
# Clone and navigate to project
git clone https://github.com/your-username/JatayuvAI.git
cd JatayuvAI

# Build and run all containers
docker-compose up --build
```

### Access the Application
- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **PostgreSQL Database**: `localhost:5432` (credentials in `.env`)
- **Redis Cache**: `localhost:6379`

### Stop the Containers
```bash
# Stop running containers
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

---

## 📡 API Spec & Execution Payloads

### 1. Structured Plan API (`POST /api/v1/plan`)
Ideal for forms and structured selector interfaces on the frontend.

**Sample Request**:
```json
{
  "source_location": "Hyderabad",
  "destination": "Goa",
  "number_of_days": 5,
  "number_of_travelers": 2,
  "budget": 50000.0,
  "travel_preferences": ["beach", "historic"],
  "travel_mode_preferences": ["flight"],
  "hotel_preferences": ["3-star", "pool"],
  "food_preferences": ["seafood", "local-street-food"]
}
```

**Sample Output Structure**:
```json
{
  "trip_summary": {
    "source": "Hyderabad",
    "destination": "Goa",
    "days": 5,
    "travelers": 2,
    "total_budget": 50000.0,
    "currency": "INR"
  },
  "budget_breakdown": {
    "travel_allocation": 11000.0,
    "stay_allocation": 17500.0,
    "food_allocation": 10000.0,
    "activities_allocation": 6500.0,
    "buffer_allocation": 5000.0
  },
  "outbound_transport": [
    {
      "mode": "flight",
      "carrier": "IndiGo Airlines",
      "duration": "1h 20m",
      "estimated_fare": 9000.0,
      "reason": "Highly recommended to minimize travel time and reach refreshed."
    }
  ],
  "stay_optimization": {
    "should_shift_hotels": true,
    "stay_zones": [
      {
        "days": [1, 2],
        "zone_name": "Primary Stay Zone (North/Upper Core)",
        "reason": "Stay positioned near North/Upper attractions (Days [1, 2]) to reduce commute times."
      },
      {
        "days": [3, 4, 5],
        "zone_name": "Secondary Stay Zone (South/Lower Core)",
        "reason": "Hotel shift scheduled here to be closer to South/Lower sights, reducing total travel fatigue."
      }
    ],
    "hotel_recommendations": [
      {
        "name": "Lemon Tree Amarante Beach Resort",
        "zone": "Primary Stay Zone (North/Upper Core)",
        "rating": 4.3,
        "estimated_price_per_night": 5500.0,
        "description": "Premium 4-star resort with colonial styling, a pool, and beach proximity."
      },
      {
        "name": "Taj Exotica Resort & Spa",
        "zone": "Secondary Stay Zone (South/Lower Core)",
        "rating": 4.8,
        "estimated_price_per_night": 12000.0,
        "description": "Luxury 5-star Mediterranean-style resort overlooking the Arabian Sea."
      }
    ]
  },
  "daily_itinerary": [
    {
      "day": 1,
      "title": "Arrival & Scenic Settling In",
      "stay_zone": "Primary Stay Zone (North/Upper Core)",
      "route": [
        {
          "sequence": 1,
          "place_name": "Calangute Beach",
          "type": "attraction",
          "lat": 15.5441,
          "lng": 73.755,
          "visit_duration": "1 hour",
          "description": "Famous bustling beach with water sports and shacks."
        }
      ],
      "food_recommendations": [
        {
          "spot_name": "Souza Lobo",
          "dish": "Goan Fish Curry & Rice",
          "type": "restaurant",
          "description": "Legendary beach-side shack serving authentic Goan seafood since 1932."
        }
      ]
    }
  ],
  "travel_tips": {
    "weather_advisory": "Tropical coastal weather. Expect high humidity with pleasant evening sea breezes. Carrying light cotton clothes, sunscreen, sunglasses, and a hat is highly recommended.",
    "general_tips": [
      "Rent a local vehicle (scooter/car) at your destination to save up to 60% on daily local transit costs.",
      "Always carry a small amount of physical currency as remote shacks/stalls might experience weak network reception."
    ]
  },
  "return_transport": [
    {
      "mode": "flight",
      "carrier": "Air India",
      "duration": "1h 20m",
      "estimated_fare": 9000.0,
      "reason": "Return journey flight transit booking, maximizing last-day activities."
    }
  ]
}
```

### 2. Conversational Plan API (`POST /api/v1/plan/text`)
Ideal for simple chatbot interfaces or conversational input bars.

**Sample Request**:
```json
{
  "query": "Hyderabad to Goa for 5 days with 2 travelers and budget 50000 INR. I like historic sights and beaches."
}
```
*(Yields the same structured, frontend-ready JSON output as above).*

---

## 🗺️ Multi-Paradigm Intelligent Travel Planning (Roadmap)

To elevate JatayuvAI to an industry-leading level, the travel planning engine supports specialized query routing and mathematical constraint adjustments tailored to 5 distinct destination paradigms:

```mermaid
graph TD
    A[User Request] --> B{Destination Paradigm Classifier}
    B -->|Pilgrimage| C[Famous Temples & Shrines Search]
    B -->|Wilderness/Safari| D[Safari Gates & Viewpoints Search]
    B -->|High-Altitude/Mountain| E[Mountain Passes & Valley Viewpoints Search]
    B -->|Island Hopping/Coastal| F[Water Sports & Boat Charters Search]
    B -->|Theme Parks| G[Theme Park & Attraction Hubs Search]
    B -->|Culinary/Vineyards| H[Wineries & Vineyard Tastings Search]
```

### 1. Wilderness, Safaris, & National Parks (e.g. Jim Corbett, Yellowstone)
* **API Search Gap**: General searches miss safari entry gates and zones. The query resolves to:
  `safari gates, national park zones, wildlife sanctuaries, viewpoints in {destination}`
* **Itinerary Logic**: Converts activities into strict **half-day blocks** (Morning/Afternoon slots) instead of short museum visits.

### 2. High-Altitude & Remote Mountain Regions (e.g. Leh Ladakh, Swiss Alps)
* **API Search Gap**: Focuses on major passes, valley viewpoints, and base camps. The query resolves to:
  `mountain passes, viewpoints, glaciers, lakes, base camps in {destination}`
* **Itinerary Logic**: Reduces average driving speeds to account for altitude/winding terrain (calculates higher travel times) and enforces a "Rest & Acclimatization" Day 1 if elevation > 3,000m.

### 3. Island Hopping & Coastal Resorts (e.g. Maldives, Andaman Islands)
* **API Search Gap**: Prioritizes water sports centers, ferry docks, and private beaches. The query resolves to:
  `scuba diving centers, boat tours, beaches, water sports in {destination}`
* **Itinerary Logic**: Replaces road transit calculations with boat/ferry times, capping daily density at 2 major spots for a relaxed coastal pace.

### 4. Full-Day Theme Park Hubs (e.g. Orlando, Sentosa)
* **API Search Gap**: Targets major theme parks and amusement complexes. The query resolves to:
  `theme parks, amusement parks, major entertainment zones in {destination}`
* **Itinerary Logic**: Allocates a minimum of 8-10 hours to a park, consuming the entire day's itinerary, and maps food recommendations to in-park or adjacent zones.

### 5. Wine Regions & Culinary Hubs (e.g. Napa Valley, Tuscany, Nashik)
* **API Search Gap**: Surfaces vineyards, wine cellars, and tastings. The query resolves to:
  `wineries, vineyards, wine tasting cellars, gourmet dining in {destination}`
* **Itinerary Logic**: Incorporates extended rest buffers and recommends private tour drivers over self-driving.

