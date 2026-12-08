"""Version-bound seller materials and optional, explicitly approved private draft staging."""
import copy
import io
import re
import zipfile
from pathlib import Path
from . import licensing
from .acceptance import evaluate, plan_cases
from .benchmark import digest_bytes
from .commercial_delivery import listing_preview, verify_package
from .intake_service import digest
from .locales import choose
from .presentation import direction
from .portable import _check_private_text, _check_private_values
from .product_artifacts import _read_version
from .planning_gate import scope_approved, scope_digest
from .rights_review import review
from .quality import _evidence
from .bootstrap import load_preferences
from .github_handover import _repository_name, _private_info

# Common operational documentation, not a translation of product-specific prose.
GUIDES = {
    'en': ('Install: verify the ZIP hash, then extract to a new folder. Read SKILL.md and use your host’s documented project or upload route.', 'Operate: select your language, check available tools, and start with an included example. Approve actions before execution.', 'Troubleshoot: if activation fails, check the folder name, duplicate skills, host permissions and supported version. Use manual text/file mode if needed.', 'If execution, rights or review are missing, stop and record NOT_RUN or BLOCKED. Do not claim success.'),
    'zh-TW': ('安裝：核對 ZIP 雜湊後解壓至新資料夾，閱讀 SKILL.md，依宿主官方文件選擇專案安裝或上傳。', '操作：選擇語言、確認工具能力，先執行隨附範例；實際操作前確認授權。', '排錯：未觸發時檢查資料夾名稱、重複技能、宿主權限與支援版本；必要時使用手動文字或檔案模式。', '缺少執行能力、權利或評審時停止，記錄 NOT_RUN 或 BLOCKED，不可宣稱成功。'),
    'zh-CN': ('安装：核对 ZIP 哈希后解压至新文件夹，阅读 SKILL.md，按宿主官方文档选择项目安装或上传。', '操作：选择语言、确认工具能力，先运行附带示例；实际操作前确认授权。', '排错：未触发时检查文件夹名称、重复技能、宿主权限与支持版本；必要时使用手动文本或文件模式。', '缺少执行能力、权利或评审时停止，记录 NOT_RUN 或 BLOCKED，不得声称成功。'),
    'ja': ('インストール：ZIP のハッシュを確認し、新しいフォルダーに展開します。SKILL.md を読み、ホストの公式手順で配置またはアップロードします。', '操作：言語を選択し、利用可能なツールを確認して、同梱の例から始めます。実行前に承認してください。', 'トラブル対処：起動しない場合はフォルダー名、重複、権限、対応バージョンを確認し、必要なら手動のテキスト・ファイル方式を使います。', '実行環境、権利、審査が不足する場合は停止し、NOT_RUN または BLOCKED と記録します。'),
    'ko': ('설치: ZIP 해시를 확인하고 새 폴더에 압축을 풉니다. SKILL.md를 읽고 호스트의 공식 설치 또는 업로드 절차를 따릅니다.', '사용: 언어와 사용 가능한 도구를 확인하고 포함된 예제로 시작합니다. 실행 전에 승인하세요.', '문제 해결: 활성화되지 않으면 폴더 이름, 중복 스킬, 권한 및 지원 버전을 확인합니다. 필요하면 수동 텍스트 또는 파일 모드를 사용합니다.', '실행 환경, 권리 또는 검토가 부족하면 중지하고 NOT_RUN 또는 BLOCKED로 기록합니다.'),
    'es': ('Instalación: verifica el hash del ZIP, extrae en una carpeta nueva y lee SKILL.md. Sigue la ruta oficial del anfitrión.', 'Uso: elige el idioma, comprueba las herramientas y empieza con un ejemplo incluido. Autoriza las acciones antes de ejecutarlas.', 'Solución de problemas: revisa el nombre de carpeta, duplicados, permisos y versiones compatibles. Usa texto o archivos manuales si hace falta.', 'Si faltan herramientas, derechos o revisión, detente y registra NOT_RUN o BLOCKED.'),
    'pt': ('Instalação: confira o hash do ZIP, extraia em uma pasta nova e leia SKILL.md. Siga a instalação ou o envio documentado pelo host.', 'Uso: escolha o idioma, confira as ferramentas e comece pelo exemplo incluído. Autorize antes de executar.', 'Solução de problemas: verifique a pasta, duplicatas, permissões e versões compatíveis; use texto ou arquivos manuais se necessário.', 'Se faltarem execução, direitos ou revisão, pare e registre NOT_RUN ou BLOCKED.'),
    'fr': ('Installation : vérifiez le hachage du ZIP, extrayez-le dans un nouveau dossier et lisez SKILL.md. Suivez la procédure officielle de votre hôte.', 'Utilisation : choisissez la langue, vérifiez les outils et commencez par un exemple fourni. Autorisez les actions avant exécution.', 'Dépannage : contrôlez le nom du dossier, les doublons, les autorisations et les versions prises en charge. Utilisez le mode texte ou fichier manuel au besoin.', 'Si les moyens, les droits ou la validation manquent, arrêtez et notez NOT_RUN ou BLOCKED.'),
    'de': ('Installation: ZIP-Hash prüfen, in einen neuen Ordner entpacken und SKILL.md lesen. Offizielle Installations- oder Upload-Anleitung des Hosts nutzen.', 'Bedienung: Sprache und verfügbare Werkzeuge prüfen, mit einem Beispiel beginnen und Aktionen vor der Ausführung genehmigen.', 'Fehlerbehebung: Ordnernamen, doppelte Skills, Rechte und unterstützte Version prüfen. Bei Bedarf manuellen Text- oder Dateimodus nutzen.', 'Fehlen Ausführung, Rechte oder Prüfung, anhalten und NOT_RUN oder BLOCKED vermerken.'),
    'id': ('Instalasi: periksa hash ZIP, ekstrak ke folder baru, baca SKILL.md, lalu ikuti panduan pemasangan atau unggahan resmi host.', 'Penggunaan: pilih bahasa, periksa alat yang tersedia, mulai dari contoh bawaan, dan setujui tindakan sebelum dijalankan.', 'Pemecahan masalah: periksa nama folder, skill ganda, izin, dan versi yang didukung. Gunakan teks atau berkas manual bila perlu.', 'Jika kemampuan, hak, atau peninjauan tidak tersedia, hentikan dan catat NOT_RUN atau BLOCKED.'),
    'vi': ('Cài đặt: kiểm tra mã băm ZIP, giải nén vào thư mục mới, đọc SKILL.md và làm theo hướng dẫn chính thức của máy chủ.', 'Sử dụng: chọn ngôn ngữ, kiểm tra công cụ, bắt đầu bằng ví dụ đi kèm và phê duyệt trước khi thực thi.', 'Khắc phục: kiểm tra tên thư mục, kỹ năng trùng lặp, quyền và phiên bản hỗ trợ; dùng chế độ văn bản hoặc tệp thủ công nếu cần.', 'Nếu thiếu khả năng thực thi, quyền hoặc đánh giá, hãy dừng và ghi NOT_RUN hoặc BLOCKED.'),
    'th': ('ติดตั้ง: ตรวจสอบแฮช ZIP แตกไฟล์ในโฟลเดอร์ใหม่ อ่าน SKILL.md แล้วทำตามคู่มืออย่างเป็นทางการของโฮสต์', 'ใช้งาน: เลือกภาษา ตรวจสอบเครื่องมือ เริ่มจากตัวอย่างที่ให้มา และอนุมัติก่อนดำเนินการ', 'แก้ปัญหา: ตรวจชื่อโฟลเดอร์ สกิลซ้ำ สิทธิ์ และเวอร์ชันที่รองรับ ใช้โหมดข้อความหรือไฟล์ด้วยตนเองหากจำเป็น', 'หากขาดสิทธิ์ เครื่องมือ หรือการตรวจสอบ ให้หยุดและบันทึก NOT_RUN หรือ BLOCKED'),
    'hi': ('स्थापना: ZIP हैश जाँचें, नए फ़ोल्डर में निकालें, SKILL.md पढ़ें और होस्ट के आधिकारिक निर्देश अपनाएँ।', 'उपयोग: भाषा चुनें, उपलब्ध टूल जाँचें, दिए गए उदाहरण से शुरू करें और कार्रवाई से पहले अनुमति दें।', 'समस्या समाधान: फ़ोल्डर नाम, डुप्लिकेट स्किल, अनुमतियाँ और समर्थित संस्करण जाँचें; ज़रूरत पर मैनुअल टेक्स्ट या फ़ाइल मोड अपनाएँ।', 'क्षमता, अधिकार या समीक्षा न मिलने पर रुकें और NOT_RUN या BLOCKED दर्ज करें।'),
    'ar': ('التثبيت: تحقق من بصمة ZIP، وفكّه في مجلد جديد، واقرأ SKILL.md واتبع تعليمات المضيف الرسمية.', 'الاستخدام: اختر اللغة، وتحقق من الأدوات، وابدأ بمثال مرفق. وافق على الإجراءات قبل تنفيذها.', 'حل المشكلات: تحقق من اسم المجلد والمهارات المكررة والأذونات والإصدار المدعوم. استخدم النص أو الملفات يدوياً عند الحاجة.', 'عند غياب الإمكانية أو الحقوق أو المراجعة، توقف وسجّل NOT_RUN أو BLOCKED.'),
    'ru': ('Установка: проверьте хеш ZIP, распакуйте в новую папку, прочитайте SKILL.md и следуйте официальной инструкции хоста.', 'Работа: выберите язык, проверьте инструменты, начните с примера и подтвердите действия до выполнения.', 'Устранение ошибок: проверьте имя папки, дубликаты навыков, права и поддерживаемую версию; при необходимости используйте ручной текстовый режим или файлы.', 'При отсутствии возможностей, прав или проверки остановитесь и запишите NOT_RUN или BLOCKED.'),
}

PLATFORMS = {
    'itch.io': ('REVIEW_CATEGORY_AND_ACCOUNT', 'https://itch.io/docs/creators/quality-guidelines', 'https://itch.io/docs/creators/access-control', 'Create a Draft project; select accurate tool category, language, AI disclosure and metadata; upload the approved buyer ZIP directly; verify download and account payout eligibility before publishing.'),
    'gumroad': ('ASK_PLATFORM_BEFORE_LISTING', 'https://gumroad.com/prohibited', 'https://gumroad.com/help', 'AI services are a prohibited category; obtain written product-category clarification before listing a downloadable skill. If eligible, prepare product, upload the approved file, disclose host requirements and refund terms, preview before publishing.'),
    'lemon-squeezy': ('NO_NEW_STORE_WIND_DOWN', 'https://docs.lemonsqueezy.com/migration', 'https://docs.lemonsqueezy.com/help/getting-started/activate-your-store', 'New sign-ups stopped 2026-11-16; transactions end 2027-03-31. Do not recommend a new store; existing merchants need a migration plan.'),
}


def guide(language):
    choose(language)
    return {'language':language, 'direction':direction(language), 'steps':list(GUIDES[language]),
            'markdown':'# SnowRealm Skill Factory\n\n'+'\n\n'.join(GUIDES[language])+'\n',
            'product_prose':'THREE_AUTHORED_LANGUAGES_SEPARATE', 'host_acceptance':'NOT_RUN', 'release_authorized':False}


def marketplace(platform):
    if platform not in PLATFORMS: raise ValueError('unknown marketplace')
    status, policy, help_url, steps = PLATFORMS[platform]
    return {'platform':platform, 'status':status, 'observed_on':'2026-12-09', 'sources':[policy,help_url],
            'instructions':steps, 'account_eligibility':'NOT_VERIFIED', 'recheck_before_listing':True,
            'publication_authorized':False, 'release_authorized':False}


def materials(service, job, version, inventory, observations, details, language, platform, *, public_examples=None, license_path=None):
    """Generate separate seller draft materials from current observed evidence, not claimed scores."""
    licensing.require('package',license_path)
    docs = guide(language); market = marketplace(platform)
    rights = review(service,job,version,inventory)
    functional = evaluate(service,job,version,observations,license_path=license_path)
    listing = listing_preview(service,job,version,details,license_path=license_path)
    suite = plan_cases(service,job,version)
    if public_examples is None: public_examples=[]
    if not isinstance(public_examples,list) or len(public_examples)>5 or any(not isinstance(x,str) for x in public_examples) or len(set(public_examples))!=len(public_examples): raise ValueError('invalid explicit demo selection')
    directory = service.store.directory(job)
    with service.store.locked(directory):
        manifest,payload = _read_version(directory,version)
        plan=service._read(directory); identity=digest(manifest)
        if not scope_approved(plan) or manifest['scope_sha256']!=scope_digest(plan) or any(r.get('manifest_sha256',r.get('product_manifest_sha256'))!=identity for r in (rights,functional,listing,suite)):
            raise ValueError('materials version changed')
        if suite['suite_sha256']!=functional['suite_sha256']:
            raise ValueError('materials evidence changed')
        for e in list(rights['rights']['evidence'].values())+[r['evidence'] for r in functional['results'] if r['evidence']]:
            if _evidence(directory,e['path'],version+'@'+identity)!=e: raise ValueError('materials evidence changed')
        buyer={n:v for n,v in payload.items() if not n.startswith('tests/')}
        docs['product_guides']=[n for n in sorted(buyer) if n.startswith('locales/') and n.endswith('/GUIDE.md')]
        declarations=[{'file':x['path'],'origin':x['origin'],'terms':x['license'],'source':x['source'],'status':x['status']} for x in inventory['entries']]
        license_text=buyer.get('LICENSE.md',b'').decode('utf-8')
        notices=buyer.get('references/THIRD_PARTY_NOTICES.md',b'').decode('utf-8')
        for raw in (license_text,notices): _check_private_text(raw.encode('utf-8'))
        cases={c['id']:c for c in suite['cases']}; rows={r['id']:r for r in functional['results']}
        selected=[]
        for cid in public_examples:
            if cid not in cases or rows[cid]['status']!='PASS': raise ValueError('demonstration requires a matched observed case')
            e=rows[cid]['evidence']; raw=(directory/e['path']).read_bytes()
            if digest_bytes(raw)!=e['sha256'] or len(raw)>16384 or len(cases[cid]['input'].encode('utf-8'))>16384: raise ValueError('demo evidence changed or too large')
            _check_private_text(raw);_check_private_text(cases[cid]['input'])
            selected.append({'case_id':cid,'input':cases[cid]['input'],'actual_output':raw.decode('utf-8'),'sha256':e['sha256'],'basis':'EXPLICIT_SELLER_SELECTION_REVIEW_BEFORE_PUBLICATION'})
        result={'protocol':'SRF-COMMERCIAL-MATERIALS/1','version':version,'manifest_sha256':identity,
                'guide':docs,'license':{'text':license_text,'third_party_notices':notices,'declarations':declarations,
                'blockers':rights['blockers']+([] if license_text else ['LICENSE_DOCUMENT_REQUIRED']), 'legal_verification':'NOT_RUN'},
                'demonstration':{'case_results':[{'id':r['id'],'status':r['status'],'output_sha256':r['evidence']['sha256'] if r['evidence'] else None} for r in functional['results']],
                'counts':functional['counts'],'status':functional['status'],'basis':'RECORDED_OUTPUTS_EXTERNAL_UNVERIFIED','suite_sha256':suite['suite_sha256'],
                'raw_inputs_outputs_included':bool(selected),'selected_examples':selected,'sample_files':[n for n in sorted(buyer) if n.startswith('examples/')]},
                'listing':listing,'marketplace':market,'readiness':'SELLER_DRAFT_ONLY','release_authorized':False,'publication_authorized':False}
        _check_private_values(result)
        _check_private_text(licensing.canonical(result))
        licensing.require('package',license_path)
    return {**result,'materials_sha256':digest(result)}


def github_draft(service, job, version, inventory, envelope, key_path, fingerprint, archive, repository, commit, *, quality, adapter=None, expected_sha256=None, confirm=None, license_path=None):
    """Optional private draft staging via a trusted host. Never publish or overwrite."""
    from .release import preview
    from .catalog import Catalog
    licensing.require('package',license_path)
    _repository_name(repository)
    if not isinstance(commit,str) or not re.fullmatch(r'[a-f0-9]{40}',commit): raise ValueError('full commit required')
    archive=Path(archive)
    if archive.is_symlink() or not archive.name.endswith('-RELEASE.zip') or archive.resolve().is_relative_to(service.store.root): raise ValueError('approved external archive required')
    def current():
        licensing.require('package',license_path)
        p=preview(service,job,version,inventory,envelope,key_path,fingerprint,quality=quality,license_path=license_path)
        if p['blockers']: raise PermissionError('release blocked')
        checked=verify_package(archive,expected_version=version,expected_kind='buyer')
        if checked['status']!='OWNER_APPROVED_LOCAL_RELEASE': raise PermissionError('not a release archive')
        with archive.open('rb') as f: raw=f.read(4*1048576+262145)
        if digest_bytes(raw)!=checked['archive_sha256']: raise ValueError('archive changed')
        with service.store.locked(service.store.directory(job)):
            manifest,payload=_read_version(service.store.directory(job),version)
            plan=service._read(service.store.directory(job))
            if not scope_approved(plan) or manifest['scope_sha256']!=scope_digest(plan): raise ValueError('release scope changed')
            buyer={k:v for k,v in payload.items() if not k.startswith('tests/')}
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if set(z.namelist())!=set(buyer)|{'manifest.json'} or any(z.read(k)!=v for k,v in buyer.items()): raise ValueError('archive does not match reviewed product')
        receipts=Catalog(service.store.root.parent,license_path).releases(job)['releases']
        if not any(r['version']==version and r['archive_sha256']==checked['archive_sha256'] and r['review_sha256']==p['preview_sha256'] for r in receipts): raise PermissionError('matching local release receipt required')
        if preview(service,job,version,inventory,envelope,key_path,fingerprint,quality=quality,license_path=license_path)!=p: raise ValueError('release review changed')
        packet={'protocol':'SRF-GITHUB-DRAFT/1','repository':repository,'commit':commit,'tag':'v'+version,'asset':archive.name,'archive_sha256':checked['archive_sha256'],
                'review_sha256':p['preview_sha256'],'manifest_sha256':digest(manifest),'mode':'PRIVATE_DRAFT_ONLY','manual_instructions':'Verify private repository and pinned commit, create a draft release, attach only the approved buyer ZIP, download and compare SHA-256. Owner approval is required to publish.','published':False,'publication_authorized':False}
        return packet,raw
    packet,raw=current(); sha=digest(packet)
    if adapter is None:
        return {**packet,'draft_sha256':sha,'remote_status':'NOT_RUN','release_authorized':False}
    def opted_in():
        prefs=load_preferences(service.store.root.parent/'profiles/preferences.json')
        if not prefs['language_confirmed'] or not prefs['github_opt_in']: raise PermissionError('GitHub opt-in required')
    opted_in()
    if expected_sha256!=sha: raise ValueError('stale GitHub draft preview')
    info=_private_info(adapter.repository(repository),repository,'push')
    if adapter.resolve_commit(repository,commit)!=commit or adapter.find_release(repository,packet['tag']) is not None: raise ValueError('commit unverified or release already exists')
    if not callable(confirm) or confirm(copy.deepcopy(packet)) is not True: raise PermissionError('explicit remote draft consent required')
    opted_in()
    if current()[0]!=packet: raise ValueError('local release changed')
    again=_private_info(adapter.repository(repository),repository,'push')
    if info.get('repository_id')!=again.get('repository_id') or adapter.resolve_commit(repository,commit)!=commit or adapter.find_release(repository,packet['tag']) is not None: raise PermissionError('remote destination changed')
    draft=adapter.create_draft(repository,packet['tag'],commit)
    if draft.get('draft') is not True or draft.get('tag')!=packet['tag'] or draft.get('commit')!=commit: raise ValueError('remote draft unverified; inspect before retrying')
    opted_in()
    if current()[0]!=packet or info.get('repository_id')!=_private_info(adapter.repository(repository),repository,'push').get('repository_id'):
        raise PermissionError('draft created but upload approval or destination changed; inspect before retrying')
    adapter.upload_asset(repository,draft['id'],packet['asset'],raw)
    got=adapter.read_draft(repository,draft['id'],packet['asset'])
    if got.get('draft') is not True or got.get('tag')!=packet['tag'] or got.get('commit')!=commit or got.get('bytes')!=raw: raise ValueError('remote readback failed; inspect before retrying')
    return {**packet,'draft_sha256':sha,'remote_status':'ADAPTER_REPORTED_DRAFT_READBACK_MATCH','release_authorized':False}
