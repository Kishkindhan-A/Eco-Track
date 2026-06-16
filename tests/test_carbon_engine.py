"""Unit tests for the Carbon Calculation Engine."""

import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from carbon_engine import (
    calculate_emission,
    calculate_eco_score,
    get_categories,
    get_activity_types,
    get_emission_factors_json,
)


class TestCarbonEngine(unittest.TestCase):

    def test_get_categories(self):
        categories = get_categories()
        self.assertIn('transport', categories)
        self.assertIn('electricity', categories)
        self.assertIn('food', categories)
        self.assertIn('waste', categories)
        self.assertIn('shopping', categories)
        self.assertEqual(len(categories), 5)

    def test_get_activity_types(self):
        transport = get_activity_types('transport')
        self.assertIn('car_petrol', transport)
        self.assertIn('bus', transport)
        self.assertIn('bicycle', transport)

    def test_calculate_emission_car_petrol(self):
        result = calculate_emission('transport', 'car_petrol', 100)
        # 100 km * 0.21 kg/km = 21.0 kg
        self.assertEqual(result['carbon_kg'], 21.0)
        self.assertEqual(result['unit'], 'km')
        self.assertEqual(result['factor'], 0.21)

    def test_calculate_emission_bicycle_zero(self):
        result = calculate_emission('transport', 'bicycle', 50)
        self.assertEqual(result['carbon_kg'], 0.0)

    def test_calculate_emission_beef(self):
        result = calculate_emission('food', 'beef', 2)
        # 2 kg * 27.0 = 54.0 kg
        self.assertEqual(result['carbon_kg'], 54.0)

    def test_calculate_emission_electricity(self):
        result = calculate_emission('electricity', 'grid_india', 10)
        # 10 kWh * 0.82 = 8.2 kg
        self.assertEqual(result['carbon_kg'], 8.2)

    def test_calculate_emission_zero_value(self):
        result = calculate_emission('transport', 'car_petrol', 0)
        self.assertEqual(result['carbon_kg'], 0.0)

    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            calculate_emission('invalid', 'car_petrol', 10)

    def test_invalid_activity_type(self):
        with self.assertRaises(ValueError):
            calculate_emission('transport', 'spaceship', 10)

    def test_negative_value(self):
        with self.assertRaises(ValueError):
            calculate_emission('transport', 'car_petrol', -5)

    def test_eco_score_zero_emissions(self):
        score = calculate_eco_score(0)
        self.assertEqual(score, 100)

    def test_eco_score_average_emissions(self):
        score = calculate_eco_score(13.3)
        self.assertGreater(score, 0)
        self.assertLess(score, 100)

    def test_eco_score_high_emissions(self):
        score = calculate_eco_score(30)
        self.assertLess(score, 50)

    def test_eco_score_clamped_max(self):
        score = calculate_eco_score(-1)
        self.assertEqual(score, 100)

    def test_emission_factors_json(self):
        factors = get_emission_factors_json()
        self.assertIn('transport', factors)
        self.assertIn('car_petrol', factors['transport'])
        self.assertIn('factor', factors['transport']['car_petrol'])
        self.assertIn('unit', factors['transport']['car_petrol'])
        self.assertIn('label', factors['transport']['car_petrol'])


class TestRecommendationEngine(unittest.TestCase):

    def test_import(self):
        from recommendation_engine import (
            get_personalized_recommendations,
            get_weekly_tips,
            get_all_recommendations_by_category,
        )

    def test_personalized_recommendations_with_data(self):
        from recommendation_engine import get_personalized_recommendations
        activities = [
            {'category': 'transport', 'activity_type': 'car_petrol', 'carbon_kg': 25.0},
            {'category': 'transport', 'activity_type': 'car_petrol', 'carbon_kg': 30.0},
            {'category': 'food', 'activity_type': 'beef', 'carbon_kg': 15.0},
        ]
        recs = get_personalized_recommendations(activities)
        self.assertIsInstance(recs, list)
        self.assertGreater(len(recs), 0)
        # Check structure
        for rec in recs:
            self.assertIn('title', rec)
            self.assertIn('description', rec)
            self.assertIn('savings_kg', rec)
            self.assertIn('difficulty', rec)

    def test_personalized_recommendations_empty(self):
        from recommendation_engine import get_personalized_recommendations
        recs = get_personalized_recommendations([])
        self.assertEqual(len(recs), 0)

    def test_weekly_tips_with_data(self):
        from recommendation_engine import get_weekly_tips
        activities = [
            {'category': 'transport', 'activity_type': 'car_petrol', 'carbon_kg': 10.0},
        ]
        tips = get_weekly_tips(activities)
        self.assertIsInstance(tips, list)
        self.assertGreater(len(tips), 0)

    def test_weekly_tips_empty(self):
        from recommendation_engine import get_weekly_tips
        tips = get_weekly_tips([])
        self.assertEqual(len(tips), 1)
        self.assertIn('Great job', tips[0])

    def test_all_recommendations(self):
        from recommendation_engine import get_all_recommendations_by_category
        all_recs = get_all_recommendations_by_category()
        self.assertIn('transport', all_recs)
        self.assertIn('food', all_recs)
        self.assertGreater(len(all_recs['transport']), 0)


if __name__ == '__main__':
    unittest.main()
