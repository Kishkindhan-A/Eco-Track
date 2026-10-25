"""Request protections shared by all routes."""
from datetime import datetime, timedelta, timezone
import hashlib
from flask import request, session, redirect, url_for, jsonify
from flask_login import current_user, logout_user
from models import db


class AuthAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bucket = db.Column(db.String(64), index=True, nullable=False)
    created_at = db.Column(db.DateTime, index=True, nullable=False)


def configure_security(app):
    with app.app_context():
        db.create_all()

    @app.before_request
    def protect_requests():
        if current_user.is_authenticated and (current_user.is_suspended or not current_user.is_verified):
            logout_user()
            session.clear()
            return redirect(url_for('login'))
        if request.method == 'POST' and request.endpoint in {'login', 'register', 'resend_verification'}:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            cutoff = now - timedelta(minutes=15)
            AuthAttempt.query.filter(AuthAttempt.created_at < cutoff).delete()
            # Database-backed limits are shared by all workers. Never trust forwarded IP headers.
            keys = [request.remote_addr or 'unknown']
            identity = request.form.get('username') or request.form.get('email')
            if identity:
                keys.append('identity:' + identity.strip().lower())
            buckets = [hashlib.sha256(k.encode()).hexdigest() for k in keys]
            if any(AuthAttempt.query.filter_by(bucket=b).count() >= 20 for b in buckets):
                db.session.commit()
                return jsonify(error='Too many attempts. Try again in 15 minutes.'), 429, {'Retry-After': '900'}
            for bucket in buckets:
                db.session.add(AuthAttempt(bucket=bucket, created_at=now))
            db.session.commit()

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; font-src 'self' https://fonts.gstatic.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com data:; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        if app.config.get('PRODUCTION'):
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        if current_user.is_authenticated:
            response.headers['Cache-Control'] = 'no-store'
        return response
