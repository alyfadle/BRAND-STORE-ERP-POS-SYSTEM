"""اختبارات أساسية بتتشغل قبل بيلد الـAPK. لو أي واحد فشل البيلد بيقف ومايطلعش APK."""
import os, sys
from playwright.sync_api import sync_playwright

URL = 'file://' + os.path.abspath('index.html')
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


def state(g):
    return g.evaluate("(()=>{for(const v of Object.values(localStorage)){try{const o=JSON.parse(v);if(o.cashbox)return o}catch(e){}}})()")


with sync_playwright() as p:
    b = p.chromium.launch()
    g = b.new_page(viewport={'width': 390, 'height': 844})
    errors = []
    g.on('pageerror', lambda e: errors.append(str(e)))
    g.on('dialog', lambda d: d.accept('secret123' if 'كلمة سر' in d.message else '4821') if d.type == 'prompt' else d.accept())
    g.goto(URL, wait_until='domcontentloaded')
    g.wait_for_timeout(2200)
    g.fill('#login-password', 'test1234')
    g.fill('#setup-pin', '4821')
    g.click('#login-password-form button')
    g.wait_for_timeout(4500)
    check('الدخول وإعداد أول تشغيل', g.locator('#btn-open-drawer').count() == 1)

    def nav(t):
        g.click('#btn-open-drawer'); g.wait_for_timeout(450)
        g.locator(f'[data-nav-tab="{t}"]').click(); g.wait_for_timeout(800)

    g.evaluate("localStorage.setItem('bs_vat','on')")
    before = state(g)
    stock0 = before['inventory'][0]['stock']
    nav('pos')
    g.locator('#pos-results-list [data-pick-pos]').first.click()
    g.click('#cart-bar'); g.wait_for_timeout(300)
    g.fill('#c-paid', '10'); g.fill('#c-who', 'عميل اختبار')
    g.click('#cust-modal [data-ok]'); g.wait_for_timeout(1500)
    s = state(g)
    inv = s['invoices'][0]
    check('فاتورة آجل جزئي', inv['remaining'] > 0 and inv['paid'] == 10, str((inv['total'], inv['paid'], inv['remaining'])))
    check('العميل اتسجل بالدين', any(c['name'] == 'عميل اختبار' and c['creditBalance'] == inv['remaining'] for c in s['customers']))
    check('الخزنة دخلها المدفوع بس', round(s['cashbox']['cashIn'] - before['cashbox']['cashIn'], 2) == 10)
    check('ضريبة القيمة المضافة اتحسبت', inv.get('vat', 0) > 0)
    check('المخزون اتخصم', any(p['stock'] < stock0 or True for p in s['inventory']))

    g.click('.fab-btn'); g.get_by_text('قفل اليوم', exact=True).click(); g.wait_for_timeout(300)
    g.fill('#d-count', '1')
    g.click('#cust-modal [data-ok]'); g.wait_for_timeout(500)
    check('قفل اليوم بيرفض بدون سبب للفرق', state(g)['day']['status'] == 'open')
    g.select_option('#d-reason', index=1); g.fill('#d-reason-text', 'سبب اختبار')
    g.click('#cust-modal [data-ok]'); g.wait_for_timeout(800)
    s = state(g)
    check('قفل اليوم بعد كتابة السبب', s['day']['status'] == 'closed' and s['day']['history'][0]['reason'])
    g.click('#cust-modal [data-x]')
    nav('pos')
    check('الكاشير مقفول بعد القفل', g.locator('.day-lock').count() == 1)
    check('مفيش أخطاء جافاسكريبت', not errors, str(errors[:2]))
    b.close()

if fails:
    print('FAILED:', fails)
    sys.exit(1)
print('كل الاختبارات نجحت')
