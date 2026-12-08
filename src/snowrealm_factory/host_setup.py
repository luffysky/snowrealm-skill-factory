"""Host-independent onboarding. Reports are not authorization."""
from .onboarding import route, STATUSES
from .locales import resource_language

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
              language="zh-TW"):
    """Return a beginner-friendly plan; no installation or external action."""
    message_language = resource_language(language)
    if type(github_opt_in) is not bool:
        raise ValueError("GitHub consent must be boolean")
    if set(capabilities)-CAPABILITIES:
        raise ValueError("unknown capability")
    plan = route(capabilities, preference, github_opt_in)
    # A repository is not a download mechanism. Distinguish the two.
    plan["can_download_archive"] = capabilities.get("archive_download") == "VERIFIED"
    labels = {
      "zh-TW": ("探索商品方向", "規劃指定商品", "提供市場資料，暫不宣稱已查證",
                "僅提供文字交接，不宣稱已生成檔案", "程式測試尚未執行"),
      "zh-CN": ("探索商品方向", "规划指定商品", "提供市场资料，暂不宣称已查证",
                "仅提供文字交接，不宣称已生成文件", "程序测试尚未执行"),
      "en": ("Explore product ideas", "Plan the requested product", "Provide market sources; live research is unverified",
             "Text handover only; no file creation claimed", "Script tests not run")
    }[message_language]
    has_idea = isinstance(idea,str) and bool(idea.strip())
    limitations=[]
    if not plan["can_research_live"]: limitations.append(labels[2])
    if plan["storage"] == "text": limitations.append(labels[3])
    if not plan["can_run_scripts"]: limitations.append(labels[4])
    return {**plan,"schema_version":1,"mode":"CREATE" if has_idea else "DISCOVER",
            "idea":idea.strip() if has_idea else None,
            "next_action":labels[1] if has_idea else labels[0],
            "limitations":limitations,"requires_installation":False,
            "approval_required_before_production":True,
            "language":language,"message_language":message_language,
            "interaction":"native_forms" if capabilities.get("native_forms")=="VERIFIED" else "text",
            "step":"CHOOSE_PRODUCT_PATH", "choices":[{"id":"DISCOVER","label":labels[0]},
                    {"id":"CREATE","label":labels[1]}],
            "live_research":"AVAILABLE" if plan["can_research_live"] else "NOT_RUN",
            "script_tests":"NOT_RUN", "production_authorized":False}
