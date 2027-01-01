"""Optional real Chromium UI test. Requires Playwright and Chromium installed.
Run: python tests/browser_test.py
Set CHROMIUM_PATH when Chromium is not in PATH. Uses a temporary database.
"""
import os, pathlib, socket, subprocess, sys, tempfile, time, urllib.request, shutil
from playwright.sync_api import sync_playwright, expect
ROOT=pathlib.Path(__file__).resolve().parents[1]
passed=0
def check(label):
    global passed
    passed+=1;print('PASS:',label,flush=True)
def run():
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        env=dict(os.environ,SUPPORTFLOW_DB=str(pathlib.Path(tmp)/'browser.db'),PORT=str(port))
        p=subprocess.Popen([sys.executable,str(ROOT/'server.py')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                try:urllib.request.urlopen(url+'/api/health',timeout=.2).close();break
                except Exception:time.sleep(.1)
            else:raise RuntimeError('Could not start server')
            with sync_playwright() as w:
                executable=os.environ.get('CHROMIUM_PATH')
                if not executable:
                    bundled=w.chromium.executable_path
                    executable=bundled if pathlib.Path(bundled).is_file() else (shutil.which('chromium') or shutil.which('google-chrome'))
                browser=w.chromium.launch(headless=True,executable_path=executable,args=['--no-sandbox'])
                page=browser.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(10000)
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                def login(role):
                    page.locator('[data-demo="'+role+'"]').click()
                    expect(page.locator('.stat-val').first).to_be_visible()
                def logout():
                    page.locator('#logout').click();expect(page.locator('#login-form')).to_be_visible()
                def overview_total(n):expect(page.locator('.stat-val').first).to_have_text(str(n))
                def nav(name):page.locator('[data-page="'+name+'"]').click()
                def details(title):
                    page.get_by_role('row',name='Open '+title,exact=True).click()
                    expect(page.locator('.drawer-title')).to_have_text(title)
                page.goto(url+'/#team');expect(page.locator('#login-form')).to_be_visible()
                check('Direct private URL hash does not expose a dashboard before login')
                page.locator('#email').fill('customer@supportflow.demo');page.locator('#password').fill('wrongpassword');page.locator('#login-form button').click();expect(page.locator('#login-error')).to_contain_text('Incorrect email or password')
                check('Clear invalid login error')
                login('customer');overview_total(4)
                page.reload();overview_total(4)
                expect(page.locator('[data-page="team"]')).to_have_count(0)
                check('Customer login persists after refresh; admin controls hidden')
                nav('profile');page.locator('#profile-name').fill('Jamie Lee QA');page.locator('#profile-form button').click();expect(page.locator('#toast')).to_contain_text('Profile saved')
                page.reload();expect(page.locator('#profile-name')).to_have_value('Jamie Lee QA')
                check('View and edit profile through the actual UI; persists after reload')
                page.locator('#top-new').click();page.locator('#title').fill('UI Sprint 2 issue');page.locator('#description').fill('A real ticket from the browser integration test.');page.locator('#category').select_option('Technical');page.locator('#priority').select_option('High');page.locator('#ticket-form [type=submit]').click()
                expect(page.locator('.drawer-title')).to_have_text('UI Sprint 2 issue')
                check('Create ticket screen writes to backend and database')
                page.locator('#edit-ticket').click();page.locator('#title').fill('UI Sprint 2 updated issue');page.locator('#ticket-form [type=submit]').click();expect(page.locator('.drawer-title')).to_have_text('UI Sprint 2 updated issue')
                check('Edit ticket from detail drawer')
                page.locator('#reply').fill('First browser reply');page.locator('#message-form button').click();expect(page.locator('.message')).to_contain_text('First browser reply')
                page.get_by_role('button',name='Edit reply').click();page.locator('#edit-body').fill('Updated browser reply');page.locator('#edit-reply-form [type=submit]').click();expect(page.locator('.message')).to_contain_text('Updated browser reply')
                page.get_by_role('button',name='Delete reply').click();expect(page.locator('#delete-form')).to_be_visible();page.locator('#cancel').click();expect(page.locator('.message')).to_contain_text('Updated browser reply')
                page.get_by_role('button',name='Delete reply').click();page.locator('#delete-form [type=submit]').click();expect(page.locator('.message')).to_have_count(0)
                check('Reply create, update, delete and cancel-delete confirmation')
                page.locator('#modal-close').click();nav('overview');overview_total(5)
                nav('tickets');page.locator('#q').fill('Sprint 2 updated');page.locator('#status-filter').select_option('Open');page.locator('#priority-filter').select_option('High');expect(page.locator('[data-ticket]')).to_have_count(1);expect(page.locator('.ticket-title')).to_have_text('UI Sprint 2 updated issue')
                page.locator('#priority-filter').select_option('Low');expect(page.get_by_text('No tickets found')).to_be_visible()
                check('Search and two combined filters hit backend; empty results correctly shown')
                logout();login('admin');overview_total(21)
                nav('tickets');page.locator('#q').fill('UI Sprint 2 updated issue');expect(page.locator('[data-ticket]')).to_have_count(1);details('UI Sprint 2 updated issue')
                page.locator('#assign-ticket').click();page.locator('#agent-id').select_option('2');page.locator('#assignment-notes').fill('Browser assignment QA');page.locator('#assignment-form [type=submit]').click();expect(page.locator('.drawer-card').nth(1)).to_contain_text('Sara Khan')
                page.locator('#modal-close').click();nav('assignments');expect(page.get_by_text('Browser assignment QA')).to_be_visible()
                check('Admin creates assignment; assignment page lists the saved record')
                logout();login('agent');nav('tickets');expect(page.get_by_text('UI Sprint 2 updated issue')).to_be_visible();details('UI Sprint 2 updated issue')
                expect(page.locator('#delete-ticket')).to_have_count(0);expect(page.locator('#assign-ticket')).to_have_count(0)
                page.locator('#d-status').select_option('In progress');page.locator('#status-form button').click();expect(page.locator('.drawer-card').first).to_contain_text('In progress')
                page.locator('#modal-close').click();logout();login('admin');nav('tickets');page.locator('#q').fill('UI Sprint 2 updated issue');expect(page.locator('[data-ticket]')).to_have_count(1);details('UI Sprint 2 updated issue')
                page.locator('#assign-ticket').click();page.locator('#agent-id').select_option('3');page.locator('#assignment-form [type=submit]').click();expect(page.locator('.drawer-card').nth(1)).to_contain_text('Omar Ali')
                check('Agent sees only assigned ticket, can update status; admin can reassign')
                page.locator('#modal-close').click();logout();login('agent');nav('tickets');expect(page.get_by_text('UI Sprint 2 updated issue')).to_have_count(0)
                check('Reassignment removes ticket from former agent UI')
                logout();login('admin');nav('tickets');page.locator('#q').fill('UI Sprint 2 updated issue');expect(page.locator('[data-ticket]')).to_have_count(1);details('UI Sprint 2 updated issue')
                page.locator('#remove-assignment').click();expect(page.locator('#delete-form')).to_be_visible();page.locator('#delete-form [type=submit]').click();expect(page.locator('.drawer-card').nth(1)).to_contain_text('Not assigned yet')
                check('Remove assignment after explicit confirmation')
                page.locator('#delete-ticket').click();page.locator('#cancel').click();expect(page.locator('.drawer-title')).to_have_text('UI Sprint 2 updated issue')
                page.locator('#delete-ticket').click();page.locator('#delete-form [type=submit]').click();expect(page.locator('#modal .drawer')).to_have_count(0);expect(page.get_by_text('No tickets found')).to_be_visible();nav('overview');overview_total(20)
                check('Delete ticket confirmation/cancel and database-derived dashboard refresh')
                page.set_viewport_size({'width':393,'height':852})
                expect(page.locator('#mobile')).to_be_visible();page.locator('#mobile').click();expect(page.locator('#sidebar')).to_have_class('sidebar visible')
                check('Responsive mobile navigation works at 393px')
                logout();page.reload();expect(page.locator('#login-form')).to_be_visible()
                check('Logout survives refresh and prevents private pages')
                assert not errors,errors
                check('No uncaught JavaScript exceptions during browser workflow')
                browser.close()
                print(f'ALL {passed} BROWSER CHECKS PASSED',flush=True)
        finally:p.terminate();p.wait(timeout=10)
if __name__=='__main__':run()
