import unittest
from datetime import date, timedelta
from app import create_app
from models import db, User, Challenge, UserChallenge

class TestRoutes(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_index_route(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_login_required_redirects(self):
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])

    def test_challenges_seeding(self):
        ch_count = Challenge.query.count()
        self.assertEqual(ch_count, 3)  # Checks that the 3 default challenges are seeded
        ch = Challenge.query.first()
        self.assertIn(ch.title, ['Public Transit Hero', 'Low-Carbon Dining', 'Zero Waste Master'])

if __name__ == '__main__':
    unittest.main()
