"""Shared native/local form, module session and bounded batch interface.

This is an interface to existing services, not a new production engine.
No imported configuration can grant authorization or execute a shell.
"""
import contextlib
import io
import json
import re
import uuid
from pathlib import Path
from . import licensing
from .bootstrap import _atomic_json
from .intake_service import IntakeService, digest
from .locales import choose, selector
from .onboarding import MODULE_ROUTES, task_route
from .workbench import schema, arguments, GROUPS, MODULE_GROUPS

READ_ONLY = frozenset({
    'mode-route','language-options','config','entitlements','list','status','next',
    'progress','planning','ledger','localized-summary','localized-guide','discover','research-brief','discovery-start','commercial-report','library-load','library-list','research-preview',
    'research-history','research-compare','research-portfolio','economics','economics-scenarios',
    'validate','artifact-verify','audit','quality-check','acceptance-plan','benchmark-plan','host-trial-plan','host-trial-report',
    'quality-diagnose','test-capture-plan','rights-review','retest-plan','retest-compare','report','quality-summary','catalog-list','feedback-list','feedback-history','repair-brief','update-preview',
    'delivery-preview','commercial-guide','marketplace-guide','commercial-materials','listing-preview','archive-verify','github-release-plan','blueprint-preview','blueprint-amend-preview','engineering-report','product-mode-preview','product-originality','product-preview','artifact-preview','browser-preview',
    'checkpoints','compare','handover-diff','handover-text-preview'
})
META = frozenset({'gui','form-run','form-schema','native-turn','batch-preview','batch-run',
                  'module-open','module-status','module-action','module-run'})
LIMIT = 2 * 1024 * 1024
SESSION_ID = re.compile(r'[a-f0-9]{32}')
MODES = ('guided','expert','auto')
ACTIONS = ('END','SAVE','CONTINUE','CHOOSE_MODULE')
QUESTIONS = ('interests','daily_life','experience','skills','assets','pain_points')
ANSWERS = ('UNKNOWN','NONE','SKIPPED','SELF_REPORTED')
LABELS = {
    'en': ('Select a module','Required','Optional','End','Save','Continue','Choose another module','Unknown','None','Skip','Self-reported'),
    'zh-TW': ('選擇模組','必填','選填','結束','保存','繼續','切換模組','不知道','沒有','跳過','自述'),
    'zh-CN': ('选择模块','必填','选填','结束','保存','继续','切换模块','不知道','没有','跳过','自述'),
    'ja': ('モジュールを選択','必須','任意','終了','保存','続行','別のモジュール','不明','なし','スキップ','自己申告'),
    'ko': ('모듈 선택','필수','선택','종료','저장','계속','다른 모듈','모름','없음','건너뛰기','자기 보고'),
    'es': ('Seleccionar módulo','Obligatorio','Opcional','Finalizar','Guardar','Continuar','Otro módulo','No sé','Ninguno','Omitir','Autodeclarado'),
    'pt': ('Selecionar módulo','Obrigatório','Opcional','Encerrar','Salvar','Continuar','Outro módulo','Não sei','Nenhum','Pular','Autodeclarado'),
    'fr': ('Choisir un module','Obligatoire','Facultatif','Terminer','Enregistrer','Continuer','Autre module','Inconnu','Aucun','Passer','Déclaré'),
    'de': ('Modul auswählen','Pflicht','Optional','Beenden','Speichern','Fortsetzen','Anderes Modul','Unbekannt','Keine','Überspringen','Selbstauskunft'),
    'id': ('Pilih modul','Wajib','Opsional','Akhiri','Simpan','Lanjutkan','Modul lain','Tidak tahu','Tidak ada','Lewati','Laporan sendiri'),
    'vi': ('Chọn mô-đun','Bắt buộc','Tùy chọn','Kết thúc','Lưu','Tiếp tục','Mô-đun khác','Không biết','Không có','Bỏ qua','Tự khai'),
    'th': ('เลือกโมดูล','จำเป็น','ไม่บังคับ','จบ','บันทึก','ดำเนินการต่อ','โมดูลอื่น','ไม่ทราบ','ไม่มี','ข้าม','รายงานตนเอง'),
    'hi': ('मॉड्यूल चुनें','आवश्यक','वैकल्पिक','समाप्त','सहेजें','जारी रखें','अन्य मॉड्यूल','अज्ञात','कोई नहीं','छोड़ें','स्व-रिपोर्ट'),
    'ar': ('اختر وحدة','مطلوب','اختياري','إنهاء','حفظ','متابعة','وحدة أخرى','غير معروف','لا يوجد','تخطي','إفادة ذاتية'),
    'ru': ('Выберите модуль','Обязательно','Необязательно','Завершить','Сохранить','Продолжить','Другой модуль','Не знаю','Нет','Пропустить','Самооценка'),
}
MODULE_NAMES = {
    'en': ('Market research','Opportunity discovery','Competitor analysis','Demand gaps','Commercial assessment','Pricing','Quality','Repair','Upgrade','Convert','Packaging','Marketplace research','Maintenance'),
    'zh-TW': ('市場研究','商機探索','競品分析','需求缺口','商業化評估','定價','品質驗證','修復','升級','轉換','交付包','販售平台研究','商品維護'),
    'zh-CN': ('市场研究','商机探索','竞品分析','需求缺口','商业化评估','定价','质量验证','修复','升级','转换','交付包','销售平台研究','商品维护'),
    'ja': ('市場調査','事業機会探索','競合分析','需要のギャップ','商業化評価','価格設定','品質検証','修復','アップグレード','変換','納品パッケージ','販売先調査','製品保守'),
    'ko': ('시장 조사','기회 탐색','경쟁 분석','수요 격차','사업화 평가','가격 설정','품질 검증','복구','업그레이드','변환','납품 패키지','판매 플랫폼 조사','제품 유지관리'),
    'es': ('Investigación de mercado','Explorar oportunidades','Análisis de competidores','Brechas de demanda','Evaluación comercial','Precios','Calidad','Reparación','Actualización','Conversión','Paquete de entrega','Plataformas de venta','Mantenimiento'),
    'pt': ('Pesquisa de mercado','Explorar oportunidades','Análise de concorrentes','Lacunas de demanda','Avaliação comercial','Preços','Qualidade','Reparo','Atualização','Conversão','Pacote de entrega','Plataformas de venda','Manutenção'),
    'fr': ('Étude de marché','Recherche d’opportunités','Analyse concurrentielle','Besoins non satisfaits','Évaluation commerciale','Tarification','Qualité','Réparation','Mise à niveau','Conversion','Dossier de livraison','Plateformes de vente','Maintenance'),
    'de': ('Marktforschung','Chancenanalyse','Wettbewerbsanalyse','Nachfragelücken','Kommerzielle Bewertung','Preisgestaltung','Qualität','Reparatur','Upgrade','Konvertierung','Lieferpaket','Verkaufsplattformen','Wartung'),
    'id': ('Riset pasar','Pencarian peluang','Analisis pesaing','Kesenjangan permintaan','Evaluasi komersial','Penetapan harga','Kualitas','Perbaikan','Peningkatan','Konversi','Paket penyerahan','Platform penjualan','Pemeliharaan'),
    'vi': ('Nghiên cứu thị trường','Khám phá cơ hội','Phân tích đối thủ','Khoảng trống nhu cầu','Đánh giá thương mại','Định giá','Chất lượng','Sửa lỗi','Nâng cấp','Chuyển đổi','Gói bàn giao','Nền tảng bán hàng','Bảo trì'),
    'th': ('วิจัยตลาด','ค้นหาโอกาส','วิเคราะห์คู่แข่ง','ช่องว่างความต้องการ','ประเมินเชิงพาณิชย์','กำหนดราคา','ตรวจคุณภาพ','แก้ไข','อัปเกรด','แปลง','แพ็กเกจส่งมอบ','วิจัยแพลตฟอร์มขาย','บำรุงรักษา'),
    'hi': ('बाज़ार अनुसंधान','अवसर खोज','प्रतिस्पर्धी विश्लेषण','मांग की कमी','व्यावसायिक मूल्यांकन','मूल्य निर्धारण','गुणवत्ता','सुधार','अपग्रेड','रूपांतरण','डिलीवरी पैकेज','बिक्री प्लेटफ़ॉर्म','रखरखाव'),
    'ar': ('أبحاث السوق','استكشاف الفرص','تحليل المنافسين','فجوات الطلب','التقييم التجاري','التسعير','الجودة','الإصلاح','الترقية','التحويل','حزمة التسليم','منصات البيع','الصيانة'),
    'ru': ('Исследование рынка','Поиск возможностей','Анализ конкурентов','Пробелы спроса','Коммерческая оценка','Ценообразование','Качество','Исправление','Обновление','Преобразование','Пакет поставки','Площадки продаж','Сопровождение'),
}
QUESTION_NAMES = {
    'en': ('Interests','Daily life','Experience','Skills','Existing assets','Problems encountered'),
    'zh-TW': ('興趣','日常生活','經驗','技能','既有素材','遇過的問題'),
    'zh-CN': ('兴趣','日常生活','经验','技能','已有素材','遇过的问题'),
    'ja': ('興味','日常生活','経験','技能','既存素材','困ったこと'),
    'ko': ('관심사','일상생활','경험','기술','기존 자료','겪은 문제'),
    'es': ('Intereses','Vida diaria','Experiencia','Habilidades','Recursos existentes','Problemas encontrados'),
    'pt': ('Interesses','Vida diária','Experiência','Habilidades','Recursos existentes','Problemas encontrados'),
    'fr': ('Intérêts','Vie quotidienne','Expérience','Compétences','Ressources existantes','Problèmes rencontrés'),
    'de': ('Interessen','Alltag','Erfahrung','Fähigkeiten','Vorhandene Ressourcen','Erlebte Probleme'),
    'id': ('Minat','Kehidupan sehari-hari','Pengalaman','Keterampilan','Aset yang ada','Masalah yang dialami'),
    'vi': ('Sở thích','Cuộc sống hằng ngày','Kinh nghiệm','Kỹ năng','Tài nguyên sẵn có','Vấn đề từng gặp'),
    'th': ('ความสนใจ','ชีวิตประจำวัน','ประสบการณ์','ทักษะ','ทรัพยากรที่มี','ปัญหาที่เคยพบ'),
    'hi': ('रुचियाँ','दैनिक जीवन','अनुभव','कौशल','उपलब्ध संसाधन','सामने आई समस्याएँ'),
    'ar': ('الاهتمامات','الحياة اليومية','الخبرة','المهارات','الموارد المتاحة','المشكلات التي واجهتها'),
    'ru': ('Интересы','Повседневная жизнь','Опыт','Навыки','Имеющиеся ресурсы','Возникшие проблемы'),
}
# Exact aliases only. A real AI host interprets other natural-language requests
# and proposes a stable module ID for user confirmation.
INTENTS = {
    '只研究市場':'market-research','只做市場研究':'market-research','研究小說創作類 skill 的全球市場':'market-research',
    '只研究小說創作類 skill 的全球市場，不做商品開發':'market-research',
    '只研究小說創作類 Skill 的全球市場，不要做商品開發；請直接開始市場研究':'market-research',
    '只分析競品':'competitor','只做定價':'pricing','只測試品質':'quality','我什麼都不會':'opportunity',
    '只研究市场':'market-research','只分析竞品':'competitor','只做定价':'pricing','我什么都不会':'opportunity',
    '我想做skill但我不知道做什么好':'opportunity','我想做skill但我不知道做什麼好':'opportunity',
    '我想做 skill 但不知道做什麼':'opportunity','我不知道做什麼好':'opportunity','我不知道做什么好':'opportunity',
    'market research only':'market-research','competitor analysis only':'competitor',
    'pricing only':'pricing','quality only':'quality','i have no skills':'opportunity'
}

def _no_idea_intent(phrase):
    compact=_intent_key(phrase)
    return any(token in compact for token in (
        '我不知道做什么好','我不知道做什麼好','我不知道做什么','我不知道做什麼',
        '还没有想法','還沒有想法','不知道做什么','不知道做什麼'))

def _intent_key(text):
    return re.sub(r'[\s，,。.!！?？；;、:：]+','',text.casefold())


def menu(language):
    language=choose(language);labels=LABELS[language]
    names=MODULE_NAMES[language]
    return {'language':language,'direction':'rtl' if language=='ar' else 'ltr',
            'prompt':labels[0],'module_label_language':language,
            'modules':[{'id':m,'label':name} for m,name in zip(MODULE_ROUTES,names)],
            'completion_actions':[{'id':a,'label':label} for a,label in zip(ACTIONS,labels[3:7])],
            'optional_answers':[{'id':a,'label':label} for a,label in zip(ANSWERS,labels[7:11])],
            'optional_questions':[{'id':q,'label':label,'required':False} for q,label in zip(QUESTIONS,QUESTION_NAMES[language])],
            'production_authorized':False}


def optional_profile(values=None):
    if values is None: values={}
    if not isinstance(values,dict) or set(values)-set(QUESTIONS): raise ValueError('unknown profile question')
    result={}
    for key in QUESTIONS:
        item=values.get(key,{'status':'SKIPPED'})
        if not isinstance(item,dict) or item.get('status') not in ANSWERS: raise ValueError('invalid profile answer')
        status=item['status']
        if status=='SELF_REPORTED':
            if set(item)!={'status','text'} or not isinstance(item['text'],str) or not item['text'].strip() or len(item['text'])>1000: raise ValueError('invalid self report')
        elif set(item)!={'status'}: raise ValueError('unknown or skipped answer cannot contain claims')
        result[key]=dict(item)
    return {'answers':result,'ability_verification':'NOT_RUN','market_first_available':True,'production_authorized':False}


def interview_profile(values=None):
    """Preserve only actually supplied profile answers; missing is not skipped."""
    values={} if values is None else values
    checked=optional_profile(values)
    answers={key:checked['answers'][key] for key in values}
    return {**checked,'answers':answers,
            'unanswered_fields':[key for key in QUESTIONS if key not in values],
            'answered_fields':[key for key in QUESTIONS if key in values]}


def native_turn(*, language=None, hint=None, message=None, module=None, interaction='guided', native_forms=False, profile=None):
    if language is None: return selector(hint)
    language=choose(language)
    if interaction not in MODES or type(native_forms) is not bool: raise ValueError('invalid interaction')
    if message is not None and (not isinstance(message,str) or len(message)>20000): raise ValueError('invalid message')
    phrase=(message or '').strip().casefold()
    intent_key=_intent_key(phrase)
    names={_intent_key(label):key for key,label in zip(MODULE_ROUTES,MODULE_NAMES[language])}
    intents={_intent_key(key):value for key,value in INTENTS.items()}
    selected=module if module is not None else intents.get(intent_key,names.get(intent_key,phrase if phrase in MODULE_ROUTES else None))
    if selected is None and _no_idea_intent(phrase): selected='opportunity'
    info=menu(language)
    if selected is None:
        return {**info,'step':'SELECT_MODULE','interaction':interaction,'presentation':'native_forms' if native_forms else 'text',
                'operation_status':'NOT_RUN','profile':None}
    route=task_route(requested_module=selected)
    beginner_interview=selected=='opportunity' and interaction=='guided'
    interview_answers=interview_profile(profile) if beginner_interview else None
    return {**info,'interaction':interaction,'presentation':'native_forms' if native_forms else 'text',
            'route':route,'operations':list(GROUPS[MODULE_GROUPS[selected]]),
            'profile':interview_answers,
            'step':'DISCOVERY_INTERVIEW' if beginner_interview else 'REVIEW_MODULE_SCOPE',
            'discovery_interview':{'required':beginner_interview,'stage':'GOAL_AND_CONSTRAINTS' if beginner_interview else 'NOT_REQUIRED',
                'first_question':'GOAL' if beginner_interview else None,
                'confirmed_conditions':interview_answers['answered_fields'] if beginner_interview else [],
                'open_unknowns':['goal','target_market','budget_and_resources']+interview_answers['unanswered_fields'] if beginner_interview else [],
                'question_policy':'ONE_ADAPTIVE_QUESTION_PER_TURN',
                'prior_context':'UNCONFIRMED_UNTIL_USER_CONFIRMS' if beginner_interview else 'USER_SPECIFIED',
                'research_allowed':not beginner_interview,
                'available_controls':['UNKNOWN','NONE','SKIPPED','BACK','DELEGATE_AI'] if beginner_interview else []},
            'operation_status':'NOT_RUN','auto_execute':False}


def form(command, language='en'):
    language=choose(language);labels=LABELS[language]
    result=schema(command)
    from .presentation import field_label
    fields=[{**f,'label':field_label(language,f['name']),'requirement_label':labels[1 if f['required'] else 2]} for f in result['fields']]
    return {**result,'fields':fields,'language':language,'direction':'rtl' if language=='ar' else 'ltr',
            'field_identifiers':'STABLE_CLI_NAMES','text': '\n'.join([command]+[
                f"{i+1}. {f['label']} ({f['kind']}; {f['requirement_label']})"+(' ['+', '.join(map(str,f['choices']))+']' if f['choices'] else '')
                for i,f in enumerate(fields)])}


def _proposal(value):
    if not isinstance(value,dict) or set(value)!={'command','values'}: raise ValueError('operation form required')
    command=value['command']
    if not isinstance(command,str) or command in META: raise ValueError('recursive or meta operation forbidden')
    return arguments(command,value['values'])


def _call(workspace, license_path, argv, confirm):
    from .core_cli import main
    args=['--workspace',str(workspace)]
    if license_path is not None: args+=['--license',str(license_path)]
    out=io.StringIO()
    # Default deny on any protected handler requiring confirmation.
    with contextlib.redirect_stdout(out):
        code=main(args+argv,confirm=confirm or (lambda *_:False))
    return {'exit_code':code,'result':json.loads(out.getvalue())}


def execute_form(workspace, proposal, *, authorize, confirm=None, license_path=None):
    argv=_proposal(proposal);sha=digest(proposal)
    if not callable(authorize) or authorize(sha) is not True: raise PermissionError('operation confirmation required')
    # Revalidate after user confirmation; caller-owned dict must not change.
    if argv!=_proposal(proposal) or digest(proposal)!=sha: raise ValueError('operation changed during confirmation')
    return _call(workspace,license_path,argv,confirm)


def _read(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file(): raise ValueError('unsafe configuration file')
    with path.open('rb') as stream: raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError('configuration too large')
    return raw


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError('duplicate key')
        result[key]=value
    return result


def _invalid_constant(value):
    raise ValueError('non-finite number')


def _json(text):
    try: return json.loads(text,object_pairs_hook=_unique,parse_constant=_invalid_constant)
    except RecursionError as exc: raise ValueError('configuration nesting limit') from exc


def _scalar(text):
    # Deliberately restricted YAML 1.2 JSON-compatible configuration subset.
    # No tags, aliases, implicit dates, multi-line or executable constructors.
    if not text or text.startswith(('!','&','*','|','>','%')): raise ValueError('unsupported YAML value')
    if text[0] in '"[{' or text in ('true','false','null') or re.fullmatch(r'-?(0|[1-9][0-9]*)',text):
        return _json(text)
    if not re.fullmatch(r'[A-Za-z0-9_./:@+ -]{1,1000}',text): raise ValueError('quote YAML value as JSON string')
    return text


def _yaml(text):
    lines=[line.rstrip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    if not lines or lines[:2]!=['version: 1','operations:']: raise ValueError('unsupported YAML batch header')
    operations=[];current=None;in_values=False
    for line in lines[2:]:
        if line.startswith('  - command: '):
            if current is not None and not in_values: raise ValueError('YAML values mapping required')
            current={'command':_scalar(line[13:]),'values':{}};operations.append(current);in_values=False
        elif line=='    values:' and current is not None and not in_values:
            in_values=True
        elif line.startswith('    values: ') and current is not None and not in_values:
            value=_scalar(line[12:])
            if not isinstance(value,dict): raise ValueError('YAML values mapping required')
            current['values']=value;in_values=True
        elif line.startswith('      ') and current is not None and in_values:
            match=re.fullmatch(r'      ([a-z_][a-z0-9_]*): (.+)',line)
            if not match or match[1] in current['values']: raise ValueError('invalid or duplicate YAML field')
            current['values'][match[1]]=_scalar(match[2])
        else: raise ValueError('unsupported YAML layout')
    if current is not None and not in_values: raise ValueError('YAML values mapping required')
    return {'version':1,'operations':operations}


def read_batch(path):
    path=Path(path);raw=_read(path);text=raw.decode('utf-8-sig')
    if path.suffix.lower()=='.json' or text.lstrip().startswith('{'): value=_json(text)
    elif path.suffix.lower() in ('.yaml','.yml'): value=_yaml(text)
    else: raise ValueError('JSON or YAML required')
    if not isinstance(value,dict) or set(value)!={'version','operations'} or type(value['version']) is not int or value['version']!=1 or not isinstance(value['operations'],list) or not 1<=len(value['operations'])<=32:
        raise ValueError('invalid batch envelope')
    for op in value['operations']:
        _proposal(op)
        if op['command'] not in READ_ONLY: raise PermissionError('batch restricted to read-only operations')
    return value


def batch_preview(path,*,license_path=None):
    licensing.require('batch',license_path)
    data=read_batch(path)
    return {'sha256':digest(data),'operations':data['operations'],'execution_status':'NOT_RUN',
            'read_only':True,'production_authorized':False}


def batch_run(workspace,path,*,expected_sha256,authorize,license_path=None):
    licensing.require('batch',license_path)
    plan=batch_preview(path,license_path=license_path)
    if plan['sha256']!=expected_sha256: raise ValueError('batch changed since preview')
    if not callable(authorize) or authorize(dict(plan)) is not True: raise PermissionError('batch confirmation required')
    licensing.require('batch',license_path)
    data=read_batch(path)
    if digest(data)!=expected_sha256: raise ValueError('batch changed during confirmation')
    results=[]
    for operation in data['operations']:
        licensing.require('batch',license_path)
        result=_call(workspace,license_path,_proposal(operation),None)
        results.append({'command':operation['command'],**result})
        if result['exit_code']:break
    return {'ok':all(not r['exit_code'] for r in results),'sha256':expected_sha256,
            'results':results,'not_run':len(data['operations'])-len(results),
            'production_authorized':False,'release_authorized':False}


class ModuleSessions:
    """Local standalone session history, outside production job directories."""
    def __init__(self,workspace):
        self.service=IntakeService(workspace)
        self.root=self.service.store.root.parent/'module-sessions'
        if self.root.is_symlink(): raise ValueError('unsafe session directory')
        self.root.mkdir(exist_ok=True)

    def _path(self,session):
        if not isinstance(session,str) or not SESSION_ID.fullmatch(session): raise ValueError('invalid session id')
        path=self.root/(session+'.json')
        if self.root.is_symlink() or path.is_symlink(): raise ValueError('unsafe session path')
        return path

    def _load(self,session):
        path=self._path(session)
        value=_json(_read(path).decode('utf-8'))
        if not isinstance(value,dict) or set(value)!={'version','session_id','module','language','interaction','revision','status','history'} or value['version']!=1 or value['session_id']!=session or value['module'] not in MODULE_ROUTES or value['interaction'] not in MODES or value['status'] not in ('ACTIVE','SAVED','ENDED') or type(value['revision']) is not int or value['revision']<0 or not isinstance(value['history'],list) or len(value['history'])>32:
            raise ValueError('invalid session')
        choose(value['language'])
        return value

    def _save(self,value):
        if len(licensing.canonical(value))>LIMIT//2: raise ValueError('session result limit')
        _atomic_json(self._path(value['session_id']),value)

    @staticmethod
    def _view(value):
        return {**value,'history_basis':'LOCAL_HISTORY_ONLY','production_authorized':False,'release_authorized':False,'auto_advance':False}

    def open(self,module,language,interaction='guided'):
        choose(language)
        if module not in MODULE_ROUTES or interaction not in MODES: raise ValueError('invalid session selection')
        session=uuid.uuid4().hex
        value={'version':1,'session_id':session,'module':module,'language':language,'interaction':interaction,
               'revision':0,'status':'ACTIVE','history':[]}
        with self.service.store._exclusive(self.root/(session+'.lock')):
            if self._path(session).exists(): raise ValueError('session already exists')
            self._save(value)
        return self._view(value)

    def status(self,session):
        return self._view(self._load(session))

    def action(self,session,action,*,revision,module=None):
        if action not in ACTIONS or type(revision) is not int: raise ValueError('invalid session action')
        if (action=='CHOOSE_MODULE' and module not in MODULE_ROUTES) or (action!='CHOOSE_MODULE' and module is not None): raise ValueError('invalid module change')
        self._path(session)
        with self.service.store._exclusive(self.root/(session+'.lock')):
            value=self._load(session)
            if value['revision']!=revision or value['status']=='ENDED': raise ValueError('stale or ended session')
            if action=='SAVE': value['status']='SAVED'
            elif action=='END': value['status']='ENDED'
            else:
                value['status']='ACTIVE'
                if action=='CHOOSE_MODULE': value['module']=module
            value['revision']+=1;self._save(value)
        return self._view(value)

    def run(self,session,proposal,*,revision,license_path=None):
        argv=_proposal(proposal)
        if proposal['command'] not in READ_ONLY or type(revision) is not int: raise PermissionError('session operation must be read-only')
        self._path(session)
        with self.service.store._exclusive(self.root/(session+'.lock')):
            value=self._load(session)
            if value['status']!='ACTIVE' or value['revision']!=revision: raise ValueError('inactive or stale session')
            if proposal['command'] not in GROUPS[MODULE_GROUPS[value['module']]]: raise PermissionError('choose relevant module')
            if len(value['history'])>=32: raise ValueError('session history full; save and create another')
            result=_call(self.service.store.root.parent,license_path,argv,None)
            value['history'].append({'module':value['module'],'command':proposal['command'],**result})
            value['revision']+=1;self._save(value)
        return {**self._view(value),'ok':result['exit_code']==0}


def read_form(path):
    return _json(_read(path).decode('utf-8-sig'))
