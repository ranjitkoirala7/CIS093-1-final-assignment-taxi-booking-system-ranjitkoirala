"""VEHICLE TYPES FEATURE for Sadanservice Taxi.

Contains everything about vehicle types and prices:
  * VEHICLES / VEHICLE_TYPES / DEFAULT_VEHICLE - the four vehicle options
  * calculate_fare - fare in NPR for a distance and a vehicle type

Change the numbers in VEHICLES to change the fares:
    fare = max(base + per_km * km, min), rounded to the nearest NPR 5
"""

VEHICLES = {
    "Small car": {"seats": 3, "base": 70, "per_km": 32, "min": 130,
                  "desc": "Hatchback, cheapest ride"},
    "Sedan": {"seats": 4, "base": 90, "per_km": 40, "min": 160,
              "desc": "Comfortable everyday car"},
    "SUV": {"seats": 6, "base": 130, "per_km": 55, "min": 250,
            "desc": "Spacious, good for luggage"},
    "Van": {"seats": 10, "base": 180, "per_km": 70, "min": 350,
            "desc": "Best for groups and families"},
}
VEHICLE_TYPES = list(VEHICLES)
DEFAULT_VEHICLE = "Sedan"


def calculate_fare(km, vehicle=DEFAULT_VEHICLE):
    v = VEHICLES.get(vehicle, VEHICLES[DEFAULT_VEHICLE])
    fare = max(v["base"] + v["per_km"] * float(km), v["min"])
    return int(round(fare / 5) * 5)


# The pages import place names / distances from this module too, so they are
# re-exported here from the map feature (this keeps the other files simple).
from sadanservicemapfeature import LOCATIONS, distance_km   # noqa: E402,F401
