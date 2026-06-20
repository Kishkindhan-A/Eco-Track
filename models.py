"""Database models for the Carbon Footprint Tracker."""

import uuid
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """User model for authentication and profile data."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=True)
    location = db.Column(db.String(100), nullable=True)
    eco_points = db.Column(db.Integer, default=0)
    is_verified = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_suspended = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(100), unique=True, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    activities = db.relationship('Activity', backref='user', lazy='dynamic',
                                 cascade='all, delete-orphan')
    carbon_records = db.relationship('CarbonRecord', backref='user', lazy='dynamic',
                                     cascade='all, delete-orphan')
    goals = db.relationship('Goal', backref='user', lazy='dynamic',
                            cascade='all, delete-orphan')
    badges = db.relationship('Badge', backref='user', lazy='dynamic',
                             cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and store the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def generate_verification_token(self):
        """Generate a unique verification token for email verification."""
        self.verification_token = uuid.uuid4().hex
        return self.verification_token

    def __repr__(self):
        return f'<User {self.username}>'


class Activity(db.Model):
    """Tracks individual user activities that generate carbon emissions."""
    __tablename__ = 'activities'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False)
    activity_type = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    carbon_kg = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<Activity {self.category}:{self.activity_type} {self.carbon_kg}kg>'


class CarbonRecord(db.Model):
    """Daily aggregated carbon footprint record for a user."""
    __tablename__ = 'carbon_records'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    transport_kg = db.Column(db.Float, default=0.0)
    electricity_kg = db.Column(db.Float, default=0.0)
    food_kg = db.Column(db.Float, default=0.0)
    waste_kg = db.Column(db.Float, default=0.0)
    shopping_kg = db.Column(db.Float, default=0.0)
    total_kg = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('user_id', 'date', name='uq_user_date'),)

    def __repr__(self):
        return f'<CarbonRecord {self.date} total={self.total_kg}kg>'


class Recommendation(db.Model):
    """Stores eco-friendly recommendation templates."""
    __tablename__ = 'recommendations'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    potential_savings_kg = db.Column(db.Float, default=0.0)
    difficulty = db.Column(db.String(20), default='easy')
    icon = db.Column(db.String(50), nullable=True)

    def __repr__(self):
        return f'<Recommendation {self.title}>'


class Goal(db.Model):
    """User-defined carbon reduction goals."""
    __tablename__ = 'goals'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    target_reduction_kg = db.Column(db.Float, nullable=False)
    current_reduction_kg = db.Column(db.Float, default=0.0)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def progress_percent(self):
        if self.target_reduction_kg <= 0:
            return 0
        return min(100, round((self.current_reduction_kg / self.target_reduction_kg) * 100, 1))

    def __repr__(self):
        return f'<Goal {self.title} {self.progress_percent}%>'


class Badge(db.Model):
    """Gamification badges earned by users."""
    __tablename__ = 'badges'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    icon = db.Column(db.String(50), nullable=False)
    earned_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<Badge {self.name}>'


# ─── Admin-Specific Models ────────────────────────────────────────────────────


class EmissionFactor(db.Model):
    """Admin-managed emission factors for carbon calculations."""
    __tablename__ = 'emission_factors'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    activity_type = db.Column(db.String(100), nullable=False)
    factor = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    label = db.Column(db.String(150), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('category', 'activity_type', name='uq_cat_type'),)

    def __repr__(self):
        return f'<EmissionFactor {self.category}:{self.activity_type} {self.factor}>'


class Challenge(db.Model):
    """Admin-created eco challenges for users."""
    __tablename__ = 'challenges'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    target_value = db.Column(db.Float, nullable=True)
    target_unit = db.Column(db.String(50), nullable=True)
    reward_points = db.Column(db.Integer, default=10)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='draft')  # draft, active, completed
    icon = db.Column(db.String(50), default='ri-award-line')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<Challenge {self.title}>'


class Notification(db.Model):
    """Admin-sent notifications to users."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(30), default='announcement')  # announcement, tip, reminder, alert
    is_global = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    creator = db.relationship('User', foreign_keys=[created_by])

    def __repr__(self):
        return f'<Notification {self.title}>'


class AuditLog(db.Model):
    """Tracks admin actions for accountability."""
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(50), nullable=True)
    target_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    admin = db.relationship('User', foreign_keys=[admin_id])

    def __repr__(self):
        return f'<AuditLog {self.action} by admin:{self.admin_id}>'


class UserChallenge(db.Model):
    """Tracks user participation and rewards for challenges."""
    __tablename__ = 'user_challenges'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=False)
    status = db.Column(db.String(20), default='joined')  # joined, claimed
    claimed_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship('User', backref=db.backref('user_challenges_rel', lazy='dynamic', cascade='all, delete-orphan'))
    challenge = db.relationship('Challenge', backref=db.backref('user_challenges_rel', lazy='dynamic', cascade='all, delete-orphan'))

    __table_args__ = (db.UniqueConstraint('user_id', 'challenge_id', name='uq_user_challenge'),)

    def __repr__(self):
        return f'<UserChallenge user:{self.user_id} challenge:{self.challenge_id} status:{self.status}>'
