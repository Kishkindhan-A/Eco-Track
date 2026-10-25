import unittest
from app import create_app
from models import db, User

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
                               'WTF_CSRF_ENABLED': False, 'MAIL_SUPPRESS_SEND': True,
                               'ADMIN_EMAIL': '', 'ADMIN_PASSWORD': None, 'ALLOW_LOCAL_VERIFICATION': False})
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()
        user = User(username='tester', email='tester@example.com', is_verified=True, is_admin=False)
        user.set_password('a secure test passphrase 123')
        db.session.add(user)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login(self, query=''):
        return self.client.post('/login'+query, data={'username':'tester','password':'a secure test passphrase 123'})

    def test_no_default_admin(self):
        self.assertIsNone(User.query.filter_by(username='admin').first())

    def test_external_redirect_blocked(self):
        self.assertEqual(self.login('?next=https://evil.example').location, '/dashboard')

    def test_csrf_required(self):
        self.login()
        self.app.config['WTF_CSRF_ENABLED'] = True
        self.assertEqual(self.client.post('/api/calculate', json={}).status_code, 400)
        self.assertEqual(self.client.post('/logout').status_code, 400)

    def test_verification_nonce_not_public(self):
        user = User.query.first()
        user.is_verified = False
        user.verification_token = 'private-verification-nonce'
        db.session.commit()
        res = self.client.get('/verification-pending?email=tester@example.com')
        self.assertNotIn(b'private-verification-nonce', res.data)
        self.assertEqual(self.client.get('/verify/private-verification-nonce').status_code, 302)
        self.assertFalse(user.is_verified)

    def test_rate_limit(self):
        for _ in range(20):
            self.client.post('/login', data={'username':'missing','password':'wrong'})
        self.assertEqual(self.client.post('/login', data={'username':'missing'}).status_code,429)

    def test_admin_denied_and_headers(self):
        self.login()
        self.assertEqual(self.client.get('/admin/').status_code,302)
        self.assertEqual(self.client.get('/dashboard').headers['X-Frame-Options'],'DENY')

    def test_invalid_calculation(self):
        self.login()
        for value in ['bad', 'NaN', 'Infinity', -1]:
            self.assertEqual(self.client.post('/api/calculate',json={'value':value}).status_code,400)

    def test_pages_render(self):
        self.login()
        for path in ['/dashboard','/calculator','/goals','/progress','/recommendations','/profile','/challenges','/leaderboard']:
            self.assertEqual(self.client.get(path).status_code,200,path)

    def test_admin_pages_render(self):
        user = User.query.first()
        user.is_admin = True
        db.session.commit()
        self.login()
        for path in ['/admin/', '/admin/users', '/admin/analytics', '/admin/emission-factors', '/admin/recommendations', '/admin/challenges', '/admin/notifications']:
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_valid_csrf_calculation(self):
        import re
        self.login()
        self.app.config['WTF_CSRF_ENABLED'] = True
        page = self.client.get('/calculator')
        token = re.search(r"X-CSRFToken': '([^']+)'", page.get_data(as_text=True)).group(1)
        response = self.client.post('/api/calculate', json={'category':'transport','activity_type':'car_petrol','value':10}, headers={'X-CSRFToken':token})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['carbon_kg'], 2.1)


    def test_export_requires_login(self):
        self.assertEqual(self.client.get('/api/activities/export').status_code,302)

    def test_export_only_own_activities_and_escapes_formulas(self):
        from models import Activity
        from datetime import date
        self.login()
        user = User.query.first()
        other = User(username='other', email='other@example.com',is_verified=True)
        other.set_password('another secure password')
        db.session.add(other)
        db.session.flush()
        for owner, notes in [(user.id, '=SUM(1,2)'), (other.id, 'PRIVATE OTHER DATA')]:
            db.session.add(Activity(user_id=owner,category='transport',activity_type='walking',value=1,unit='km',carbon_kg=0,date=date.today(),notes=notes))
        db.session.commit()
        response = self.client.get('/api/activities/export')
        self.assertEqual(response.status_code,200)
        self.assertIn(b"'=SUM",response.data)
        self.assertNotIn(b'PRIVATE OTHER DATA',response.data)
