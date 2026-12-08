"""Real Chromium DOM smoke test for offline planner. Requires Playwright only for QA."""
import json
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.host_probes import HostBindings
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.protocol import dispatch
from snowrealm_factory.tasks import evidence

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
    page.select_option('#interface-language','ja');page.click('#confirm-language');assert page.locator('#planner').is_visible();assert page.locator('#language').input_value()=='zh-TW';assert page.locator('html').get_attribute('lang')=='ja';print('PASS first-language confirmation, separate product language')
    page.click('#change-language');page.select_option('#interface-language','zh-TW');page.click('#confirm-language')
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
    with tempfile.TemporaryDirectory() as tmp:
        directory=Path(tmp);service=IntakeService(directory);service.store.create('fixture')
        (directory/'brief.md').write_text('Plan',encoding='utf-8')
        service.import_documents('fixture',directory,['brief.md'])
        service.review('fixture',[dict(id='R001',kind='requirement',text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])],
                       [dict(id='S00-T001',title='Plan <script>window.ledgerBad=1</script>',acceptance='Review',depends_on=[],status='TODO')],expected_revision=0)
        job=service.store.directory('fixture');(job/'result.txt').write_text('synthetic')
        data=service._read(job);data['tasks'][0].update(status='PASS',evidence=evidence(job,'result.txt','0.2.0'));service._save(job,data)
        record=dispatch(service,dict(version=1,request_id='qa-ledger',operation='job.ledger',job_id='fixture'),authorize=lambda *_:True)
        assert record['ok']
        def ledger_input(value):
            page.locator('#ledger-file').set_input_files({'name':'ledger.json','mimeType':'application/json','buffer':json.dumps(value).encode()})
            page.click('#ledger-read')
        ledger_input(record);page.wait_for_function("document.getElementById('ledger-status').textContent.includes('歷史快照')")
        assert json.loads(page.locator('#ledger-preview').inner_text())==record['result']
        assert page.evaluate('window.ledgerBad === undefined')
        forged={**record,'result':{**record['result'],'production_authorized':True}}
        ledger_input(forged);page.wait_for_function("document.getElementById('ledger-status').textContent.includes('拒絕匯入')")
        assert json.loads(page.locator('#ledger-preview').inner_text())==record['result']
        page.click('#ledger-clear');assert page.locator('#ledger-preview').inner_text()==''
        print('PASS actual core ledger snapshot display, inert evidence, forged authority rejected')
    assert not errors,errors
    assert not any(u.startswith(('http:','https:')) for u in requests),requests;print('PASS no HTTP requests and no JavaScript errors')
    page.click('#probe');page.wait_for_function("document.getElementById('capabilities').textContent.includes('VERIFIED')")
    cap=json.loads(page.locator('#capabilities').inner_text());assert cap['scope']=='browser_page';assert cap['capabilities']['file_read']=='VERIFIED';assert cap['capabilities']['blob_url']=='VERIFIED';assert all(cap['capabilities'][k]=='UNKNOWN' for k in ['ai_host_tools','host_network','host_shell','host_python','download','persistent_storage','clipboard']);print('PASS scoped capability probes without host claims')
    mobile=browser.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True)
    mobile.set_content(html.read_text(encoding='utf-8'));mobile.click('#confirm-language');mobile.click('#probe');mobile.wait_for_function("document.getElementById('capabilities').textContent.includes('VERIFIED')")
    cap=json.loads(mobile.locator('#capabilities').inner_text());assert cap['touch_points']>0;assert mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth');assert mobile.locator('#probe').bounding_box()['height']>=44;print('PASS narrow touch viewport and target size (emulated)')
    from snowrealm_factory.locales import LANGUAGES
    mobile.fill('#idea','Preserve this draft')
    mobile.select_option('#language','de')
    for lang in LANGUAGES:
        mobile.click('#change-language')
        mobile.select_option('#interface-language',lang);mobile.click('#confirm-language')
        assert mobile.locator('html').get_attribute('lang')==lang
        assert mobile.evaluate('getComputedStyle(document.documentElement).direction')==('rtl' if lang=='ar' else 'ltr')
        assert mobile.locator('#language').input_value()=='de'
        assert mobile.locator('#idea').input_value()=='Preserve this draft'
        assert mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        for button in mobile.locator('#planner button').all():
            assert button.bounding_box()['height']>=44
    mobile.select_option('#language','ar')
    mobile.on('dialog',lambda dialog:dialog.accept())
    mobile.click('#text');assert json.loads(mobile.locator('#handover').input_value().split('\n\n',1)[1])['language']=='ar'
    print('PASS fifteen browser locales, actual RTL direction, mobile targets and draft-preserving language switch')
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
