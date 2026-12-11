
"""
Kenya Retail Establishment Sampling Frame
World Bank Enterprise Surveys

Data source:
    OpenStreetMap via Geofabrik or Overpass API.

Outputs:
    - kenya_retail.csv
    - kenya_retail.xlsx
    - kenya_retail_map.html
    - kenya_retail_map.png
    - coverage.json
"""

# ============================================================
# 1. IMPORTS
# ============================================================

import argparse
import collections
import csv
import datetime
import json
import math
import pathlib
import re
import urllib.parse
import urllib.request

import folium
import osmium
import xlsxwriter

from folium.plugins import FastMarkerCluster


# ============================================================
# 2. CONFIGURATION
# ============================================================

PBF_URL = (
    "https://download.geofabrik.de/africa/"
    "kenya-latest.osm.pbf"
)

OVERPASS_SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

EXCLUDED_CATEGORIES = {
    "no",
    "vacant",
    "closed",
    "disused",
    "abandoned",
    "outpost",
    "wholesale",
    "repair",
    "car_repair",
    "motorcycle_repair",
    "computer_repair",
    "electronics_repair",
    "shoe_repair",
    "tailor",
    "laundry",
    "dry_cleaning",
    "hairdresser",
    "beauty",
    "massage",
    "tattoo",
    "travel_agency",
    "funeral_directors",
    "estate_agent",
    "money_lender",
    "insurance",
    "storage_rental",
    "rental",
    "yes",
}

RETAIL_AMENITIES = {
    "pharmacy",
    "fuel",
    "marketplace",
}

FIELDS = [
    "establishment_name",
    "address",
    "phone",
    "email",
    "website",
    "latitude",
    "longitude",
    "retail_category",
    "source",
    "source_id",
    "source_url",
    "retrieved_utc",
    "coordinate_method",
    "name_status",
    "eligibility_status",
    "brand",
    "opening_hours",
]

RETRIEVED_UTC = datetime.datetime.now(
    datetime.timezone.utc
).isoformat()

ROWS = []


# ============================================================
# 3. DATA EXTRACTION AND STANDARDIZATION
# ============================================================

def add_establishment(
    tags,
    object_type,
    object_id,
    latitude,
    longitude,
    coordinate_method,
):
    """Extract and standardize a candidate retail establishment."""

    shop = tags.get("shop", "")
    amenity = tags.get("amenity", "")

    # Check whether the object represents a retail activity.
    if not shop and amenity not in RETAIL_AMENITIES:
        return

    # Exclude non-retail and inactive establishments.
    if shop in EXCLUDED_CATEGORIES:
        return

    inactive = any(
        tags.get(key) in ("yes", "true")
        for key in ("disused", "abandoned", "closed")
    )

    if inactive:
        return

    # Validate geographic coordinates.
    if not math.isfinite(latitude):
        return

    if not math.isfinite(longitude):
        return

    if not (
        -5.1 <= latitude <= 5.3
        and 33.8 <= longitude <= 42
    ):
        return

    # Extract establishment name.
    name = (
        tags.get("name")
        or tags.get("name:en")
        or tags.get("brand")
        or ""
    )

    # Construct the address from available OSM tags.
    street = " ".join(
        filter(
            None,
            [
                tags.get("addr:housenumber"),
                tags.get("addr:street"),
            ],
        )
    )

    address_components = [
        tags.get("addr:full"),
        street,
        tags.get("addr:place"),
        tags.get("addr:suburb"),
        tags.get("addr:city"),
        tags.get("addr:town"),
        tags.get("addr:county"),
        tags.get("addr:postcode"),
    ]

    address = ", ".join(
        dict.fromkeys(
            filter(None, address_components)
        )
    )

    # Extract contact information from alternative OSM tags.
    def contact_value(key):
        return (
            tags.get(f"contact:{key}")
            or tags.get(key)
            or ""
        )

    category = shop or amenity

    # Flag establishments requiring additional verification.
    if category == "marketplace":
        eligibility_status = (
            "review: market may contain multiple vendors"
        )

    elif category in {
        "fuel",
        "pharmacy",
        "car",
        "motorcycle",
        "kiosk",
    }:
        eligibility_status = "review: mixed retail/service"

    else:
        eligibility_status = (
            "candidate; activity and survey eligibility unverified"
        )

    # Construct standardized establishment record.
    record = {
        "establishment_name": name,
        "address": address,
        "phone": contact_value("phone"),
        "email": contact_value("email"),
        "website": (
            contact_value("website")
            or tags.get("url", "")
        ),
        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),
        "retail_category": category,
        "source": "OpenStreetMap",
        "source_id": f"{object_type}/{object_id}",
        "source_url": (
            f"https://www.openstreetmap.org/"
            f"{object_type}/{object_id}"
        ),
        "retrieved_utc": RETRIEVED_UTC,
        "coordinate_method": coordinate_method,
        "name_status": "named" if name else "unnamed",
        "eligibility_status": eligibility_status,
        "brand": tags.get("brand", ""),
        "opening_hours": tags.get("opening_hours", ""),
    }

    ROWS.append(record)


# ============================================================
# 4. GEOfABRIK PBF PROCESSING
# ============================================================

class RetailHandler(osmium.SimpleHandler):
    """Extract retail establishments from an OSM PBF file."""

    def node(self, node):
        """Process individual mapped points."""

        if node.location.valid():
            add_establishment(
                tags=dict(node.tags),
                object_type="node",
                object_id=node.id,
                latitude=node.location.lat,
                longitude=node.location.lon,
                coordinate_method="mapped point",
            )

    def way(self, way):
        """Process retail establishments mapped as areas."""

        tags = dict(way.tags)

        if (
            "shop" not in tags
            and tags.get("amenity") not in RETAIL_AMENITIES
        ):
            return

        points = [
            (node.location.lat, node.location.lon)
            for node in way.nodes
            if node.location.valid()
        ]

        if not points:
            return

        # Remove duplicated closing vertex.
        if len(points) > 1 and points[0] == points[-1]:
            points = points[:-1]

        latitude = sum(
            point[0] for point in points
        ) / len(points)

        longitude = sum(
            point[1] for point in points
        ) / len(points)

        add_establishment(
            tags=tags,
            object_type="way",
            object_id=way.id,
            latitude=latitude,
            longitude=longitude,
            coordinate_method="mean of way vertices",
        )


def download_pbf(file_path):
    """Download the nationwide Kenya OSM extract."""

    file_path = pathlib.Path(file_path)

    if file_path.exists():
        print(f"Using existing file: {file_path}", flush=True)
        return file_path

    print("Downloading nationwide Kenya OSM data...", flush=True)

    temporary_path = pathlib.Path(
        str(file_path) + ".part"
    )

    urllib.request.urlretrieve(
        PBF_URL,
        str(temporary_path),
    )

    temporary_path.rename(file_path)

    return file_path


def collect_from_pbf(file_path):
    """Collect establishments from the nationwide OSM extract."""

    file_path = download_pbf(file_path)

    print("Extracting retail establishments...", flush=True)

    handler = RetailHandler()

    handler.apply_file(
        str(file_path),
        locations=True,
        idx="flex_mem",
    )


# ============================================================
# 5. OVERPASS API COLLECTION
# ============================================================

def collect_from_overpass():
    """Retrieve retail establishments through Overpass API."""

    query = """
        [out:json][timeout:150];

        area["ISO3166-1"="KE"][admin_level=2]->.a;

        (
            nwr["shop"](area.a);
            nwr["amenity"~"^(pharmacy|fuel|marketplace)$"](area.a);
        );

        out center;
    """

    for server in OVERPASS_SERVERS:

        try:
            print(f"Connecting to {server}", flush=True)

            request = urllib.request.Request(
                server,
                data=urllib.parse.urlencode(
                    {"data": query}
                ).encode(),
                headers={
                    "User-Agent": (
                        "WBES-retail-frame-research/1.0"
                    )
                },
            )

            with urllib.request.urlopen(
                request,
                timeout=180,
            ) as response:

                data = json.load(response)

            if data.get("remark"):
                raise RuntimeError(data["remark"])

            for element in data["elements"]:

                object_type = element["type"]

                if object_type == "node":
                    position = element
                    coordinate_method = "mapped point"

                else:
                    position = element.get("center", {})
                    coordinate_method = (
                        "Overpass bounding-box center"
                    )

                if (
                    "lat" not in position
                    or "lon" not in position
                ):
                    continue

                add_establishment(
                    tags=element.get("tags", {}),
                    object_type=object_type,
                    object_id=element["id"],
                    latitude=position["lat"],
                    longitude=position["lon"],
                    coordinate_method=coordinate_method,
                )

            print(
                f"Collected {len(ROWS):,} records",
                flush=True,
            )

            return

        except Exception as error:
            print(
                f"Overpass error: {server}: {error}",
                flush=True,
            )

    raise RuntimeError(
        "Overpass failed. Use nationwide PBF mode instead."
    )


# ============================================================
# 6. DEDUPLICATION
# ============================================================

def normalize_name(name):
    """Normalize establishment names for record matching."""

    return re.sub(
        r"[^\w]+",
        "",
        name.casefold(),
    )


def calculate_distance(first, second):
    """Approximate short-distance separation in meters."""

    latitude_difference = (
        first["latitude"] - second["latitude"]
    ) * 111320

    longitude_difference = (
        first["longitude"] - second["longitude"]
    ) * 111320 * math.cos(
        math.radians(first["latitude"])
    )

    return math.hypot(
        latitude_difference,
        longitude_difference,
    )


def deduplicate(records):
    """
    Remove exact source duplicates and potential spatial duplicates.

    Spatial matching requires:
        - Same normalized establishment name.
        - Same retail category.
        - Different OSM object types.
        - Distance of no more than 20 meters.
    """

    grid = collections.defaultdict(list)

    result = []
    seen = set()
    removed = 0

    contact_fields = [
        "phone",
        "email",
        "website",
        "address",
    ]

    # Prioritize records containing more contact information.
    sorted_records = sorted(
        records,
        key=lambda record: -sum(
            bool(record[field])
            for field in contact_fields
        ),
    )

    for record in sorted_records:

        source_id = record["source_id"]

        if source_id in seen:
            removed += 1
            continue

        seen.add(source_id)

        name = normalize_name(
            record["establishment_name"]
        )

        category = record["retail_category"]

        latitude = record["latitude"]
        longitude = record["longitude"]

        grid_latitude = math.floor(latitude / 0.0002)
        grid_longitude = math.floor(longitude / 0.0002)

        duplicate = None

        if name:

            for i in range(
                grid_latitude - 1,
                grid_latitude + 2,
            ):

                for j in range(
                    grid_longitude - 1,
                    grid_longitude + 2,
                ):

                    candidates = grid[name, category, i, j]

                    for candidate in candidates:

                        different_object_types = (
                            candidate["source_id"].split("/")[0]
                            != source_id.split("/")[0]
                        )

                        if (
                            different_object_types
                            and calculate_distance(
                                record,
                                candidate,
                            ) <= 20
                        ):
                            duplicate = candidate
                            break

                    if duplicate:
                        break

                if duplicate:
                    break

            if duplicate:

                # Retain additional information from the duplicate.
                for field in contact_fields + ["opening_hours"]:

                    if not duplicate[field]:
                        duplicate[field] = record[field]

                duplicate["source_url"] += (
                    "; " + record["source_url"]
                )

                removed += 1
                continue

            grid[
                name,
                category,
                grid_latitude,
                grid_longitude,
            ].append(record)

        result.append(record)

    return result, removed


# ============================================================
# 7. DATA QUALITY AND COVERAGE
# ============================================================

def calculate_coverage(records, raw_count, removed):
    """Calculate dataset coverage and completeness metrics."""

    metrics = {
        "Raw records": raw_count,
        "Duplicates merged": removed,
        "Final rows": len(records),
    }

    for field in [
        "establishment_name",
        "address",
        "phone",
        "email",
        "website",
    ]:

        metrics[f"Nonblank {field}"] = sum(
            bool(record[field])
            for record in records
        )

    return metrics


# ============================================================
# 8. CSV EXPORT
# ============================================================

def export_csv(records):
    """Export the sampling frame to CSV."""

    output_path = "kenya_retail.csv"

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"Created: {output_path}", flush=True)


# ============================================================
# 9. EXCEL EXPORT
# ============================================================

def export_excel(records, metrics):
    """Export the sampling frame and coverage statistics."""

    output_path = "kenya_retail.xlsx"

    workbook = xlsxwriter.Workbook(
        output_path,
        {
            "strings_to_formulas": False,
            "strings_to_urls": False,
        },
    )

    header_format = workbook.add_format(
        {
            "bold": True,
            "bg_color": "#17365D",
            "font_color": "white",
            "text_wrap": True,
        }
    )

    # --------------------------------------------------------
    # Worksheet 1: Retail sampling frame
    # --------------------------------------------------------

    worksheet = workbook.add_worksheet("Retail frame")

    worksheet.write_row(
        0,
        0,
        FIELDS,
        header_format,
    )

    worksheet.set_row(0, 30)
    worksheet.freeze_panes(1, 1)

    worksheet.autofilter(
        0,
        0,
        len(records),
        len(FIELDS) - 1,
    )

    for index, field in enumerate(FIELDS):

        if field in {
            "address",
            "website",
            "source_url",
        }:
            width = 42

        elif field in {
            "establishment_name",
            "eligibility_status",
            "retrieved_utc",
        }:
            width = 28

        else:
            width = 18

        worksheet.set_column(
            index,
            index,
            width,
        )

    for index, record in enumerate(records, start=1):

        worksheet.write_row(
            index,
            0,
            [record[field] for field in FIELDS],
        )

    # --------------------------------------------------------
    # Worksheet 2: Data quality and coverage
    # --------------------------------------------------------

    coverage_sheet = workbook.add_worksheet("Coverage")

    coverage_sheet.write_row(
        0,
        0,
        ["Metric", "Count"],
        header_format,
    )

    coverage_sheet.set_column("A:A", 38)
    coverage_sheet.set_column("B:B", 20)

    for index, (metric, value) in enumerate(
        metrics.items(),
        start=1,
    ):

        coverage_sheet.write_row(
            index,
            0,
            [metric, value],
        )

    category_counts = collections.Counter(
        record["retail_category"]
        for record in records
    )

    for index, (category, count) in enumerate(
        category_counts.most_common(),
        start=len(metrics) + 2,
    ):

        coverage_sheet.write_row(
            index,
            0,
            [category, count],
        )

    workbook.close()

    print(f"Created: {output_path}", flush=True)


# ============================================================
# 10. INTERACTIVE MAP
# ============================================================

def export_interactive_map(records):
    """Create an interactive HTML map of retail establishments."""

    output_path = "kenya_retail_map.html"

    retail_map = folium.Map(
        location=[0.1, 37.9],
        zoom_start=6,
        tiles="OpenStreetMap",
    )

    coordinates = [
        [
            record["latitude"],
            record["longitude"],
        ]
        for record in records
    ]

    FastMarkerCluster(
        coordinates,
        name="Retail establishments",
    ).add_to(retail_map)

    folium.LayerControl().add_to(retail_map)

    retail_map.save(output_path)

    print(f"Created: {output_path}", flush=True)


# ============================================================
# 11. STATIC MAP
# ============================================================

def export_static_map(records):
    """Create a static geographic distribution map."""

    import matplotlib

    matplotlib.use("Agg")

    import matplotlib.pyplot as plt

    output_path = "kenya_retail_map.png"

    latitudes = [
        record["latitude"]
        for record in records
    ]

    longitudes = [
        record["longitude"]
        for record in records
    ]

    figure, axis = plt.subplots(
        figsize=(8, 8)
    )

    axis.scatter(
        longitudes,
        latitudes,
        s=2,
        alpha=0.4,
    )

    axis.set(
        xlabel="Longitude (WGS84)",
        ylabel="Latitude (WGS84)",
        title=(
            f"Kenya | {len(records):,} "
            "mapped retail candidates"
        ),
    )

    axis.set_aspect("equal")
    axis.grid(alpha=0.2)

    figure.text(
        0.1,
        0.02,
        (
            "Source: © OpenStreetMap contributors, ODbL. "
            "Points are candidate establishments."
        ),
    )

    figure.savefig(
        output_path,
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(figure)

    print(f"Created: {output_path}", flush=True)


# ============================================================
# 12. METADATA EXPORT
# ============================================================

def export_metadata(metrics, collection_mode):
    """Export machine-readable collection metadata."""

    metadata = {
        "retrieved_utc": RETRIEVED_UTC,
        "mode": collection_mode,
        "metrics": metrics,
    }

    with open(
        "coverage.json",
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            metadata,
            file,
            indent=2,
        )

    print("Created: coverage.json", flush=True)


# ============================================================
# 13. MAIN EXECUTION PIPELINE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Build a retail establishment sampling frame "
            "for Kenya using OpenStreetMap data."
        )
    )

    parser.add_argument(
        "--pbf",
        default="kenya-latest.osm.pbf",
        help="Path to the Kenya OSM PBF file.",
    )

    parser.add_argument(
        "--overpass",
        action="store_true",
        help="Use Overpass API instead of a PBF file.",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("KENYA RETAIL ESTABLISHMENT SAMPLING FRAME")
    print("=" * 60)

    # Step 1: Collect source data.
    if args.overpass:

        collection_mode = "Overpass"
        collect_from_overpass()

    else:

        collection_mode = "Geofabrik PBF"
        collect_from_pbf(args.pbf)

    # Step 2: Deduplicate collected establishments.
    raw_count = len(ROWS)

    print(
        f"Raw records: {raw_count:,}",
        flush=True,
    )

    records, removed = deduplicate(ROWS)

    if not records:
        raise RuntimeError(
            "No establishments retrieved."
        )

    print(
        f"Duplicates removed: {removed:,}",
        flush=True,
    )

    print(
        f"Final establishments: {len(records):,}",
        flush=True,
    )

    # Step 3: Calculate data completeness.
    metrics = calculate_coverage(
        records,
        raw_count,
        removed,
    )

    # Step 4: Export structured data.
    export_csv(records)
    export_excel(records, metrics)

    # Step 5: Generate geographic visualizations.
    export_interactive_map(records)
    export_static_map(records)

    # Step 6: Save collection metadata.
    export_metadata(metrics, collection_mode)

    # Step 7: Print final summary.
    print("\n" + "=" * 60)
    print("COLLECTION SUMMARY")
    print("=" * 60)

    for metric, value in metrics.items():
        print(f"{metric:<35} {value:>12,}")

    print("\nProcessing completed successfully.")


if __name__ == "__main__":
    main()
