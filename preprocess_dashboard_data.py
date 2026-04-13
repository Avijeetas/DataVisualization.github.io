import csv
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
GDP_CO2_CSV = ROOT / "gdp_co2_by_country.csv"
RENEWABLE_CSV = ROOT / "complete_renewable_energy_dataset.csv"
OUTPUT_JSON = ROOT / "preprocessed_dashboard_data.json"


def to_float(value, default=0.0):
    try:
        if value in (None, ""):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def load_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def summarize_gdp_co2(rows):
    by_year = defaultdict(list)
    latest_rows = []
    for row in rows:
        year = int(row["Year"])
        co2 = to_float(row["CO2"])
        gdp_per_capita = to_float(row["GDP Per Capita"])
        population = to_float(row["Population"])
        entry = {
            "country": row["Country Name"],
            "code": row["Country Code"],
            "year": year,
            "co2_mt": co2,
            "gdp_per_capita": gdp_per_capita,
            "population": population,
            "emissions_category": row["Emissions Category"],
            "per_capita_co2": (co2 * 1_000_000) / population if population else 0.0,
        }
        by_year[year].append(entry)
        if year == 2023:
            latest_rows.append(entry)
    top_2023 = sorted(latest_rows, key=lambda item: item["co2_mt"], reverse=True)[:15]
    return {
        "country_count": len({row["Country Name"] for row in rows}),
        "year_min": min(int(row["Year"]) for row in rows),
        "year_max": max(int(row["Year"]) for row in rows),
        "top_emitters_2023": top_2023,
        "records_by_year": {str(year): values for year, values in sorted(by_year.items())},
    }


def summarize_renewables(rows):
    by_energy_type = defaultdict(list)
    by_country = defaultdict(float)
    for row in rows:
        production = to_float(row["Production (GWh)"])
        by_energy_type[row["Energy Type"]].append(production)
        by_country[row["Country"]] += production
    avg_by_type = {
        energy_type: sum(values) / len(values)
        for energy_type, values in sorted(by_energy_type.items())
        if values
    }
    return {
        "country_count": len({row["Country"] for row in rows}),
        "year_min": min(int(row["Year"]) for row in rows),
        "year_max": max(int(row["Year"]) for row in rows),
        "energy_types": sorted(by_energy_type),
        "avg_production_by_type": avg_by_type,
        "country_totals": dict(sorted(by_country.items(), key=lambda item: item[1], reverse=True)),
    }


def main():
    gdp_rows = load_csv(GDP_CO2_CSV)
    renewable_rows = load_csv(RENEWABLE_CSV)
    payload = {
        "sources": [GDP_CO2_CSV.name, RENEWABLE_CSV.name],
        "gdp_co2_summary": summarize_gdp_co2(gdp_rows),
        "renewable_summary": summarize_renewables(renewable_rows),
    }
    OUTPUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {OUTPUT_JSON.name}")


if __name__ == "__main__":
    main()
