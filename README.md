# 🚌 Sikka Routing API

A production-ready AI microservice for intelligent public transportation routing in Egypt. Built with **FastAPI** and **NetworkX**, it provides optimal route recommendations based on user preferences using a custom weighted scoring algorithm.

##  Key Features

-  **AI-Powered Routing** — Uses `nx.all_simple_paths` with cutoff depth and custom weighted scoring
-  **Multi-Objective Optimization** — Supports "cheapest", "fastest", and "balanced" routing preferences
-  **Bidirectional Routing** — Every edge is added in both directions automatically (no data duplication)
-  **In-Memory Graph** — Engine loads once at startup for sub-millisecond path queries
-  **Strict Type Validation** — Pydantic v2 models for request/response schemas
-  **Auto-Generated Docs** — Interactive Swagger UI at `/docs`

##  Project Structure

```
sikka_routing_api/
├── data/
│   └── sikka_final_routing_data.csv
├── src/
│   ├── __init__.py
│   ├── config.py          # Constants, weights, file paths
│   ├── schemas.py         # Pydantic request/response models
│   ├── engine.py          # NetworkX DiGraph core logic & scoring
│   └── main.py            # FastAPI app, endpoints, lifespan
├── requirements.txt
└── README.md
```

##  Installation & Setup

### Prerequisites

- Python 3.9+
- pip

### Step 1: Clone & Navigate

```bash
git clone <repository-url>
cd sikka_routing_api
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Server

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.  
Interactive docs at `http://localhost:8000/docs`.

## 📡 API Endpoints

### `POST /api/v1/routes/find`

Find the top 3 best routes between two stations.

**Request Body:**

```json
{
  "source_id": 1,
  "dest_id": 20,
  "preference": "balanced"
}
```

**Response:**

```json
{
  "source_id": 1,
  "dest_id": 20,
  "preference": "balanced",
  "routes": [
    {
      "rank": 1,
      "total_price": 130.0,
      "total_time_min": 145,
      "total_distance_km": 184.89,
      "transfers": 0,
      "score": 157.5,
      "stations_sequence": ["عبود", "دمياط"],
      "details": [
        {
          "from_station": "عبود",
          "to_station": "دمياط",
          "price": 130.0,
          "time_mins": 145,
          "distance_km": 184.89
        }
      ]
    }
  ]
}
```

### `GET /api/v1/stations`

List all station IDs and names.

### `GET /api/v1/stations/{station_id}`

Get details about a specific station.

### `GET /health`

Health check endpoint.

## 🧠 Scoring Algorithm

```
Score = (w_price × Total_Price) + (w_time × Total_Time) + (Transfer_Penalty × Transfers)
```

| Preference | `w_price` | `w_time` |
|---|---|---|
| cheapest   | 0.7 | 0.3 |
| fastest    | 0.3 | 0.7 |
| balanced   | 0.5 | 0.5 |

**Transfer Penalty** = 10.0 per transfer  
**Cutoff Depth** = 3 (max edges per path)

## ⚙️ Configuration

All tunable parameters live in `src/config.py`:

- `CUTOFF_DEPTH` — Maximum edges in a path
- `TRANSFER_PENALTY_WEIGHT` — Penalty per transfer
- `WEIGHT_PROFILES` — Scoring weight dictionaries
- `DATASET_PATH` — Path to the CSV dataset

## 📄 License

MIT License.
