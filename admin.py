"""
Admin Portal Blueprint — EcoTrack
Provides admin dashboard, user management, emission factor CRUD,
recommendation management, challenge/reward management, notifications, and analytics.
"""

import csv
import io
from datetime import datetime, date, timedelta, timezone
from functools import wraps

from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, jsonify, Response)
from flask_login import login_required, current_user

from models import (db, User, Activity, CarbonRecord, Recommendation,
                    Goal, Badge, EmissionFactor, Challenge, Notification, AuditLog)

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# ─── Admin Required Decorator ────────────────────────────────────────────────

def admin_required(f):
    """Ensure the current user is an authorized admin with an approved admin email."""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if not (current_user.is_admin and current_user.is_verified and not current_user.is_suspended):
            flash('Access denied. Only authorized admin emails can access the Admin Portal.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


def log_action(action, target_type=None, target_id=None, details=None):
    """Record an admin action in the audit log."""
    entry = AuditLog(
        admin_id=current_user.id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
    )
    db.session.add(entry)


# ─── Admin Dashboard ─────────────────────────────────────────────────────────

@admin_bp.route('/')
@admin_required
def dashboard():
    today = date.today()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    total_users = User.query.count()
    active_users = User.query.filter(User.is_suspended == False).count()
    verified_users = User.query.filter(User.is_verified == True).count()

    total_co2 = db.session.query(db.func.sum(Activity.carbon_kg)).scalar() or 0
    total_activities = Activity.query.count()
    avg_footprint = round(total_co2 / total_users, 2) if total_users > 0 else 0

    # User growth — last 30 days
    growth_labels = []
    growth_data = []
    for i in range(30):
        d = month_ago + timedelta(days=i)
        growth_labels.append(d.strftime('%d %b'))
        count = User.query.filter(db.func.date(User.created_at) <= d.isoformat()).count()
        growth_data.append(count)

    # Top emission categories
    cat_totals = {}
    for cat in ['transport', 'electricity', 'food', 'waste', 'shopping']:
        total = db.session.query(db.func.sum(Activity.carbon_kg)).filter(
            Activity.category == cat
        ).scalar() or 0
        cat_totals[cat] = round(total, 2)

    # Daily activity count — last 7 days
    daily_labels = []
    daily_data = []
    for i in range(7):
        d = week_ago + timedelta(days=i)
        daily_labels.append(d.strftime('%a'))
        count = Activity.query.filter(Activity.date == d).count()
        daily_data.append(count)

    # Recent audit logs
    recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()

    import json
    return render_template('admin/dashboard.html',
        total_users=total_users,
        active_users=active_users,
        verified_users=verified_users,
        total_co2=round(total_co2, 2),
        total_activities=total_activities,
        avg_footprint=avg_footprint,
        growth_labels=json.dumps(growth_labels),
        growth_data=json.dumps(growth_data),
        cat_totals=json.dumps(cat_totals),
        daily_labels=json.dumps(daily_labels),
        daily_data=json.dumps(daily_data),
        recent_logs=recent_logs,
    )


# ─── User Management ─────────────────────────────────────────────────────────

@admin_bp.route('/users')
@admin_required
def users():
    search = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)

    query = User.query
    if search:
        query = query.filter(
            db.or_(
                User.username.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.full_name.ilike(f'%{search}%'),
            )
        )
    users = query.order_by(User.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template('admin/users.html', users=users, search=search)


@admin_bp.route('/users/<int:user_id>')
@admin_required
def user_detail(user_id):
    user = User.query.get_or_404(user_id)
    activities = Activity.query.filter_by(user_id=user_id)\
        .order_by(Activity.created_at.desc()).limit(50).all()
    goals = Goal.query.filter_by(user_id=user_id).all()
    badges = Badge.query.filter_by(user_id=user_id).all()
    total_co2 = db.session.query(db.func.sum(Activity.carbon_kg))\
        .filter_by(user_id=user_id).scalar() or 0
    return render_template('admin/user_detail.html',
        user=user, activities=activities, goals=goals,
        badges=badges, total_co2=round(total_co2, 2))


@admin_bp.route('/users/<int:user_id>/toggle-suspend', methods=['POST'])
@admin_required
def toggle_suspend(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot suspend yourself.', 'error')
        return redirect(url_for('admin.users'))
    user.is_suspended = not user.is_suspended
    action = 'suspended' if user.is_suspended else 'activated'
    log_action(f'User {action}', 'user', user_id, f'{user.username} was {action}')
    db.session.commit()
    flash(f'User {user.username} has been {action}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/toggle-admin', methods=['POST'])
@admin_required
def toggle_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot modify your own admin status.', 'error')
        return redirect(url_for('admin.users'))
    user.is_admin = not user.is_admin
    action = 'granted admin' if user.is_admin else 'revoked admin'
    log_action(f'Admin role {action}', 'user', user_id, f'{user.username} {action}')
    db.session.commit()
    flash(f'Admin role {action} for {user.username}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete yourself.', 'error')
        return redirect(url_for('admin.users'))
    username = user.username
    log_action('User deleted', 'user', user_id, f'{username} deleted permanently')
    db.session.delete(user)
    db.session.commit()
    flash(f'User {username} has been deleted.', 'success')
    return redirect(url_for('admin.users'))


# ─── Emission Factors CRUD ────────────────────────────────────────────────────

@admin_bp.route('/emission-factors', methods=['GET', 'POST'])
@admin_required
def emission_factors():
    if request.method == 'POST':
        factor_raw = request.form.get('factor', '').strip()
        ef = EmissionFactor(
            category=request.form['category'],
            activity_type=request.form['activity_type'],
            factor=float(factor_raw) if factor_raw else 0.0,
            unit=request.form['unit'],
            label=request.form['label'],
        )
        db.session.add(ef)
        log_action('Emission factor created', 'emission_factor', None,
                   f'{ef.category}/{ef.activity_type} = {ef.factor}')
        db.session.commit()
        flash('Emission factor added.', 'success')
        return redirect(url_for('admin.emission_factors'))

    factors = EmissionFactor.query.order_by(EmissionFactor.category, EmissionFactor.activity_type).all()
    return render_template('admin/emission_factors.html', factors=factors)


@admin_bp.route('/emission-factors/<int:ef_id>/edit', methods=['POST'])
@admin_required
def edit_emission_factor(ef_id):
    ef = EmissionFactor.query.get_or_404(ef_id)
    ef.category = request.form.get('category', ef.category)
    ef.activity_type = request.form.get('activity_type', ef.activity_type)
    factor_raw = request.form.get('factor', '').strip()
    if factor_raw:
        ef.factor = float(factor_raw)
    ef.unit = request.form.get('unit', ef.unit)
    ef.label = request.form.get('label', ef.label)
    ef.is_active = 'is_active' in request.form
    log_action('Emission factor updated', 'emission_factor', ef_id,
               f'{ef.category}/{ef.activity_type} = {ef.factor}')
    db.session.commit()
    flash('Emission factor updated.', 'success')
    return redirect(url_for('admin.emission_factors'))


@admin_bp.route('/emission-factors/<int:ef_id>/delete', methods=['POST'])
@admin_required
def delete_emission_factor(ef_id):
    ef = EmissionFactor.query.get_or_404(ef_id)
    log_action('Emission factor deleted', 'emission_factor', ef_id,
               f'{ef.category}/{ef.activity_type}')
    db.session.delete(ef)
    db.session.commit()
    flash('Emission factor deleted.', 'success')
    return redirect(url_for('admin.emission_factors'))


# ─── Recommendation CRUD ─────────────────────────────────────────────────────

@admin_bp.route('/recommendations', methods=['GET', 'POST'])
@admin_required
def recommendations():
    if request.method == 'POST':
        savings_raw = request.form.get('potential_savings_kg', '').strip()
        rec = Recommendation(
            category=request.form['category'],
            title=request.form['title'],
            description=request.form['description'],
            potential_savings_kg=float(savings_raw) if savings_raw else 0.0,
            difficulty=request.form.get('difficulty', 'easy'),
            icon=request.form.get('icon', '🌿'),
        )
        db.session.add(rec)
        log_action('Recommendation created', 'recommendation', None, rec.title)
        db.session.commit()
        flash('Recommendation added.', 'success')
        return redirect(url_for('admin.recommendations'))

    recs = Recommendation.query.order_by(Recommendation.category).all()
    return render_template('admin/recommendations.html', recommendations=recs)


@admin_bp.route('/recommendations/<int:rec_id>/edit', methods=['POST'])
@admin_required
def edit_recommendation(rec_id):
    rec = Recommendation.query.get_or_404(rec_id)
    rec.category = request.form.get('category', rec.category)
    rec.title = request.form.get('title', rec.title)
    rec.description = request.form.get('description', rec.description)
    savings_raw = request.form.get('potential_savings_kg', '').strip()
    if savings_raw:
        rec.potential_savings_kg = float(savings_raw)
    rec.difficulty = request.form.get('difficulty', rec.difficulty)
    rec.icon = request.form.get('icon', rec.icon)
    log_action('Recommendation updated', 'recommendation', rec_id, rec.title)
    db.session.commit()
    flash('Recommendation updated.', 'success')
    return redirect(url_for('admin.recommendations'))


@admin_bp.route('/recommendations/<int:rec_id>/delete', methods=['POST'])
@admin_required
def delete_recommendation(rec_id):
    rec = Recommendation.query.get_or_404(rec_id)
    log_action('Recommendation deleted', 'recommendation', rec_id, rec.title)
    db.session.delete(rec)
    db.session.commit()
    flash('Recommendation deleted.', 'success')
    return redirect(url_for('admin.recommendations'))


# ─── Challenge CRUD ───────────────────────────────────────────────────────────

@admin_bp.route('/challenges', methods=['GET', 'POST'])
@admin_required
def challenges():
    if request.method == 'POST':
        target_val_raw = request.form.get('target_value', '').strip()
        reward_pts_raw = request.form.get('reward_points', '').strip()
        ch = Challenge(
            title=request.form['title'],
            description=request.form['description'],
            category=request.form['category'],
            target_value=float(target_val_raw) if target_val_raw else None,
            target_unit=request.form.get('target_unit', ''),
            reward_points=int(reward_pts_raw) if reward_pts_raw else 10,
            start_date=date.fromisoformat(request.form['start_date']),
            end_date=date.fromisoformat(request.form['end_date']),
            status=request.form.get('status', 'draft'),
            icon=request.form.get('icon', 'ri-award-line'),
        )
        db.session.add(ch)
        log_action('Challenge created', 'challenge', None, ch.title)
        db.session.commit()
        flash('Challenge created.', 'success')
        return redirect(url_for('admin.challenges'))

    all_challenges = Challenge.query.order_by(Challenge.created_at.desc()).all()
    return render_template('admin/challenges.html', challenges=all_challenges)


@admin_bp.route('/challenges/<int:ch_id>/edit', methods=['POST'])
@admin_required
def edit_challenge(ch_id):
    ch = Challenge.query.get_or_404(ch_id)
    ch.title = request.form.get('title', ch.title)
    ch.description = request.form.get('description', ch.description)
    ch.category = request.form.get('category', ch.category)
    target_val_raw = request.form.get('target_value', '').strip()
    ch.target_value = float(target_val_raw) if target_val_raw else None
    ch.target_unit = request.form.get('target_unit', ch.target_unit)

    reward_pts_raw = request.form.get('reward_points', '').strip()
    if reward_pts_raw:
        ch.reward_points = int(reward_pts_raw)
    ch.status = request.form.get('status', ch.status)
    ch.icon = request.form.get('icon', ch.icon)
    if request.form.get('start_date'):
        ch.start_date = date.fromisoformat(request.form['start_date'])
    if request.form.get('end_date'):
        ch.end_date = date.fromisoformat(request.form['end_date'])
    log_action('Challenge updated', 'challenge', ch_id, ch.title)
    db.session.commit()
    flash('Challenge updated.', 'success')
    return redirect(url_for('admin.challenges'))


@admin_bp.route('/challenges/<int:ch_id>/delete', methods=['POST'])
@admin_required
def delete_challenge(ch_id):
    ch = Challenge.query.get_or_404(ch_id)
    log_action('Challenge deleted', 'challenge', ch_id, ch.title)
    db.session.delete(ch)
    db.session.commit()
    flash('Challenge deleted.', 'success')
    return redirect(url_for('admin.challenges'))


# ─── Notifications ────────────────────────────────────────────────────────────

@admin_bp.route('/notifications', methods=['GET', 'POST'])
@admin_required
def notifications():
    if request.method == 'POST':
        notif = Notification(
            title=request.form['title'],
            message=request.form['message'],
            type=request.form.get('type', 'announcement'),
            is_global=True,
            created_by=current_user.id,
        )
        db.session.add(notif)
        log_action('Notification sent', 'notification', None, notif.title)
        db.session.commit()
        flash('Notification sent to all users.', 'success')
        return redirect(url_for('admin.notifications'))

    all_notifs = Notification.query.order_by(Notification.created_at.desc()).all()
    return render_template('admin/notifications.html', notifications=all_notifs)


@admin_bp.route('/notifications/<int:notif_id>/delete', methods=['POST'])
@admin_required
def delete_notification(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    db.session.delete(notif)
    db.session.commit()
    flash('Notification deleted.', 'success')
    return redirect(url_for('admin.notifications'))


# ─── Analytics & Reports ──────────────────────────────────────────────────────

@admin_bp.route('/analytics')
@admin_required
def analytics():
    import json
    today = date.today()
    three_months_ago = today - timedelta(days=90)

    # User signups over time (last 90 days)
    signup_labels = []
    signup_data = []
    for i in range(90):
        d = three_months_ago + timedelta(days=i)
        signup_labels.append(d.strftime('%d %b'))
        count = User.query.filter(
            db.func.date(User.created_at) == d.isoformat()
        ).count()
        signup_data.append(count)

    # Top users by eco points
    top_users = User.query.order_by(User.eco_points.desc()).limit(10).all()
    top_labels = [u.username for u in top_users]
    top_points = [u.eco_points for u in top_users]

    # CO₂ per category
    cat_totals = {}
    for cat in ['transport', 'electricity', 'food', 'waste', 'shopping']:
        total = db.session.query(db.func.sum(Activity.carbon_kg)).filter(
            Activity.category == cat
        ).scalar() or 0
        cat_totals[cat] = round(total, 2)

    # Total CO₂ tracked over time (weekly aggregation)
    weekly_co2_labels = []
    weekly_co2_data = []
    for week in range(12):
        start = three_months_ago + timedelta(weeks=week)
        end = start + timedelta(days=6)
        weekly_co2_labels.append(start.strftime('%d %b'))
        total = db.session.query(db.func.sum(CarbonRecord.total_kg)).filter(
            CarbonRecord.date >= start, CarbonRecord.date <= end
        ).scalar() or 0
        weekly_co2_data.append(round(total, 2))

    # Summary stats
    total_users = User.query.count()
    total_co2 = db.session.query(db.func.sum(Activity.carbon_kg)).scalar() or 0
    total_goals = Goal.query.count()
    completed_goals = Goal.query.filter_by(status='completed').count()

    return render_template('admin/analytics.html',
        signup_labels=json.dumps(signup_labels),
        signup_data=json.dumps(signup_data),
        top_labels=json.dumps(top_labels),
        top_points=json.dumps(top_points),
        cat_totals=json.dumps(cat_totals),
        weekly_co2_labels=json.dumps(weekly_co2_labels),
        weekly_co2_data=json.dumps(weekly_co2_data),
        total_users=total_users,
        total_co2=round(total_co2, 2),
        total_goals=total_goals,
        completed_goals=completed_goals,
    )


@admin_bp.route('/analytics/export-users')
@admin_required
def export_users_csv():
    """Export user data as CSV."""
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(['ID', 'Username', 'Email', 'Full Name', 'Eco Points',
                     'Verified', 'Admin', 'Suspended', 'Created'])
    for u in User.query.order_by(User.id).all():
        writer.writerow([u.id, u.username, u.email, u.full_name or '',
                         u.eco_points, u.is_verified, u.is_admin,
                         u.is_suspended, u.created_at.strftime('%Y-%m-%d')])
    log_action('Exported users CSV')
    db.session.commit()
    output = si.getvalue()
    return Response(output, mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=ecotrack_users.csv'})


@admin_bp.route('/analytics/export-activities')
@admin_required
def export_activities_csv():
    """Export activity data as CSV."""
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(['ID', 'User', 'Category', 'Activity Type', 'Value',
                     'Unit', 'Carbon (kg)', 'Date', 'Notes'])
    for a in Activity.query.order_by(Activity.date.desc()).all():
        writer.writerow([a.id, a.user.username, a.category, a.activity_type,
                         a.value, a.unit, a.carbon_kg,
                         a.date.isoformat(), a.notes or ''])
    log_action('Exported activities CSV')
    db.session.commit()
    output = si.getvalue()
    return Response(output, mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=ecotrack_activities.csv'})
