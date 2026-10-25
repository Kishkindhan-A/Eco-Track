"""Playwright smoke test using an isolated temporary database. Run from the project root."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect


def main():
    root = Path(__file__).resolve().parents[1]
    output = root / 'artifacts'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        password = secrets.token_urlsafe(24)
        env = dict(os.environ, APP_ENV='development', SECRET_KEY=secrets.token_hex(32),
                   ADMIN_EMAIL='browser@example.com', ADMIN_USERNAME='browseradmin', ADMIN_PASSWORD=password,
                   DATABASE_URL='sqlite:///' + (Path(temp) / 'browser.db').as_posix())
        process = subprocess.Popen([sys.executable, '-m', 'flask', '--app', 'app', 'run', '--port', '5001'],
                                   cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            base = 'http://127.0.0.1:5001'
            for _ in range(100):
                try:
                    urllib.request.urlopen(base, timeout=1)
                    break
                except OSError:
                    if process.poll() is not None:
                        raise RuntimeError('Browser test server failed to start')
                    time.sleep(.2)
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={'width':1440, 'height':1000})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base, wait_until='networkidle')
                expect(page.get_by_role('heading', name='Small steps. Lasting impact.')).to_be_visible()
                page.locator('#estimate-form button').click()
                expect(page.locator('#estimate-result')).to_contain_text('2.10 kg CO2')
                page.screenshot(path=str(output / 'landing-desktop.png'), full_page=True)
                page.goto(base + '/login', wait_until='networkidle')
                page.locator('#username').fill('browseradmin')
                page.locator('#password').fill(password)
                page.get_by_role('button', name='Show password').click()
                expect(page.locator('#password')).to_have_attribute('type','text')
                page.get_by_role('button', name='Hide password').click()
                page.locator('#login-submit-btn').click()
                page.wait_for_url('**/dashboard')
                page.wait_for_load_state('networkidle')
                page.screenshot(path=str(output / 'dashboard-desktop.png'), full_page=True)
                page.get_by_role('link', name='+ Add activity', exact=True).click()
                page.locator('#activity_type').select_option('car_petrol')
                page.locator('#value').fill('10')
                page.locator('#notes').fill('<img src=x onerror=alert(1)>')
                page.locator('#calc-submit-btn').click()
                expect(page.locator('#result-card')).to_be_visible()
                expect(page.locator('#result-carbon')).to_have_text('2.10')
                expect(page.locator('#activity-list')).to_contain_text('<img src=x onerror=alert(1)>')
                assert page.locator('#activity-list img').count() == 0, 'Activity notes must be escaped'
                page.screenshot(path=str(output / 'calculator-desktop.png'), full_page=True)
                page.goto(base + '/dashboard', wait_until='networkidle')
                with page.expect_download() as info:
                    page.get_by_role('link', name='Download my data').click()
                csv_path = info.value.path()
                assert 'car_petrol' in Path(csv_path).read_text()
                page.goto(base + '/calculator', wait_until='networkidle')
                page.on('dialog', lambda dialog: dialog.accept())
                page.locator('.activity-delete').first.click()
                expect(page.locator('.activity-item')).to_have_count(0)
                page.goto(base + '/goals', wait_until='networkidle')
                page.locator('#goal-title').fill('Take the train this week')
                page.locator('#target-reduction').fill('10')
                page.locator('#create-goal-btn').click()
                expect(page.locator('body')).to_contain_text('Take the train this week')
                for path in ['/challenges','/progress','/recommendations','/profile','/leaderboard','/admin/']:
                    response = page.goto(base + path, wait_until='networkidle')
                    assert response.status == 200, path
                page.set_viewport_size({'width':390,'height':844})
                page.goto(base + '/dashboard', wait_until='networkidle')
                assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
                page.screenshot(path=str(output / 'dashboard-mobile.png'), full_page=True)
                page.locator('#nav-toggle').click()
                expect(page.get_by_role('link', name='Calculator', exact=True)).to_be_visible()
                page.get_by_role('link', name='Calculator', exact=True).click()
                expect(page.locator('#calc-submit-btn')).to_be_visible()
                page.context.clear_cookies()
                page.goto(base, wait_until='networkidle')
                assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
                page.screenshot(path=str(output / 'landing-mobile.png'), full_page=True)
                assert not errors, errors
                browser.close()
            print('Playwright passed: landing, estimate, login, password toggle, activity create/delete, escaping, CSV export, goal creation, main pages, and mobile navigation. No JavaScript errors.')
        finally:
            process.terminate()
            process.wait(timeout=15)

if __name__ == '__main__':
    main()
