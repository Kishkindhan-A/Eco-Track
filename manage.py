"""Offline administrator account provisioning and password recovery."""
import argparse
import getpass
from app import app
from models import db, User

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['create-admin', 'reset-password'])
    parser.add_argument('--email', required=True)
    parser.add_argument('--username', default='admin')
    args = parser.parse_args()
    password = getpass.getpass('New password (15-128 characters): ')
    if not 15 <= len(password) <= 128 or password != getpass.getpass('Confirm password: '):
        parser.error('Passwords must match and contain 15-128 characters')
    with app.app_context():
        user = User.query.filter_by(email=args.email.strip().lower()).first()
        if args.command == 'create-admin':
            if user:
                parser.error('Account already exists; use reset-password for recovery')
            user = User(username=args.username, email=args.email.strip().lower(),
                        is_admin=True, is_verified=True)
            db.session.add(user)
        elif not user:
            parser.error('Account not found')
        user.set_password(password)
        db.session.commit()
        print('Credentials updated. Password was not logged.')
