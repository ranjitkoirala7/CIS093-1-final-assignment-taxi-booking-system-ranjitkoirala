"""Fare calculation for Sadanservice Taxi (all prices in Nepali Rupees, NPR)."""
import math

# ---- Change these numbers to adjust fares ----
BASE_FARE = 80        # NPR charged at the start of every ride
PER_KM = 40           # NPR per kilometre
MIN_FARE = 150        # no ride costs less than this
ROAD_FACTOR = 1.35    # straight-line distance -> approximate road distance

# Popular pickup / drop-off points in the Kathmandu Valley (latitude, longitude)
LOCATIONS = {
    "Thamel": (27.7154, 85.3123),
    "New Road": (27.7028, 85.3123),
    "Maitighar": (27.6946, 85.3207),
    "Lazimpat": (27.7226, 85.3238),
    "Baneshwor": (27.6915, 85.3420),
    "Koteshwor": (27.6787, 85.3490),
    "Kalanki": (27.6932, 85.2810),
    "Balaju": (27.7340, 85.3050),
    "Swayambhunath": (27.7149, 85.2904),
    "Boudhanath": (27.7215, 85.3620),
    "Pashupatinath": (27.7109, 85.3486),
    "Tribhuvan Airport": (27.6966, 85.3591),
    "Budhanilkantha": (27.7783, 85.3626),
    "Patan Durbar Square": (27.6728, 85.3250),
    "Jawalakhel": (27.6704, 85.3140),
    "Bhaktapur Durbar Square": (27.6722, 85.4298),
}


def distance_km(a, b):
    lat1, lon1 = LOCATIONS[a]
    lat2, lon2 = LOCATIONS[b]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    km = 2 * 6371 * math.asin(math.sqrt(h)) * ROAD_FACTOR
    return max(round(km, 1), 1.0)


def calculate_fare(km):
    fare = max(BASE_FARE + PER_KM * km, MIN_FARE)
    return int(round(fare / 5) * 5)   # round to nearest NPR 5
