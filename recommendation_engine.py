"""
Recommendation Engine
Provides personalized eco-friendly suggestions based on user activity patterns.
Uses rule-based logic with weighted scoring for intelligent recommendations.
"""

from collections import defaultdict

# ─── Recommendation Templates ────────────────────────────────────────────────────
RECOMMENDATIONS = {
    'transport': [
        {
            'title': 'Switch to Public Transport',
            'description': 'Use buses or trains instead of personal cars twice a week to reduce up to 15 kg CO₂/month.',
            'savings_kg': 15.0,
            'difficulty': 'easy',
            'icon': '🚌',
            'trigger': {'activity_types': ['car_petrol', 'car_diesel'], 'min_monthly_kg': 10},
        },
        {
            'title': 'Try Cycling for Short Trips',
            'description': 'Replace car trips under 5 km with cycling. It saves emissions and improves health!',
            'savings_kg': 8.0,
            'difficulty': 'easy',
            'icon': '🚲',
            'trigger': {'activity_types': ['car_petrol', 'car_diesel', 'motorcycle'], 'min_monthly_kg': 5},
        },
        {
            'title': 'Carpool with Colleagues',
            'description': 'Share rides with colleagues or neighbours to cut your transport emissions by up to 50%.',
            'savings_kg': 20.0,
            'difficulty': 'medium',
            'icon': '🚗',
            'trigger': {'activity_types': ['car_petrol', 'car_diesel'], 'min_monthly_kg': 20},
        },
        {
            'title': 'Consider an Electric Vehicle',
            'description': 'Electric vehicles produce up to 70% less emissions than petrol cars over their lifetime.',
            'savings_kg': 40.0,
            'difficulty': 'hard',
            'icon': '⚡',
            'trigger': {'activity_types': ['car_petrol', 'car_diesel'], 'min_monthly_kg': 50},
        },
        {
            'title': 'Opt for Train Over Flights',
            'description': 'For distances under 500 km, trains produce 80% less CO₂ than flights.',
            'savings_kg': 60.0,
            'difficulty': 'medium',
            'icon': '🚄',
            'trigger': {'activity_types': ['flight_short', 'flight_long'], 'min_monthly_kg': 30},
        },
    ],
    'electricity': [
        {
            'title': 'Switch to LED Bulbs',
            'description': 'LED bulbs use 75% less energy than incandescent ones. Switch your entire home!',
            'savings_kg': 5.0,
            'difficulty': 'easy',
            'icon': '💡',
            'trigger': {'activity_types': ['grid_india', 'grid_us', 'grid_eu', 'grid_global'], 'min_monthly_kg': 10},
        },
        {
            'title': 'Unplug Unused Electronics',
            'description': 'Standby power can account for 5-10% of your electricity bill. Unplug devices when not in use.',
            'savings_kg': 3.0,
            'difficulty': 'easy',
            'icon': '🔌',
            'trigger': {'activity_types': ['grid_india', 'grid_us', 'grid_eu', 'grid_global'], 'min_monthly_kg': 5},
        },
        {
            'title': 'Install Solar Panels',
            'description': 'Solar panels can reduce your grid dependency by 60-80% and pay for themselves in 5-7 years.',
            'savings_kg': 50.0,
            'difficulty': 'hard',
            'icon': '☀️',
            'trigger': {'activity_types': ['grid_india', 'grid_us', 'grid_eu', 'grid_global'], 'min_monthly_kg': 40},
        },
        {
            'title': 'Use a Smart Thermostat',
            'description': 'Smart thermostats reduce heating/cooling energy by 10-15% by learning your schedule.',
            'savings_kg': 8.0,
            'difficulty': 'medium',
            'icon': '🌡️',
            'trigger': {'activity_types': ['grid_india', 'grid_us', 'grid_eu', 'grid_global'], 'min_monthly_kg': 15},
        },
    ],
    'food': [
        {
            'title': 'Try Meatless Mondays',
            'description': 'Replacing beef with plant-based meals once a week can save up to 10 kg CO₂/month.',
            'savings_kg': 10.0,
            'difficulty': 'easy',
            'icon': '🥗',
            'trigger': {'activity_types': ['beef', 'lamb', 'pork'], 'min_monthly_kg': 8},
        },
        {
            'title': 'Choose Local Produce',
            'description': 'Local food travels less, reducing transport emissions by up to 25%.',
            'savings_kg': 5.0,
            'difficulty': 'easy',
            'icon': '🌽',
            'trigger': {'activity_types': ['vegetables', 'fruits'], 'min_monthly_kg': 3},
        },
        {
            'title': 'Reduce Food Waste',
            'description': 'Plan meals and store food properly. The average household wastes 30% of purchased food.',
            'savings_kg': 7.0,
            'difficulty': 'easy',
            'icon': '🍽️',
            'trigger': {'activity_types': ['beef', 'chicken', 'dairy', 'vegetables'], 'min_monthly_kg': 5},
        },
        {
            'title': 'Switch to Plant-Based Milk',
            'description': 'Oat or soy milk produces up to 80% less emissions than dairy milk.',
            'savings_kg': 4.0,
            'difficulty': 'easy',
            'icon': '🥛',
            'trigger': {'activity_types': ['dairy'], 'min_monthly_kg': 3},
        },
    ],
    'waste': [
        {
            'title': 'Start Composting',
            'description': 'Composting organic waste reduces landfill methane and creates nutrient-rich soil.',
            'savings_kg': 6.0,
            'difficulty': 'medium',
            'icon': '🌱',
            'trigger': {'activity_types': ['general'], 'min_monthly_kg': 3},
        },
        {
            'title': 'Recycle More Effectively',
            'description': 'Proper recycling of paper, plastic, and glass can reduce waste emissions by 90%.',
            'savings_kg': 4.0,
            'difficulty': 'easy',
            'icon': '♻️',
            'trigger': {'activity_types': ['general', 'plastic'], 'min_monthly_kg': 2},
        },
        {
            'title': 'Carry a Reusable Bag',
            'description': 'A single reusable bag replaces hundreds of plastic bags over its lifetime.',
            'savings_kg': 2.0,
            'difficulty': 'easy',
            'icon': '🛍️',
            'trigger': {'activity_types': ['plastic', 'general'], 'min_monthly_kg': 1},
        },
    ],
    'shopping': [
        {
            'title': 'Buy Second-Hand',
            'description': 'Thrift shopping for clothing reduces the carbon footprint of fashion by up to 82%.',
            'savings_kg': 15.0,
            'difficulty': 'easy',
            'icon': '👗',
            'trigger': {'activity_types': ['clothing'], 'min_monthly_kg': 5},
        },
        {
            'title': 'Repair Instead of Replace',
            'description': 'Extending the life of electronics by 2 years can halve their lifetime carbon footprint.',
            'savings_kg': 25.0,
            'difficulty': 'medium',
            'icon': '🔧',
            'trigger': {'activity_types': ['electronics'], 'min_monthly_kg': 20},
        },
        {
            'title': 'Consolidate Online Orders',
            'description': 'Group your online orders to reduce packaging waste and delivery emissions.',
            'savings_kg': 5.0,
            'difficulty': 'easy',
            'icon': '📦',
            'trigger': {'activity_types': ['online_order'], 'min_monthly_kg': 5},
        },
    ],
}


def get_personalized_recommendations(user_activities, limit=8):
    """
    Generate personalized recommendations based on a user's recent activity patterns.

    Args:
        user_activities: List of dicts with keys: category, activity_type, carbon_kg
                         (aggregated over the past 30 days)
        limit: Maximum number of recommendations to return

    Returns:
        List of recommendation dicts sorted by relevance score
    """
    # Aggregate user emissions by category and activity_type
    category_totals = defaultdict(float)
    activity_totals = defaultdict(lambda: defaultdict(float))

    for act in user_activities:
        cat = act.get('category', '')
        atype = act.get('activity_type', '')
        co2 = act.get('carbon_kg', 0)
        category_totals[cat] += co2
        activity_totals[cat][atype] += co2

    scored_recommendations = []

    for category, recs in RECOMMENDATIONS.items():
        for rec in recs:
            trigger = rec['trigger']
            relevant_types = trigger['activity_types']
            min_threshold = trigger['min_monthly_kg']

            # Check if user has significant emissions in the triggered activity types
            user_emission_in_trigger = sum(
                activity_totals[category].get(atype, 0)
                for atype in relevant_types
            )

            if user_emission_in_trigger >= min_threshold:
                # Calculate relevance score
                # Higher emissions → more relevant; higher savings → more impactful
                relevance = (user_emission_in_trigger / max(min_threshold, 1)) * rec['savings_kg']
                scored_recommendations.append({
                    'category': category,
                    'title': rec['title'],
                    'description': rec['description'],
                    'savings_kg': rec['savings_kg'],
                    'difficulty': rec['difficulty'],
                    'icon': rec['icon'],
                    'relevance_score': round(relevance, 2),
                })

    # Sort by relevance (highest first) and limit results
    scored_recommendations.sort(key=lambda x: x['relevance_score'], reverse=True)
    return scored_recommendations[:limit]


def get_weekly_tips(user_activities):
    """
    Generate weekly carbon reduction tips based on the user's top emission sources.

    Args:
        user_activities: List of activity dicts from the past 7 days

    Returns:
        List of tip strings
    """
    category_totals = defaultdict(float)
    for act in user_activities:
        category_totals[act.get('category', '')] += act.get('carbon_kg', 0)

    tips = []

    # Sort categories by emission (highest first)
    sorted_cats = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)

    for cat, total in sorted_cats[:3]:
        if cat == 'transport' and total > 5:
            tips.append(f"Your transport emissions were {total:.1f} kg CO₂ this week. "
                        f"Try using public transport or cycling for short trips!")
        elif cat == 'electricity' and total > 5:
            tips.append(f"You used {total:.1f} kg CO₂ from electricity this week. "
                        f"Turn off lights and unplug devices when not in use.")
        elif cat == 'food' and total > 5:
            tips.append(f"Your food-related emissions were {total:.1f} kg CO₂ this week. "
                        f"Consider adding more plant-based meals to your diet.")
        elif cat == 'waste' and total > 2:
            tips.append(f"Your waste generated {total:.1f} kg CO₂ this week. "
                        f"Try composting organic waste and recycling more.")
        elif cat == 'shopping' and total > 5:
            tips.append(f"Shopping contributed {total:.1f} kg CO₂ this week. "
                        f"Consider buying second-hand or repairing items.")

    if not tips:
        tips.append("Great job! Your emissions are low. Keep up the good work! 🌿")

    return tips


def get_all_recommendations_by_category():
    """Return all recommendations grouped by category (for the recommendations page)."""
    result = {}
    for category, recs in RECOMMENDATIONS.items():
        result[category] = [
            {
                'title': r['title'],
                'description': r['description'],
                'savings_kg': r['savings_kg'],
                'difficulty': r['difficulty'],
                'icon': r['icon'],
            }
            for r in recs
        ]
    return result
