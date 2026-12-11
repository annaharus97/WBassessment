# Kenya Retail Establishment Sampling Frame

## 1. Objective

Construct a nationwide candidate sampling frame of retail establishments in Kenya using publicly available OpenStreetMap (OSM) data. The pipeline produces a structured spreadsheet, geographic visualizations and data-quality statistics.

The solution is independent of any particular IDE, operating system or commercial API.

## 2. Requirements

- Python 3.11 recommended (other Python versions may work with compatible dependency versions).
- Internet access for downloading source data; not required for extraction from an existing local PBF file.
- Sufficient disk space and memory to process the national OSM extract.

The Python dependencies are listed in `requirements.txt`:

```text
osmium
xlsxwriter
folium
matplotlib
```

## 3. Data sources

- **Geofabrik:** https://download.geofabrik.de/africa/kenya.html — national OSM extract in PBF format.
- **Overpass API:** https://overpass-api.de/api/interpreter — alternative direct retrieval of OSM features.
- **Original data:** https://www.openstreetmap.org/ — OpenStreetMap contributors, Open Database License (ODbL).

Both collection methods use the same underlying OSM source; they are not independent datasets.

## 4. How to run

Open a terminal in the project directory. No PyCharm-specific configuration is required.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python collect.py --overpass
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe collect.py --overpass
```

### Alternative: national extract

With the virtual environment active, run:

```bash
python collect.py
```

The script downloads the Kenya PBF extract automatically if it does not already exist. To process an existing local extract, run:

```bash
python collect.py --pbf path/to/kenya-latest.osm.pbf
```

On Windows, the virtual environment's Python executable can be used directly instead of activating it. No API key is required. Overpass requests are subject to public server availability and rate limits.

## 5. Processing methodology

1. **Collection:** retrieve OSM features with retail-related tags, including shops, pharmacies, fuel stations and marketplaces.
2. **Eligibility screening:** exclude selected inactive, non-retail and service-only categories; flag ambiguous activities for review.
3. **Standardization:** extract establishment names, addresses, contact details, coordinates, categories and source references. Preserve missing attributes rather than inventing them.
4. **Geographic validation:** screen coordinates against approximate Kenyan geographic bounds. Mapped points retain their coordinates; non-point features use approximate representative positions.
5. **Deduplication:** remove repeated source IDs and merge potential duplicates with matching normalized names and categories, different OSM object types and a separation of no more than 20 metres. Prefer records with more contact information and retain additional source URLs.
6. **Export:** generate CSV and Excel files, completeness statistics and interactive and static maps.

## 6. Output files

Outputs are saved in the current working directory.

| File | Description |
| --- | --- |
| `kenya_retail.xlsx` | Candidate establishment frame and coverage worksheet |
| `kenya_retail.csv` | Machine-readable establishment records |
| `kenya_retail_map.html` | Interactive clustered map (internet access needed for online map assets) |
| `kenya_retail_map.png` | Static geographic distribution plot |
| `coverage.json` | Collection mode, retrieval timestamp and completeness statistics |

## 7. Data structure

Each row represents one candidate retail establishment, subject to verification.

| Fields | Description |
| --- | --- |
| `establishment_name`, `brand` | Available establishment or brand name |
| `address` | Available address components |
| `phone`, `email`, `website` | Available public business contact information |
| `latitude`, `longitude` | Coordinates in WGS84 decimal degrees |
| `retail_category` | OSM retail or amenity category |
| `source`, `source_id`, `source_url` | Source and traceability |
| `retrieved_utc` | Retrieval timestamp in UTC |
| `coordinate_method` | Method used to obtain coordinates |
| `name_status`, `eligibility_status` | Verification and eligibility flags |
| `opening_hours` | Opening hours, where available |

## 8. Limitations and further development

OSM is a volunteered geographic information source and does not constitute a complete official business register. Coverage varies by location and business type; informal and rural retailers may be underrepresented. Contact information can be missing or outdated. The PBF processing mode extracts nodes and ways, while Overpass also requests relations. Geographic bounding-box screening is not an exact administrative boundary check. Approximate locations and automated duplicate matches require validation. A marketplace may contain multiple establishments and must not automatically be treated as a single eligible firm.

The resulting dataset is a candidate sampling frame, not a verified census or a statistically representative sample. Establishment activity, formal registration, employment size and other WBES eligibility requirements cannot generally be confirmed from OSM alone. Additional sources, such as business registers or Overture Maps, and field verification could improve coverage and accuracy.

## 9. Attribution

Data © OpenStreetMap contributors, available under the Open Database License: https://www.openstreetmap.org/copyright. See the applicable license requirements when redistributing the extracted database.
