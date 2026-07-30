"""
Carbon Calculation Engine
Provides emission factors and calculates CO2 emissions for various activities.
All emission factors are in kg CO2 per unit.
"""

# ─── Emission Factors (kg CO₂ per unit) ─────────────────────────────────────────
# Sources: EPA, DEFRA 2024, IEA, and averaged global data.

EMISSION_FACTORS = {
    # ── Transport (kg CO₂ per km) ──
    'transport': {
        'car_petrol':    {'factor': 0.21,  'unit': 'km', 'label': 'Car (Petrol)'},
        'car_diesel':    {'factor': 0.17,  'unit': 'km', 'label': 'Car (Diesel)'},
        'car_electric':  {'factor': 0.05,  'unit': 'km', 'label': 'Car (Electric)'},
        'motorcycle':    {'factor': 0.10,  'unit': 'km', 'label': 'Motorcycle'},
        'bus':           {'factor': 0.089, 'unit': 'km', 'label': 'Bus'},
        'train':         {'factor': 0.041, 'unit': 'km', 'label': 'Train'},
        'metro':         {'factor': 0.033, 'unit': 'km', 'label': 'Metro/Subway'},
        'bicycle':       {'factor': 0.0,   'unit': 'km', 'label': 'Bicycle'},
        'walking':       {'factor': 0.0,   'unit': 'km', 'label': 'Walking'},
        'flight_short':  {'factor': 0.255, 'unit': 'km', 'label': 'Flight (Short-haul)'},
        'flight_long':   {'factor': 0.195, 'unit': 'km', 'label': 'Flight (Long-haul)'},
        'auto_rickshaw': {'factor': 0.08,  'unit': 'km', 'label': 'Auto Rickshaw'},
    },
    # ── Electricity (kg CO₂ per kWh) ──
    'electricity': {
        'grid_india':    {'factor': 0.82,  'unit': 'kWh', 'label': 'Grid Electricity (India)'},
        'grid_us':       {'factor': 0.42,  'unit': 'kWh', 'label': 'Grid Electricity (US)'},
        'grid_eu':       {'factor': 0.30,  'unit': 'kWh', 'label': 'Grid Electricity (EU)'},
        'grid_global':   {'factor': 0.475, 'unit': 'kWh', 'label': 'Grid Electricity (Global Avg)'},
        'solar':         {'factor': 0.05,  'unit': 'kWh', 'label': 'Solar Power'},
        'wind':          {'factor': 0.01,  'unit': 'kWh', 'label': 'Wind Power'},
    },
    # ── Food (kg CO₂ per kg of food) ──
    'food': {
        'beef':          {'factor': 27.0,  'unit': 'kg', 'label': 'Beef'},
        'lamb':          {'factor': 39.0,  'unit': 'kg', 'label': 'Lamb'},
        'pork':          {'factor': 12.0,  'unit': 'kg', 'label': 'Pork'},
        'chicken':       {'factor': 6.9,   'unit': 'kg', 'label': 'Chicken'},
        'fish':          {'factor': 6.1,   'unit': 'kg', 'label': 'Fish'},
        'eggs':          {'factor': 4.8,   'unit': 'kg', 'label': 'Eggs'},
        'dairy':         {'factor': 3.2,   'unit': 'kg', 'label': 'Dairy Products'},
        'rice':          {'factor': 2.7,   'unit': 'kg', 'label': 'Rice'},
        'vegetables':    {'factor': 2.0,   'unit': 'kg', 'label': 'Vegetables'},
        'fruits':        {'factor': 1.1,   'unit': 'kg', 'label': 'Fruits'},
        'lentils':       {'factor': 0.9,   'unit': 'kg', 'label': 'Lentils/Pulses'},
        'bread':         {'factor': 1.4,   'unit': 'kg', 'label': 'Bread/Grains'},
    },
    # ── Waste (kg CO₂ per kg of waste) ──
    'waste': {
        'general':       {'factor': 0.58,  'unit': 'kg', 'label': 'General Waste (Landfill)'},
        'recycled':      {'factor': 0.02,  'unit': 'kg', 'label': 'Recycled Waste'},
        'composted':     {'factor': 0.01,  'unit': 'kg', 'label': 'Composted Organic Waste'},
        'plastic':       {'factor': 6.0,   'unit': 'kg', 'label': 'Plastic Waste (Burned)'},
        'e_waste':       {'factor': 2.0,   'unit': 'kg', 'label': 'Electronic Waste'},
    },
    # ── Shopping (kg CO₂ per item/unit) ──
    'shopping': {
        'clothing':      {'factor': 10.0,  'unit': 'item', 'label': 'Clothing Item'},
        'electronics':   {'factor': 50.0,  'unit': 'item', 'label': 'Electronics Device'},
        'furniture':     {'factor': 30.0,  'unit': 'item', 'label': 'Furniture Piece'},
        'books':         {'factor': 1.1,   'unit': 'item', 'label': 'Book'},
        'online_order':  {'factor': 3.5,   'unit': 'item', 'label': 'Online Order (with shipping)'},
    },
}


def get_categories():
    """Return all emission categories (merging DB emission factors with hardcoded defaults)."""
    categories = set(EMISSION_FACTORS.keys())
    try:
        from models import EmissionFactor
        db_cats = db.session.query(EmissionFactor.category).filter_by(is_active=True).distinct().all()
        for cat in db_cats:
            categories.add(cat[0])
    except Exception:
        pass
    return list(categories)


def get_activity_types(category):
    """Return all activity types for a given category."""
    types = dict(EMISSION_FACTORS.get(category, {}))
    try:
        from models import EmissionFactor
        db_factors = EmissionFactor.query.filter_by(category=category, is_active=True).all()
        for ef in db_factors:
            types[ef.activity_type] = {
                'factor': ef.factor,
                'unit': ef.unit,
                'label': ef.label
            }
    except Exception:
        pass
    return types


def calculate_emission(category, activity_type, value):
    """
    Calculate CO₂ emission for a given activity using DB factor if present, else default dict.
    """
    if value < 0:
        raise ValueError("Value cannot be negative")

    factor_data = None

    # Try fetching from DB first
    try:
        from models import EmissionFactor
        ef_db = EmissionFactor.query.filter_by(
            category=category, activity_type=activity_type, is_active=True
        ).first()
        if ef_db:
            factor_data = {
                'factor': ef_db.factor,
                'unit': ef_db.unit,
                'label': ef_db.label,
            }
    except Exception:
        pass

    # Fallback to hardcoded EMISSION_FACTORS
    if not factor_data:
        if category not in EMISSION_FACTORS:
            raise ValueError(f"Invalid category: {category}")

        activities = EMISSION_FACTORS[category]
        if activity_type not in activities:
            raise ValueError(f"Invalid activity type: {activity_type} for category: {category}")

        factor_data = activities[activity_type]

    carbon_kg = round(value * factor_data['factor'], 3)

    return {
        'carbon_kg': carbon_kg,
        'unit': factor_data['unit'],
        'factor': factor_data['factor'],
        'label': factor_data['label'],
    }


def calculate_eco_score(total_daily_kg):
    """
    Calculate an eco-score (0-100) based on daily carbon emissions.
    Lower emissions = higher score.

    Average daily carbon footprint globally is ~13.3 kg CO₂/day
    (roughly 4.8 tonnes/year ÷ 365).
    """
    GLOBAL_AVG_DAILY = 13.3  # kg CO₂/day

    if total_daily_kg <= 0:
        return 100  # Perfect score

    # Score formula: 100 * (1 - emission/baseline), clamped to [0, 100]
    score = 100 * (1 - (total_daily_kg / (GLOBAL_AVG_DAILY * 2)))
    return max(0, min(100, round(score)))


def get_emission_factors_json():
    """Return emission factors as a JSON-friendly dictionary for the frontend."""
    result = {}

    # Start with hardcoded defaults
    for category, activities in EMISSION_FACTORS.items():
        result[category] = {}
        for key, data in activities.items():
            result[category][key] = {
                'factor': data['factor'],
                'unit': data['unit'],
                'label': data['label'],
            }

    # Overlay active database emission factors
    try:
        from models import EmissionFactor
        db_factors = EmissionFactor.query.filter_by(is_active=True).all()
        for ef in db_factors:
            if ef.category not in result:
                result[ef.category] = {}
            result[ef.category][ef.activity_type] = {
                'factor': ef.factor,
                'unit': ef.unit,
                'label': ef.label,
            }
    except Exception:
        pass

    return result
