import math
import random
from collections import Counter


WAREHOUSES_BASE = [
    {"name": "Mumbai", "lat": 19.07, "lng": 72.87, "stock": 340, "region": "West"},
    {"name": "Delhi", "lat": 28.61, "lng": 77.20, "stock": 280, "region": "North"},
    {"name": "Bengaluru", "lat": 12.97, "lng": 77.59, "stock": 410, "region": "South"},
    {"name": "Kolkata", "lat": 22.57, "lng": 88.36, "stock": 150, "region": "East"},
    {"name": "Hyderabad", "lat": 17.38, "lng": 78.48, "stock": 90, "region": "South"},
]


CUSTOMER_CITIES = [
    {"name": "Mumbai", "lat": 19.07, "lng": 72.87, "weight": 25, "region": "West"},
    {"name": "Delhi", "lat": 28.61, "lng": 77.20, "weight": 25, "region": "North"},
    {"name": "Bengaluru", "lat": 12.97, "lng": 77.59, "weight": 15, "region": "South"},
    {"name": "Chennai", "lat": 13.08, "lng": 80.27, "weight": 8, "region": "South"},
    {"name": "Pune", "lat": 18.52, "lng": 73.86, "weight": 8, "region": "West"},
    {"name": "Hyderabad", "lat": 17.38, "lng": 78.48, "weight": 7, "region": "South"},
    {"name": "Kolkata", "lat": 22.57, "lng": 88.36, "weight": 5, "region": "East"},
    {"name": "Jaipur", "lat": 26.91, "lng": 75.79, "weight": 4, "region": "North"},
    {"name": "Ahmedabad", "lat": 23.02, "lng": 72.57, "weight": 4, "region": "West"},
    {"name": "Lucknow", "lat": 26.85, "lng": 80.95, "weight": 4, "region": "North"},
]


def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius * c


def build_warehouses(stock_override=None):
    stock_override = stock_override or {}
    warehouses = []
    for wh in WAREHOUSES_BASE:
        updated = dict(wh)
        if updated["name"] in stock_override:
            updated["stock"] = stock_override[updated["name"]]
        warehouses.append(updated)
    return warehouses


def simulate_scenario(label, stock_override=None, seed=0):
    random.seed(seed)
    warehouses = build_warehouses(stock_override=stock_override)

    city_names = [city["name"] for city in CUSTOMER_CITIES]
    city_weights = [city["weight"] for city in CUSTOMER_CITIES]
    city_lookup = {city["name"]: city for city in CUSTOMER_CITIES}

    total_orders = 300
    same_day_count = 0
    rerouted_count = 0
    total_distance = 0.0
    fulfilled_per_wh = Counter()
    rerouted_pairs = Counter()
    first_stockout = None

    sampled_cities = random.choices(city_names, weights=city_weights, k=total_orders)

    for order_idx, city_name in enumerate(sampled_cities, start=1):
        city = city_lookup[city_name]
        active_wh = [wh for wh in warehouses if wh["stock"] > 0]
        if not active_wh:
            break

        distance_by_wh = {}
        for wh in active_wh:
            distance_by_wh[wh["name"]] = haversine_km(
                city["lat"], city["lng"], wh["lat"], wh["lng"]
            )

        max_distance = max(distance_by_wh.values()) if distance_by_wh else 0.0
        max_stock = max(wh["stock"] for wh in active_wh) if active_wh else 1

        closest_wh_name = min(distance_by_wh, key=distance_by_wh.get)

        best_wh = None
        best_score = -1.0
        for wh in active_wh:
            d = distance_by_wh[wh["name"]]
            if max_distance > 0:
                distance_score = 1.0 - (d / max_distance)
            else:
                distance_score = 1.0

            sla_score = 1.0 if wh["region"] == city["region"] else 0.0
            stock_score = wh["stock"] / max_stock if max_stock > 0 else 0.0
            score = (0.5 * distance_score) + (0.3 * sla_score) + (0.2 * stock_score)

            if score > best_score:
                best_score = score
                best_wh = wh

        assigned_name = best_wh["name"]
        assigned_distance = distance_by_wh[assigned_name]

        if best_wh["region"] == city["region"]:
            same_day_count += 1

        if assigned_name != closest_wh_name:
            rerouted_count += 1
            rerouted_pairs[(city_name, assigned_name)] += 1

        total_distance += assigned_distance
        fulfilled_per_wh[assigned_name] += 1

        best_wh["stock"] -= 1
        if best_wh["stock"] == 0 and first_stockout is None:
            first_stockout = (assigned_name, order_idx)

    fulfilled_orders = sum(fulfilled_per_wh.values())
    sla_pct = (same_day_count / fulfilled_orders * 100) if fulfilled_orders else 0.0
    reroute_pct = (rerouted_count / fulfilled_orders * 100) if fulfilled_orders else 0.0
    avg_distance = (total_distance / fulfilled_orders) if fulfilled_orders else 0.0

    print(f"=== {label} ===")
    print(f"Total orders: {fulfilled_orders}")
    print(f"Same-day SLA: {sla_pct:.2f}%")
    print(f"Rerouted: {reroute_pct:.2f}%")
    print(f"Average distance: {avg_distance:.2f} km")
    print("Orders fulfilled per warehouse:")
    for wh in warehouses:
        print(f"  - {wh['name']}: {fulfilled_per_wh[wh['name']]}")

    if first_stockout is None:
        print("First stock-out: None (no warehouse exhausted stock)")
    else:
        print(
            f"First stock-out: {first_stockout[0]} at order {first_stockout[1]}"
        )

    print("Top 3 rerouted city -> warehouse pairs:")
    top3 = rerouted_pairs.most_common(3)
    if not top3:
        print("  - None")
    else:
        for (city_name, wh_name), count in top3:
            print(f"  - {city_name} -> {wh_name}: {count}")
    print()


def main():
    simulate_scenario("Scenario A (All warehouses active)", stock_override={}, seed=101)
    simulate_scenario(
        "Scenario B (Hyderabad starts with 0 stock)",
        stock_override={"Hyderabad": 0},
        seed=202,
    )
    simulate_scenario(
        "Scenario C (Hyderabad + Kolkata start with 0 stock)",
        stock_override={"Hyderabad": 0, "Kolkata": 0},
        seed=303,
    )


if __name__ == "__main__":
    main()
