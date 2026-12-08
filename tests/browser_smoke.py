"""Real Chromium DOM smoke test for offline planner. Requires Playwright only for QA."""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.host_probes import HostBindings

html = root / 'interfaces/browser/SnowRealm-Factory.html'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(accept_downloads=True)
    requests=[]; errors=[]
    page.on('request', lambda r: requests.append(r.url))
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('dialog', lambda d: d.accept())
    page.set_content(html.read_text(encoding='utf-8'))
    assert page.locator('#planner').is_hidden();assert page.locator('#interface-language option').count()==15
    page.select_option('#interface-language','ja');page.click('#confirm-language');assert page.locator('#planner').is_visible();assert page.locator('#language').input_value()=='zh-TW';print('PASS first-language confirmation, separate product language')
    page.click('#text')
    def plan(): return json.loads(page.locator('#handover').input_value().split('\n\n',1)[1])
    assert plan()['mode']=='DISCOVER' and not plan()['production_authorized']; print('PASS discover, no production authority')
    page.fill('#idea','Market research'); page.click('#text'); assert plan()['mode']=='CREATE';print('PASS create')
    page.locator('#files').set_input_files({'name':'需求.md','mimeType':'text/markdown','buffer':b'# Plan\n<script>window.bad=1</script>'})
    page.click('#read');page.wait_for_function("document.getElementById('status').textContent.includes('已讀取')")
    assert page.evaluate('window.bad === undefined');page.click('#text');assert plan()['mode']=='REFERENCE_INTAKE' and len(plan()['documents'])==1;print('PASS MD input and inert preview')
    with page.expect_download() as d: page.click('#export')
    data=json.loads(Path(d.value.path()).read_text());assert data==plan();print('PASS JSON download matches text')
    page.click('#clear');page.click('#text');assert plan()['documents']==[];print('PASS clear')
    page.locator('#files').set_input_files({'name':'bad.md','mimeType':'text/markdown','buffer':b'x'*1048577});page.click('#read');page.wait_for_function("document.getElementById('status').textContent.includes('1 MiB')");print('PASS size limit')
    page.locator('#files').set_input_files({'name':'empty.md','mimeType':'text/markdown','buffer':b' '});page.click('#read');page.wait_for_function("document.getElementById('status').textContent.includes('空白')");print('PASS blank file rejected')
    page.locator('#draft').set_input_files({'name':'draft.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
    page.click('#restore');page.wait_for_function("document.getElementById('status').textContent.includes('草稿已恢復')");page.click('#text');assert plan()==data;print('PASS restore saved draft')
    bad=dict(data,production_authorized=True)
    page.locator('#draft').set_input_files({'name':'draft.json','mimeType':'application/json','buffer':json.dumps(bad).encode()});page.click('#restore');page.wait_for_function("document.getElementById('status').textContent.includes('權限不合法')");page.click('#text');assert plan()==data;print('PASS reject imported authority and retain draft')
    assert not errors,errors
    assert not any(u.startswith(('http:','https:')) for u in requests),requests;print('PASS no HTTP requests and no JavaScript errors')
    page.click('#probe');page.wait_for_function("document.getElementById('capabilities').textContent.includes('VERIFIED')")
    cap=json.loads(page.locator('#capabilities').inner_text());assert cap['scope']=='browser_page';assert cap['capabilities']['file_read']=='VERIFIED';assert cap['capabilities']['blob_url']=='VERIFIED';assert all(cap['capabilities'][k]=='UNKNOWN' for k in ['ai_host_tools','host_network','host_shell','host_python','download','persistent_storage','clipboard']);print('PASS scoped capability probes without host claims')
    mobile=browser.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True)
    mobile.set_content(html.read_text(encoding='utf-8'));mobile.click('#confirm-language');mobile.click('#probe');mobile.wait_for_function("document.getElementById('capabilities').textContent.includes('VERIFIED')")
    cap=json.loads(mobile.locator('#capabilities').inner_text());assert cap['touch_points']>0;assert mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth');assert mobile.locator('#probe').bounding_box()['height']>=44;print('PASS narrow touch viewport and target size (emulated)')
    def transfer(name, raw):
        with page.expect_download() as download:
            page.evaluate("""([name, bytes]) => {
                const url = URL.createObjectURL(new Blob([new Uint8Array(bytes)], {type:'application/zip'}));
                const a = document.createElement('a'); a.href=url; a.download=name;
                document.body.append(a); a.click(); a.remove();
            }""", [name, list(raw)])
        assert download.value.suggested_filename == name
        return Path(download.value.path()).read_bytes()
    bound = launch('other', confirmed_language='en', bindings=HostBindings(transfer=transfer))
    assert bound['capabilities']['archive_download']=='VERIFIED'
    assert bound['storage']=='archive' and bound['host_acceptance']=='NOT_RUN'
    print('PASS trusted adapter synthetic ZIP actual Chromium download and byte readback')
    browser.close()
