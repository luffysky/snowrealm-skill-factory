"""Host-independent onboarding. Reports are not authorization."""
from .onboarding import route, task_route, STATUSES
from .locales import choose

CAPABILITIES = frozenset({"host_ai","network","archive_download","mcp","github_write",
                         "native_forms","gui","cli","config","workspace_read",
                         "workspace_write","python","script_execution","shell","git"})

def negotiate(reports=None, *, verified_probes=None):
    """Only trusted, in-process adapters may supply probe callbacks.
    Never deserialize callbacks or verified status from imported documents.
    A probe must verify the specific operation without unauthorized side effects.
    """
    result = {k:"UNKNOWN" for k in sorted(CAPABILITIES)}
    for name, status in (reports or {}).items():
        if name not in CAPABILITIES or status not in STATUSES:
            raise ValueError("invalid capability report")
        result[name] = "REPORTED" if status == "VERIFIED" else status
    probes = verified_probes or {}
    # Reject an invalid probe batch before executing any callback.
    for name, probe in probes.items():
        if name not in CAPABILITIES or not callable(probe):
            raise ValueError("invalid probe")
    for name, probe in probes.items():
        try:
            outcome = probe()
            if outcome is True:
                result[name] = "VERIFIED"
            elif outcome is False:
                result[name] = "UNAVAILABLE"
            else:
                result[name] = "UNKNOWN"
        except Exception:
            result[name] = "UNKNOWN"
    return result

def first_run(capabilities, *, idea=None, preference="auto", github_opt_in=False,
              language="zh-TW", has_references=False, requested_mode=None, requested_module=None):
    """Return a beginner-friendly plan; no installation or external action."""
    message_language = choose(language)
    from .presentation import words,LIMITATIONS
    from .interaction import MODULE_NAMES
    tr=words(language)
    common=message_language if message_language in ('en','zh-TW','zh-CN') else 'en'
    if type(github_opt_in) is not bool:
        raise ValueError("GitHub consent must be boolean")
    if set(capabilities)-CAPABILITIES:
        raise ValueError("unknown capability")
    plan = route(capabilities, preference, github_opt_in)
    # A repository is not a download mechanism. Distinguish the two.
    plan["can_download_archive"] = capabilities.get("archive_download") == "VERIFIED"
    labels = {
      "zh-TW": ("開始新手商機訪談", "規劃指定商品", "提供市場資料，暫不宣稱已查證",
                "僅提供文字交接，不宣稱已生成檔案", "程式測試尚未執行"),
      "zh-CN": ("开始新手商机访谈", "规划指定商品", "提供市场资料，暂不宣称已查证",
                "仅提供文字交接，不宣称已生成文件", "程序测试尚未执行"),
      "en": ("Start guided opportunity interview", "Plan the requested product", "Provide market sources; live research is unverified",
             "Text handover only; no file creation claimed", "Script tests not run")
    }[common]
    if language not in ('en','zh-TW','zh-CN'):
        labels=(MODULE_NAMES[language][1],tr['requirements'],*LIMITATIONS[language])
    mode = task_route(idea, has_references=has_references, requested_mode=requested_mode, requested_module=requested_module)
    interview_required = mode['mode'] == 'DISCOVER' and not mode['idea'] and requested_module is None
    mode_labels = {
        'zh-TW': ('審查參考文件', '審查批次任務', '檢查既有商品', '診斷失敗', '規劃基準測試', '檢查發行閘門', '審查回饋'),
        'zh-CN': ('审查参考文件', '审查批次任务', '检查现有商品', '诊断失败', '规划基准测试', '检查发布关卡', '审查反馈'),
        'en': ('Review reference documents', 'Review batch jobs', 'Inspect existing product', 'Diagnose failure', 'Plan benchmark', 'Review release gates', 'Review feedback'),
    }[common]
    if language not in ('en','zh-TW','zh-CN'):
        names=MODULE_NAMES[language]
        mode_labels=(tr['refs']+' / '+tr['status_review'],tr['jobs']+' / '+tr['status_review'],
                     names[4],names[7],names[6]+' / '+tr['requirements'],names[10]+' / '+tr['status_review'],names[12])
    ref, batch, inspect, repair, benchmark, release, maintain = mode_labels
    actions = {'DISCOVER':labels[0], 'CREATE':ref if has_references else labels[1],
               'REFERENCE_INTAKE':ref, 'BATCH':batch, 'CONVERT':inspect, 'UPGRADE':inspect,
               'AUDIT':inspect, 'REPAIR':repair, 'BENCHMARK':benchmark, 'RELEASE':release, 'MAINTAIN':maintain}
    limitations=[]
    if not plan["can_research_live"]: limitations.append(labels[2])
    if plan["storage"] == "text": limitations.append(labels[3])
    if not plan["can_run_scripts"]: limitations.append(labels[4])
    return {**plan,"schema_version":1,"mode":mode["mode"], "mode_route":mode,
            "idea":mode["idea"],
            "next_action":(tr["scope"] if requested_module is not None else actions[mode["mode"]]),
            "limitations":limitations,"requires_installation":False,
            "approval_required_before_production":True,
            "language":language,"message_language":message_language,
            "interaction":"native_forms" if capabilities.get("native_forms")=="VERIFIED" else "text",
            "step":"REVIEW_MODULE_SCOPE" if requested_module is not None else "DISCOVERY_INTERVIEW" if interview_required else "CHOOSE_PRODUCT_PATH",
            "discovery_interview":{"required":interview_required,
                "stage":"GOAL_AND_CONSTRAINTS" if interview_required else "NOT_REQUIRED",
                "first_question":"GOAL" if interview_required else None,
                "confirmed_conditions":[],
                "open_unknowns":["goal","target_market","budget_and_resources","profile_signals"] if interview_required else [],
                "question_policy":"ONE_ADAPTIVE_QUESTION_PER_TURN",
                "prior_context":"UNCONFIRMED_UNTIL_USER_CONFIRMS",
                "available_controls":["UNKNOWN","NONE","SKIPPED","BACK","DELEGATE_AI"] if interview_required else [],
                "research_allowed":not interview_required},
            "choices":[] if requested_module is not None else [{"id":"DISCOVER","label":labels[0]},
                    {"id":"CREATE","label":labels[1]}],
            "live_research":"AVAILABLE" if plan["can_research_live"] else "NOT_RUN",
            "script_tests":"NOT_RUN", "production_authorized":False}
