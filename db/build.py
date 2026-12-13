from pathlib import Path
import csv
import time

import duckdb
import requests


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "db" / "data"
DATABASE_PATH = ROOT / "db" / "database.duckdb"
CITIES_PATH = DATA_DIR / "cities.csv"
WEATHER_PATH = DATA_DIR / "daily_weather.csv"
WEATHER_CODES_PATH = DATA_DIR / "weather_codes.csv"

CITIES = [
    ("Seattle", "Washington"),
    ("Portland", "Oregon"),
    ("San Francisco", "California"),
    ("Los Angeles", "California"),
    ("San Diego", "California"),
    ("Las Vegas", "Nevada"),
    ("Salt Lake City", "Utah"),
    ("Boise", "Idaho"),
    ("Denver", "Colorado"),
    ("Phoenix", "Arizona"),
    ("Dallas", "Texas"),
    ("Austin", "Texas"),
    ("Minneapolis", "Minnesota"),
    ("Chicago", "Illinois"),
    ("Detroit", "Michigan"),
    ("Kansas City", "Missouri"),
    ("St. Louis", "Missouri"),
    ("Nashville", "Tennessee"),
    ("Atlanta", "Georgia"),
    ("New Orleans", "Louisiana"),
    ("Miami", "Florida"),
    ("Boston", "Massachusetts"),
    ("New York", "New York"),
    ("Burlington", "Vermont"),
    ("Anchorage", "Alaska"),
]


def get_cities():
    if CITIES_PATH.exists():
        with CITIES_PATH.open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    cities = []
    for city_id, (name, state) in enumerate(CITIES, start=1):
        response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": name, "count": 10, "countryCode": "US", "language": "en"},
            timeout=30,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        match = next((row for row in results if row.get("admin1") == state), None)
        if match is None:
            raise RuntimeError(f"Could not find latitude and longitude for {name}, {state}")

        cities.append({
            "city_id": city_id,
            "city_name": match["name"],
            "state": state,
            "latitude": match["latitude"],
            "longitude": match["longitude"],
        })

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with CITIES_PATH.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=cities[0].keys())
        writer.writeheader()
        writer.writerows(cities)

    return cities


def get_weather(cities):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "city_id", "date", "weather_code", "temperature_2m_min",
        "temperature_2m_max", "apparent_temperature_min",
        "apparent_temperature_max", "precipitation_sum", "snowfall_sum",
    ]

    completed_city_ids = set()
    row_count = 0
    if WEATHER_PATH.exists():
        with WEATHER_PATH.open(newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                completed_city_ids.add(int(row["city_id"]))
                row_count += 1

    mode = "a" if WEATHER_PATH.exists() else "w"
    with WEATHER_PATH.open(mode, newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if mode == "w":
            writer.writeheader()

        for city in cities:
            city_id = int(city["city_id"])
            if city_id in completed_city_ids:
                continue

            response = None
            for attempt in range(5):
                response = requests.get(
                    "https://archive-api.open-meteo.com/v1/archive",
                    params={
                        "latitude": city["latitude"],
                        "longitude": city["longitude"],
                        "start_date": "2016-01-01",
                        "end_date": "2025-12-31",
                        "daily": "weather_code,temperature_2m_min,temperature_2m_max,apparent_temperature_min,apparent_temperature_max,precipitation_sum,snowfall_sum",
                        "timezone": "GMT",
                        # asks the API to convert temperatures to Fahrenheit before sending them back
                        "temperature_unit": "fahrenheit",
                    },
                    timeout=60,
                )
                if response.status_code != 429:
                    break
                time.sleep(10 * (attempt + 1))

            response.raise_for_status()
            daily = response.json().get("daily")
            if daily is None:
                raise RuntimeError(f"Weather API returned no data for {city['city_name']}")

            dates = daily["time"]
            city_row_count = 0
            for index, date in enumerate(dates):
                writer.writerow({
                    "city_id": city_id,
                    "date": date,
                    "weather_code": daily["weather_code"][index],
                    "temperature_2m_min": daily["temperature_2m_min"][index],
                    "temperature_2m_max": daily["temperature_2m_max"][index],
                    "apparent_temperature_min": daily["apparent_temperature_min"][index],
                    "apparent_temperature_max": daily["apparent_temperature_max"][index],
                    "precipitation_sum": daily["precipitation_sum"][index],
                    "snowfall_sum": daily["snowfall_sum"][index],
                })
                row_count += 1
                city_row_count += 1

            print(f"Downloaded {city_row_count} rows for {city['city_name']}")
            time.sleep(2)

    return row_count


def build_database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cities = get_cities()
    weather_count = get_weather(cities)

    connection = duckdb.connect(str(DATABASE_PATH))
    connection.execute("DROP TABLE IF EXISTS Daily_Weather")
    connection.execute("DROP TABLE IF EXISTS Cities")
    connection.execute("DROP TABLE IF EXISTS Weather_Codes")

    connection.execute("""
        CREATE TABLE Cities (
            city_id INTEGER PRIMARY KEY,
            city_name VARCHAR,
            state VARCHAR,
            latitude DOUBLE,
            longitude DOUBLE
        )
    """)
    connection.execute("""
        CREATE TABLE Daily_Weather (
            city_id INTEGER,
            date DATE,
            weather_code INTEGER,
            temperature_2m_min DOUBLE,
            temperature_2m_max DOUBLE,
            apparent_temperature_min DOUBLE,
            apparent_temperature_max DOUBLE,
            precipitation_sum DOUBLE,
            snowfall_sum DOUBLE
        )
    """)
    connection.execute("""
        CREATE TABLE Weather_Codes (
            weather_code INTEGER PRIMARY KEY,
            description VARCHAR
        )
    """)

    connection.execute("INSERT INTO Cities SELECT * FROM read_csv_auto(?)", [str(CITIES_PATH)])
    connection.execute("INSERT INTO Daily_Weather SELECT * FROM read_csv_auto(?)", [str(WEATHER_PATH)])
    connection.execute("INSERT INTO Weather_Codes SELECT * FROM read_csv_auto(?)", [str(WEATHER_CODES_PATH)])

    city_row = connection.execute("SELECT count(*) FROM Cities").fetchone()
    weather_row = connection.execute("SELECT count(*) FROM Daily_Weather").fetchone()
    codes_row = connection.execute("SELECT count(*) FROM Weather_Codes").fetchone()
    city_count = city_row[0] if city_row is not None else 0
    weather_rows = weather_row[0] if weather_row is not None else 0
    codes_count = codes_row[0] if codes_row is not None else 0

    print(f"Cities loaded: {city_count}")
    print(f"Daily weather rows loaded: {weather_rows}")
    print(f"Weather codes loaded: {codes_count}")
    print(f"Database: {DATABASE_PATH}")

    connection.close()


if __name__ == "__main__":
    build_database()
