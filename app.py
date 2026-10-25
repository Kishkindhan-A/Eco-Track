"""
Carbon Footprint Tracker - Main Flask Application
"""

import json
import math
from urllib.parse import urlsplit
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from datetime import datetime, date, timedelta, timezone
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, jsonify, session)
from flask_login import (LoginManager, login_user, logout_user,
                          login_required, current_user)
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail, Message

from config import Config
from models import (db, User, Activity, CarbonRecord, Goal, Badge,
                    Recommendation, EmissionFactor, Challenge, UserChallenge)
from carbon_engine import (calculate_emission, get_emission_factors_json,
                            get_categories, get_activity_types, calculate_eco_score)
from recommendation_engine import (get_personalized_recommendations,
                                    get_weekly_tips,
                                    get_all_recommendations_by_category)

# Module-level extensions
csrf = CSRFProtect()
mail = Mail()


# ─── App Factory ─────────────────────────────────────────────────────────────────

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Create tables and seed data
    with app.app_context():
        db.create_all()
        seed_recommendations()
        seed_emission_factors()
        seed_admin_user()
        seed_challenges()

    # Register blueprints
    from admin import admin_bp
    app.register_blueprint(admin_bp)

    register_routes(app)
    from security import configure_security
    configure_security(app)
    return app


# ─── Seed Data ───────────────────────────────────────────────────────────────────

def seed_recommendations():
    """Seed default recommendations if the table is empty."""
    if Recommendation.query.count() == 0:
        from recommendation_engine import RECOMMENDATIONS
        for category, recs in RECOMMENDATIONS.items():
            for rec in recs:
                r = Recommendation(
                    category=category,
                    title=rec['title'],
                    description=rec['description'],
                    potential_savings_kg=rec['savings_kg'],
                    difficulty=rec['difficulty'],
                    icon=rec.get('icon', '🌿'),
                )
                db.session.add(r)
        db.session.commit()


def seed_emission_factors():
    """Seed emission factors from hardcoded dict into the DB table."""
    if EmissionFactor.query.count() == 0:
        from carbon_engine import EMISSION_FACTORS
        for category, types in EMISSION_FACTORS.items():
            for act_type, data in types.items():
                ef = EmissionFactor(
                    category=category,
                    activity_type=act_type,
                    factor=data['factor'],
                    unit=data['unit'],
                    label=data['label'],
                )
                db.session.add(ef)
        db.session.commit()


def seed_admin_user():
    """Provision an administrator only from explicit private configuration."""
    from flask import current_app
    email = current_app.config.get('ADMIN_EMAIL')
    password = current_app.config.get('ADMIN_PASSWORD')
    if not email or not password:
        return
    if len(password) < 15:
        raise RuntimeError('ADMIN_PASSWORD must contain at least 15 characters')
    if not User.query.filter_by(email=email).first():
        admin = User(username=current_app.config.get('ADMIN_USERNAME', 'admin'),
                     email=email, full_name='EcoTrack Admin', is_admin=True, is_verified=True)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()


def seed_challenges():
    """Seed default challenges if none exist."""
    if Challenge.query.count() == 0:
        today = date.today()
        future = today + timedelta(days=30)
        default_challenges = [
            Challenge(
                title='Public Transit Hero',
                description='Log 3 trips using low-emission public transit (bus or train).',
                category='transport',
                target_value=3.0,
                target_unit='trips',
                reward_points=30,
                start_date=today,
                end_date=future,
                status='active',
                icon='ri-bus-line'
            ),
            Challenge(
                title='Low-Carbon Dining',
                description='Keep your logged food activities footprint below 15.0 kg CO₂ to claim this.',
                category='food',
                target_value=15.0,
                target_unit='kg',
                reward_points=25,
                start_date=today,
                end_date=future,
                status='active',
                icon='ri-restaurant-line'
            ),
            Challenge(
                title='Zero Waste Master',
                description='Log 5 waste recycling or compost actions to complete this.',
                category='waste',
                target_value=5.0,
                target_unit='logs',
                reward_points=20,
                start_date=today,
                end_date=future,
                status='active',
                icon='ri-recycle-line'
            )
        ]
        for ch in default_challenges:
            db.session.add(ch)
        db.session.commit()


# ─── Routes ──────────────────────────────────────────────────────────────────────

def register_routes(app):

    # ── Public Routes ──

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        return render_template('index.html', transport_factors=get_emission_factors_json()['transport'])

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            confirm = request.form.get('confirm_password', '')
            full_name = request.form.get('full_name', '').strip()

            errors = []
            if not username or len(username) < 3:
                errors.append('Username must be at least 3 characters.')

            # Validate email syntax
            if not email or '@' not in email:
                errors.append('Please provide a valid email address.')
            else:
                try:
                    from email_validator import validate_email, EmailNotValidError
                    valid = validate_email(email, check_deliverability=False)
                    email = valid.normalized
                except EmailNotValidError as e:
                    errors.append(f'Invalid email address: {str(e)}')

            if not 15 <= len(password) <= 128:
                errors.append('Password must contain 15 to 128 characters.')
            if password != confirm:
                errors.append('Passwords do not match.')
            if User.query.filter_by(username=username).first():
                errors.append('Username already taken.')
            if User.query.filter_by(email=email).first():
                errors.append('Email address already registered.')

            if errors:
                for e in errors:
                    flash(e, 'error')
                return render_template('register.html')

            user_is_admin = False

            user = User(
                username=username,
                email=email,
                full_name=full_name,
                is_admin=user_is_admin,
                is_verified=False
            )
            user.set_password(password)
            token = URLSafeTimedSerializer(app.config['SECRET_KEY']).dumps(user.generate_verification_token(), salt='email-verification')
            db.session.add(user)
            db.session.commit()

            try:
                verify_url = url_for('verify_email', token=token, _external=True)
                msg = Message(
                    subject='🌍 EcoTrack — Verify Your Email',
                    recipients=[email],
                    sender=app.config.get('MAIL_DEFAULT_SENDER')
                )
                msg.html = render_template('email_verify.html',
                    username=username,
                    verify_url=verify_url,
                )
                mail.send(msg)
                flash('Account created! Please check your email to verify your account. 📧', 'success')
            except Exception as e:
                app.logger.error(f'Failed to send verification email: {e}')
                flash('Account created! Please verify your email using the link sent to your inbox.', 'info')

            return redirect(url_for('verification_pending', email=email))

        return render_template('register.html')

    @app.route('/verify/<token>')
    def verify_email(token):
        """Verify user email via the token link sent to their inbox."""
        try:
            nonce = URLSafeTimedSerializer(app.config['SECRET_KEY']).loads(token, salt='email-verification', max_age=3600)
        except (BadSignature, SignatureExpired):
            nonce = None
        user = User.query.filter_by(verification_token=nonce).first() if nonce else None

        if not user:
            flash('Invalid or expired verification link.', 'error')
            return redirect(url_for('login'))

        if user.is_verified:
            flash('Your email is already verified. Please log in.', 'info')
            return redirect(url_for('login'))

        # Mark as verified
        user.is_verified = True
        user.verification_token = None  # invalidate the token

        # Award first badge
        badge = Badge(
            user_id=user.id,
            name='Green Starter',
            description='Welcome! You just took the first step toward a greener planet.',
            icon='🌱'
        )
        db.session.add(badge)
        db.session.commit()

        flash('Email verified successfully! 🎉 You can now log in.', 'success')
        return redirect(url_for('login'))

    @app.route('/verification-pending')
    def verification_pending():
        """Show a page telling the user to check their email."""
        email = request.args.get('email', '')
        dev_token = None
        if email and app.config.get('ALLOW_LOCAL_VERIFICATION') and not app.config.get('PRODUCTION'):
            user = User.query.filter_by(email=email).first()
            if user and not user.is_verified:
                dev_token = URLSafeTimedSerializer(app.config['SECRET_KEY']).dumps(user.verification_token, salt='email-verification')
        return render_template('verification_pending.html', email=email, dev_token=dev_token)

    @app.route('/resend-verification', methods=['POST'])
    def resend_verification():
        """Resend the verification email."""
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()

        if not user:
            flash('No account found with that email.', 'error')
            return redirect(url_for('login'))

        if user.is_verified:
            flash('This account is already verified. Please log in.', 'info')
            return redirect(url_for('login'))

        # Generate a new token and resend
        token = URLSafeTimedSerializer(app.config['SECRET_KEY']).dumps(user.generate_verification_token(), salt='email-verification')
        db.session.commit()

        try:
            verify_url = url_for('verify_email', token=token, _external=True)
            msg = Message(
                subject='🌍 EcoTrack — Verify Your Email',
                recipients=[email],
                sender=app.config.get('MAIL_DEFAULT_SENDER')
            )
            msg.html = render_template('email_verify.html',
                username=user.username,
                verify_url=verify_url,
            )
            mail.send(msg)
            flash('Verification email resent! Check your inbox. 📧', 'success')
        except Exception as e:
            app.logger.error(f'Failed to resend verification email: {e}')
            flash('Failed to send email. Please try again later.', 'error')

        return redirect(url_for('verification_pending', email=email))

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))

        if request.method == 'POST':
            login_id = request.form.get('username', '').strip()
            password = request.form.get('password', '')

            # Check by username or email
            user = User.query.filter(
                (User.username == login_id) | (User.email == login_id)
            ).first()

            if not user or not user.check_password(password):
                flash('Invalid username/email or password.', 'error')
                return render_template('login.html')

            if user.is_suspended:
                flash('Your account has been suspended. Please contact support.', 'error')
                return render_template('login.html')

            if not user.is_verified:
                flash('Please verify your email before logging in. Check your inbox for the verification link.', 'error')
                return redirect(url_for('verification_pending', email=user.email))

            session.clear()
            login_user(user, remember=False)
            flash('Welcome back! 🌿', 'success')
            next_page = request.args.get('next')
            parsed = urlsplit(next_page or '')
            safe = next_page and next_page.startswith('/') and not next_page.startswith('//') and not parsed.netloc and not parsed.scheme and '\\' not in next_page
            return redirect(next_page if safe else url_for('dashboard'))

        return render_template('login.html')

    @app.route('/logout', methods=['POST'])
    @login_required
    def logout():
        logout_user()
        flash('You have been logged out.', 'info')
        return redirect(url_for('index'))

    # ── Dashboard ──

    @app.route('/dashboard')
    @login_required
    def dashboard():
        today = date.today()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        # Today's record
        today_record = CarbonRecord.query.filter_by(
            user_id=current_user.id, date=today
        ).first()

        today_total = today_record.total_kg if today_record else 0.0

        # Weekly data for chart
        weekly_records = CarbonRecord.query.filter(
            CarbonRecord.user_id == current_user.id,
            CarbonRecord.date >= week_ago
        ).order_by(CarbonRecord.date).all()

        weekly_labels = []
        weekly_data = []
        for i in range(7):
            d = week_ago + timedelta(days=i)
            weekly_labels.append(d.strftime('%a'))
            rec = next((r for r in weekly_records if r.date == d), None)
            weekly_data.append(rec.total_kg if rec else 0)

        weekly_total = sum(weekly_data)

        # Monthly total
        monthly_records = CarbonRecord.query.filter(
            CarbonRecord.user_id == current_user.id,
            CarbonRecord.date >= month_ago
        ).all()
        monthly_total = sum(r.total_kg for r in monthly_records)

        # Category breakdown (monthly)
        category_data = {
            'transport': sum(r.transport_kg for r in monthly_records),
            'electricity': sum(r.electricity_kg for r in monthly_records),
            'food': sum(r.food_kg for r in monthly_records),
            'waste': sum(r.waste_kg for r in monthly_records),
            'shopping': sum(r.shopping_kg for r in monthly_records),
        }

        # Eco score
        avg_daily = monthly_total / 30 if monthly_total > 0 else 0
        eco_score = calculate_eco_score(avg_daily)

        # Weekly tips
        recent_activities = [
            {'category': a.category, 'activity_type': a.activity_type, 'carbon_kg': a.carbon_kg}
            for a in Activity.query.filter(
                Activity.user_id == current_user.id,
                Activity.date >= week_ago
            ).all()
        ]
        tips = get_weekly_tips(recent_activities)

        # Badges
        badges = Badge.query.filter_by(user_id=current_user.id).all()

        # Active goals
        goals = Goal.query.filter_by(
            user_id=current_user.id, status='active'
        ).all()

        return render_template('dashboard.html',
            today_total=round(today_total, 2),
            weekly_total=round(weekly_total, 2),
            monthly_total=round(monthly_total, 2),
            eco_score=eco_score,
            weekly_labels=json.dumps(weekly_labels),
            weekly_data=json.dumps(weekly_data),
            category_data=json.dumps(category_data),
            tips=tips,
            badges=badges,
            goals=goals,
        )

    # ── Carbon Calculator ──

    @app.route('/calculator')
    @login_required
    def calculator():
        factors = get_emission_factors_json()
        return render_template('calculator.html', factors=json.dumps(factors))

    @app.route('/api/calculate', methods=['POST'])
    @login_required
    def api_calculate():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error='Expected a JSON object'), 400
        category = data.get('category', '')
        activity_type = data.get('activity_type', '')
        try:
            value = float(data.get('value', 0))
            if not math.isfinite(value) or not 0 <= value <= 1000000:
                raise ValueError()
            date.fromisoformat(data.get('date', date.today().isoformat()))
        except (ValueError, TypeError):
            return jsonify(error='Enter a valid date and a finite value from 0 to 1000000'), 400
        activity_date = data.get('date', date.today().isoformat())

        try:
            result = calculate_emission(category, activity_type, value)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400

        # Save activity
        activity = Activity(
            user_id=current_user.id,
            category=category,
            activity_type=activity_type,
            value=value,
            unit=result['unit'],
            carbon_kg=result['carbon_kg'],
            date=date.fromisoformat(activity_date),
            notes=data.get('notes', ''),
        )
        db.session.add(activity)

        # Update or create daily record
        record_date = date.fromisoformat(activity_date)
        record = CarbonRecord.query.filter_by(
            user_id=current_user.id, date=record_date
        ).first()

        if not record:
            record = CarbonRecord(
                user_id=current_user.id,
                date=record_date,
                transport_kg=0.0,
                electricity_kg=0.0,
                food_kg=0.0,
                waste_kg=0.0,
                shopping_kg=0.0,
                total_kg=0.0
            )
            db.session.add(record)

        # Update category-specific field
        cat_field = f'{category}_kg'
        if hasattr(record, cat_field):
            current_val = getattr(record, cat_field) or 0.0
            setattr(record, cat_field, current_val + result['carbon_kg'])

        record.total_kg = (
            (record.transport_kg or 0.0) +
            (record.electricity_kg or 0.0) +
            (record.food_kg or 0.0) +
            (record.waste_kg or 0.0) +
            (record.shopping_kg or 0.0)
        )

        # Award eco points
        current_user.eco_points += max(1, int(result['carbon_kg']))

        # Check for badge milestones
        check_and_award_badges(current_user)

        db.session.commit()

        return jsonify({
            'success': True,
            'carbon_kg': result['carbon_kg'],
            'label': result['label'],
            'factor': result['factor'],
            'unit': result['unit'],
            'daily_total': round(record.total_kg, 2),
            'eco_points': current_user.eco_points,
        })

    # ── Recommendations ──

    @app.route('/recommendations')
    @login_required
    def recommendations():
        month_ago = date.today() - timedelta(days=30)
        recent_activities = [
            {'category': a.category, 'activity_type': a.activity_type, 'carbon_kg': a.carbon_kg}
            for a in Activity.query.filter(
                Activity.user_id == current_user.id,
                Activity.date >= month_ago
            ).all()
        ]

        personalized = get_personalized_recommendations(recent_activities)
        all_recs = get_all_recommendations_by_category()

        return render_template('recommendations.html',
            personalized=personalized,
            all_recommendations=all_recs,
        )

    # ── Progress Reports ──

    @app.route('/progress')
    @login_required
    def progress():
        today = date.today()
        month_ago = today - timedelta(days=30)
        three_months_ago = today - timedelta(days=90)

        # Monthly data (day by day for the past 30 days)
        monthly_records = CarbonRecord.query.filter(
            CarbonRecord.user_id == current_user.id,
            CarbonRecord.date >= month_ago
        ).order_by(CarbonRecord.date).all()

        monthly_labels = []
        monthly_data = []
        for i in range(30):
            d = month_ago + timedelta(days=i)
            monthly_labels.append(d.strftime('%d %b'))
            rec = next((r for r in monthly_records if r.date == d), None)
            monthly_data.append(rec.total_kg if rec else 0)

        # Weekly aggregation for the past 3 months
        three_month_records = CarbonRecord.query.filter(
            CarbonRecord.user_id == current_user.id,
            CarbonRecord.date >= three_months_ago
        ).order_by(CarbonRecord.date).all()

        weekly_agg_labels = []
        weekly_agg_data = []
        for week_num in range(12):
            start = three_months_ago + timedelta(weeks=week_num)
            end = start + timedelta(days=6)
            week_total = sum(r.total_kg for r in three_month_records if start <= r.date <= end)
            weekly_agg_labels.append(start.strftime('%d %b'))
            weekly_agg_data.append(round(week_total, 2))

        # Category trend (past month, broken down by category)
        category_trend = {
            'transport': [], 'electricity': [], 'food': [], 'waste': [], 'shopping': []
        }
        for i in range(30):
            d = month_ago + timedelta(days=i)
            rec = next((r for r in monthly_records if r.date == d), None)
            for cat in category_trend:
                category_trend[cat].append(getattr(rec, f'{cat}_kg', 0) if rec else 0)

        return render_template('progress.html',
            monthly_labels=json.dumps(monthly_labels),
            monthly_data=json.dumps(monthly_data),
            weekly_labels=json.dumps(weekly_agg_labels),
            weekly_data=json.dumps(weekly_agg_data),
            category_trend=json.dumps(category_trend),
            trend_labels=json.dumps(monthly_labels),
        )

    # ── Goals ──

    @app.route('/goals', methods=['GET', 'POST'])
    @login_required
    def goals():
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            try:
                target = float(request.form.get('target_reduction', 0))
                duration_days = int(request.form.get('duration_days', 30))
                if not math.isfinite(target) or not 0 < target <= 1000000 or not 1 <= duration_days <= 3650:
                    raise ValueError()
            except (ValueError, TypeError):
                flash('Enter a valid target and duration from 1 to 3650 days.', 'error')
                return redirect(url_for('goals'))

            if title and target > 0:
                goal = Goal(
                    user_id=current_user.id,
                    title=title,
                    target_reduction_kg=target,
                    start_date=date.today(),
                    end_date=date.today() + timedelta(days=duration_days),
                )
                db.session.add(goal)
                db.session.commit()
                flash('Goal created! Let\'s make it happen! 🎯', 'success')
            else:
                flash('Please fill in all fields.', 'error')

            return redirect(url_for('goals'))

        user_goals = Goal.query.filter_by(user_id=current_user.id)\
            .order_by(Goal.created_at.desc()).all()
        return render_template('goals.html', goals=user_goals)

    @app.route('/api/goals/<int:goal_id>/complete', methods=['POST'])
    @login_required
    def complete_goal(goal_id):
        goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first()
        if goal:
            goal.status = 'completed'
            goal.current_reduction_kg = goal.target_reduction_kg
            current_user.eco_points += 50  # bonus points for completing a goal
            check_and_award_badges(current_user)
            db.session.commit()
            return jsonify({'success': True})
        return jsonify({'error': 'Goal not found'}), 404

    # ── Challenges ──

    @app.route('/challenges')
    @login_required
    def challenges():
        today = date.today()
        # Find active challenges in the date range
        active_challenges = Challenge.query.filter(
            Challenge.status == 'active',
            Challenge.start_date <= today,
            Challenge.end_date >= today
        ).all()

        participations = UserChallenge.query.filter_by(user_id=current_user.id).all()
        participated_ids = {p.challenge_id for p in participations}
        participation_map = {p.challenge_id: p for p in participations}

        available_challenges = []
        my_challenges = []

        for ch in active_challenges:
            if ch.id not in participated_ids:
                available_challenges.append(ch)
            else:
                p = participation_map[ch.id]
                if p.status == 'joined':
                    # Calculate progress dynamically based on target_unit
                    current_val = 0.0
                    if ch.target_unit and ch.target_unit.lower() in ['trips', 'activities', 'logs', 'times']:
                        current_val = float(Activity.query.filter(
                            Activity.user_id == current_user.id,
                            Activity.category == ch.category,
                            Activity.date >= ch.start_date,
                            Activity.date <= ch.end_date
                        ).count())
                    else:
                        current_val = float(db.session.query(db.func.sum(Activity.carbon_kg)).filter(
                            Activity.user_id == current_user.id,
                            Activity.category == ch.category,
                            Activity.date >= ch.start_date,
                            Activity.date <= ch.end_date
                        ).scalar() or 0.0)

                    p.current_val = round(current_val, 2)
                    p.progress_percent = min(100.0, round((current_val / ch.target_value) * 100.0, 1)) if ch.target_value and ch.target_value > 0 else 0.0
                    p.is_completed = current_val >= ch.target_value if ch.target_value else False
                    my_challenges.append((ch, p))

        # Completed/Claimed challenges
        claimed_challenges = []
        claimed_participations = UserChallenge.query.filter_by(
            user_id=current_user.id, status='claimed'
        ).all()
        for cp in claimed_participations:
            ch = Challenge.query.get(cp.challenge_id)
            if ch:
                claimed_challenges.append((ch, cp))

        return render_template(
            'challenges.html',
            available_challenges=available_challenges,
            my_challenges=my_challenges,
            claimed_challenges=claimed_challenges
        )

    @app.route('/challenges/<int:ch_id>/join', methods=['POST'])
    @login_required
    def join_challenge(ch_id):
        ch = Challenge.query.get_or_404(ch_id)
        exists = UserChallenge.query.filter_by(
            user_id=current_user.id, challenge_id=ch.id
        ).first()
        if not exists:
            p = UserChallenge(user_id=current_user.id, challenge_id=ch.id, status='joined')
            db.session.add(p)
            db.session.commit()
            flash(f'Successfully joined challenge: {ch.title}! 🚀', 'success')
        else:
            flash('You have already joined this challenge.', 'info')
        return redirect(url_for('challenges'))

    @app.route('/challenges/<int:ch_id>/claim', methods=['POST'])
    @login_required
    def claim_challenge(ch_id):
        ch = Challenge.query.get_or_404(ch_id)
        p = UserChallenge.query.filter_by(
            user_id=current_user.id, challenge_id=ch.id, status='joined'
        ).first()

        if not p:
            flash('Participation not found.', 'error')
            return redirect(url_for('challenges'))

        # Recalculate progress to verify completion
        current_val = 0.0
        if ch.target_unit and ch.target_unit.lower() in ['trips', 'activities', 'logs', 'times']:
            current_val = float(Activity.query.filter(
                Activity.user_id == current_user.id,
                Activity.category == ch.category,
                Activity.date >= ch.start_date,
                Activity.date <= ch.end_date
            ).count())
        else:
            current_val = float(db.session.query(db.func.sum(Activity.carbon_kg)).filter(
                Activity.user_id == current_user.id,
                Activity.category == ch.category,
                Activity.date >= ch.start_date,
                Activity.date <= ch.end_date
            ).scalar() or 0.0)

        is_completed = current_val >= ch.target_value if ch.target_value else False

        if is_completed:
            p.status = 'claimed'
            p.claimed_at = datetime.now(timezone.utc)
            current_user.eco_points += ch.reward_points
            check_and_award_badges(current_user)
            db.session.commit()
            flash(f'Reward claimed! You earned +{ch.reward_points} eco points! 🏆', 'success')
        else:
            flash('Challenge goals not met yet. Keep tracking!', 'error')

        return redirect(url_for('challenges'))

    # ── Profile ──

    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        if request.method == 'POST':
            current_user.full_name = request.form.get('full_name', '').strip()
            current_user.location = request.form.get('location', '').strip()
            db.session.commit()
            flash('Profile updated! ✅', 'success')
            return redirect(url_for('profile'))

        total_activities = Activity.query.filter_by(user_id=current_user.id).count()
        total_carbon = db.session.query(
            db.func.sum(Activity.carbon_kg)
        ).filter_by(user_id=current_user.id).scalar() or 0

        badges = Badge.query.filter_by(user_id=current_user.id).all()
        completed_goals = Goal.query.filter_by(
            user_id=current_user.id, status='completed'
        ).count()

        return render_template('profile.html',
            total_activities=total_activities,
            total_carbon=round(total_carbon, 2),
            badges=badges,
            completed_goals=completed_goals,
        )

    # ── Leaderboard ──

    @app.route('/leaderboard')
    @login_required
    def leaderboard():
        users = User.query.order_by(User.eco_points.desc()).limit(20).all()
        return render_template('leaderboard.html', users=users)

    # ── API: Recent Activities ──

    @app.route('/api/activities/export')
    @login_required
    def export_activities():
        import csv
        import io
        from flask import Response
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Date', 'Category', 'Activity', 'Quantity', 'Unit', 'CO2 kg', 'Notes'])
        def safe_cell(value):
            text = str(value or '')
            return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text
        for activity in Activity.query.filter_by(user_id=current_user.id).order_by(Activity.date.desc()).all():
            writer.writerow([activity.date, safe_cell(activity.category), safe_cell(activity.activity_type),
                             activity.value, safe_cell(activity.unit), activity.carbon_kg, safe_cell(activity.notes)])
        return Response(output.getvalue(), mimetype='text/csv',
                        headers={'Content-Disposition': 'attachment; filename=ecotrack-activities.csv'})

    @app.route('/api/activities/recent')
    @login_required
    def api_recent_activities():
        activities = Activity.query.filter_by(user_id=current_user.id)\
            .order_by(Activity.created_at.desc()).limit(10).all()
        return jsonify([{
            'id': a.id,
            'category': a.category,
            'activity_type': a.activity_type,
            'value': a.value,
            'unit': a.unit,
            'carbon_kg': a.carbon_kg,
            'date': a.date.isoformat(),
            'notes': a.notes,
        } for a in activities])

    # ── API: Delete Activity ──

    @app.route('/api/activities/<int:activity_id>', methods=['DELETE'])
    @login_required
    def api_delete_activity(activity_id):
        activity = Activity.query.filter_by(
            id=activity_id, user_id=current_user.id
        ).first()
        if not activity:
            return jsonify({'error': 'Activity not found'}), 404

        # Update the daily record
        record = CarbonRecord.query.filter_by(
            user_id=current_user.id, date=activity.date
        ).first()
        if record:
            cat_field = f'{activity.category}_kg'
            if hasattr(record, cat_field):
                setattr(record, cat_field,
                        max(0, getattr(record, cat_field) - activity.carbon_kg))
            record.total_kg = (record.transport_kg + record.electricity_kg +
                               record.food_kg + record.waste_kg + record.shopping_kg)

        db.session.delete(activity)
        db.session.commit()
        return jsonify({'success': True})


# ─── Badge Logic ─────────────────────────────────────────────────────────────────

def check_and_award_badges(user):
    """Check and award badges based on user milestones."""
    existing = {b.name for b in Badge.query.filter_by(user_id=user.id).all()}

    badge_checks = [
        {
            'name': 'First Step',
            'description': 'Logged your first carbon activity!',
            'icon': '👣',
            'condition': lambda: Activity.query.filter_by(user_id=user.id).count() >= 1,
        },
        {
            'name': 'Week Warrior',
            'description': 'Logged activities for 7 consecutive days.',
            'icon': '🗓️',
            'condition': lambda: Activity.query.filter_by(user_id=user.id).count() >= 7,
        },
        {
            'name': 'Eco Explorer',
            'description': 'Tracked activities across all 5 categories.',
            'icon': '🌍',
            'condition': lambda: len(set(
                a.category for a in Activity.query.filter_by(user_id=user.id).all()
            )) >= 5,
        },
        {
            'name': 'Century Club',
            'description': 'Earned 100 eco points!',
            'icon': '💯',
            'condition': lambda: user.eco_points >= 100,
        },
        {
            'name': 'Green Champion',
            'description': 'Earned 500 eco points!',
            'icon': '🏆',
            'condition': lambda: user.eco_points >= 500,
        },
        {
            'name': 'Goal Getter',
            'description': 'Completed your first carbon reduction goal!',
            'icon': '🎯',
            'condition': lambda: Goal.query.filter_by(
                user_id=user.id, status='completed'
            ).count() >= 1,
        },
    ]

    for badge_info in badge_checks:
        if badge_info['name'] not in existing and badge_info['condition']():
            badge = Badge(
                user_id=user.id,
                name=badge_info['name'],
                description=badge_info['description'],
                icon=badge_info['icon'],
            )
            db.session.add(badge)


# ─── Entry Point ─────────────────────────────────────────────────────────────────

app = create_app()

if __name__ == '__main__':
    app.run(debug=False, port=5000)
