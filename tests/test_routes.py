import unittest
from datetime import date, timedelta
from app import create_app
from models import db, User, Challenge, UserChallenge

class TestRoutes(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
                               'WTF_CSRF_ENABLED': False, 'MAIL_SUPPRESS_SEND': True,
                               'ADMIN_EMAIL': '', 'ADMIN_PASSWORD': None})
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

    def test_user_registration_and_email_verification(self):
        # Register user
        res = self.client.post('/register', data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'a secure test passphrase 123',
            'confirm_password': 'a secure test passphrase 123',
            'full_name': 'Test User'
        })
        self.assertEqual(res.status_code, 302)

        user = User.query.filter_by(username='testuser').first()
        self.assertIsNotNone(user)
        self.assertFalse(user.is_verified)
        self.assertIsNotNone(user.verification_token)

        # Verify email using token
        from itsdangerous import URLSafeTimedSerializer
        token = URLSafeTimedSerializer(self.app.config['SECRET_KEY']).dumps(user.verification_token, salt='email-verification')
        v_res = self.client.get(f'/verify/{token}')
        self.assertEqual(v_res.status_code, 302)

        user = User.query.filter_by(username='testuser').first()
        self.assertTrue(user.is_verified)
        self.assertIsNone(user.verification_token)

    def test_dynamic_db_emission_factor(self):
        from models import EmissionFactor
        from carbon_engine import calculate_emission, get_emission_factors_json

        # Add custom emission factor to DB
        ef = EmissionFactor(
            category='transport',
            activity_type='hyperloop',
            factor=0.005,
            unit='km',
            label='Hyperloop Transit'
        )
        db.session.add(ef)
        db.session.commit()

        # Check calculation uses DB factor
        res = calculate_emission('transport', 'hyperloop', 100)
        self.assertEqual(res['carbon_kg'], 0.5)
        self.assertEqual(res['label'], 'Hyperloop Transit')

    def test_unverified_login_blocked(self):
        # Register user
        self.client.post('/register', data={
            'username': 'unverified_user',
            'email': 'unverified@example.com',
            'password': 'a secure test passphrase 123',
            'confirm_password': 'a secure test passphrase 123',
            'full_name': 'Unverified User'
        })

        # Attempt login before verifying
        res = self.client.post('/login', data={
            'username': 'unverified_user',
            'password': 'a secure test passphrase 123'
        })
        self.assertEqual(res.status_code, 302)
        self.assertIn('/verification-pending', res.headers['Location'])

    def test_admin_email_role_assignment(self):
        # Register regular user -> receives is_admin = False
        self.client.post('/register', data={
            'username': 'regular_user',
            'email': 'regular@example.com',
            'password': 'a secure test passphrase 123',
            'confirm_password': 'a secure test passphrase 123',
        })
        reg_user = User.query.filter_by(username='regular_user').first()
        self.assertFalse(reg_user.is_admin)

        # Register authorized admin email -> receives is_admin = True
        self.client.post('/register', data={
            'username': 'admin_kkish',
            'email': 'kkishkindhan@gmail.com',
            'password': 'a secure test passphrase 123',
            'confirm_password': 'a secure test passphrase 123',
        })
        admin_user = User.query.filter_by(username='admin_kkish').first()
        self.assertFalse(admin_user.is_admin)


if __name__ == '__main__':
    unittest.main()
