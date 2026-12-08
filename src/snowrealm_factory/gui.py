"""Local owner desktop interface, using the current CLI and shared core."""
import contextlib
import io
import json
from pathlib import Path
from . import licensing
from .core_cli import main
from .intake_service import IntakeService
from .planning_gate import scope_digest
from .workbench import allowed_commands, arguments, schema, GROUPS, MODULE_GROUPS

class Controller:
    def __init__(self, workspace, license_path=None):
        licensing.require('gui', license_path)
        self.workspace = Path(workspace).resolve()
        self.license_path = license_path
        self.service = IntakeService(self.workspace)

    def run(self, *args, confirm=None):
        licensing.require('gui', self.license_path)
        if not args or args[0] not in allowed_commands():
            raise ValueError('unsupported local operation')
        if len(args)>150 or any(str(a).split('=',1)[0] in ('--workspace','--license','--help','-h') for a in args[1:]):
            raise ValueError('global option or help not permitted in desktop operation')
        argv = ['--workspace', str(self.workspace)]
        if self.license_path is not None:
            argv += ['--license', str(self.license_path)]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(argv + [str(a) for a in args], confirm=confirm)
        return code, json.loads(out.getvalue())

    def run_form(self, command, values, *, confirm=None):
        licensing.require('gui', self.license_path)
        return self.run(*arguments(command,values),confirm=confirm)

    def jobs(self):
        licensing.require('gui', self.license_path)
        from .navigation import inventory
        return inventory(self.service)['jobs']

    def snapshot(self, job):
        licensing.require('gui', self.license_path)
        state = self.service.store.read(job)
        try:
            data = self.service._read(self.service.store.directory(job))
        except FileNotFoundError:
            return {'state': state, 'planning': None}
        return {'state': state, 'planning': {'revision':data['revision'],
                'scope_sha256':scope_digest(data), 'review':data['review'],
                'tasks':data['tasks'], 'status':self.service.status(job)}}


def _build_job_panel(root, controller):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, simpledialog
    frame=ttk.Frame(root,padding=16); frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='SnowRealm Skill Factory',font=('TkDefaultFont',18,'bold')).pack(anchor='w')
    ttk.Label(frame,text=str(controller.workspace)).pack(anchor='w')
    job=tk.StringVar(); combo=ttk.Combobox(frame,textvariable=job,state='readonly');combo.pack(fill='x',pady=8)
    output=tk.Text(frame,wrap='word');output.pack(side='bottom',fill='both',expand=True,pady=8)
    def show(data):
        output.delete('1.0','end'); output.insert('end',json.dumps(data,ensure_ascii=False,indent=2))
    def safe(fn):
        def action():
            try: fn()
            except (ValueError,OSError,KeyError,TypeError): messagebox.showerror('操作失敗','請檢查授權、任務及最新版本。')
        return action
    def refresh():
        ids=[s['job_id'] for s in controller.jobs()];combo['values']=ids
        if job.get() not in ids: job.set(ids[0] if ids else '')
        if job.get(): show(controller.snapshot(job.get()))
    def run(*args,**kw):
        code,result=controller.run(*args,**kw);show(result)
        if code: messagebox.showwarning('操作未完成','請查看結果。')
        return code
    def create():
        name=simpledialog.askstring('新任務','商品代號（英文、數字、連字號）')
        if name and run('init',name)==0: job.set(name);refresh()
    def intake():
        if not job.get(): return
        files=filedialog.askopenfilenames(filetypes=[('Markdown','*.md')]);
        if not files:return
        paths=[Path(f) for f in files]; parent=paths[0].parent
        if any(p.parent!=parent for p in paths): raise ValueError('select same directory')
        plan=controller.snapshot(job.get())['planning'];args=['intake',job.get(),parent,*[p.name for p in paths]]
        if plan:
            revision=plan['revision']
            code,preview=controller.run('preview-change',job.get(),parent,*[p.name for p in paths],'--revision',revision)
            show(preview)
            if code:
                messagebox.showwarning('預覽失敗','請重新整理並重試。');return
            output.update_idletasks()
            if preview['approval_revoked_on_apply'] and not messagebox.askyesno('確認文件變更',f"{len(preview['documents'])} 份文件變更，{len(preview['tasks_to_recheck'])} 項任務需重新審查。舊批准將撤銷。確認套用？"):
                return
            args+=['--revision',revision,'--preview-sha256',preview['intake_sha256']]
        if run(*args)==0:refresh()
    def review():
        if not job.get():return
        plan=controller.snapshot(job.get())['planning'];
        if not plan:raise ValueError('import documents first')
        path=filedialog.askopenfilename(filetypes=[('JSON','*.json')]);
        if path:run('review',job.get(),path,'--revision',plan['revision']);refresh()
    def approval():
        if not job.get():return
        plan=controller.snapshot(job.get())['planning'];
        if not plan or not plan['review']:raise ValueError('review first')
        show(plan)
        run('approve',job.get(),'--revision',plan['revision'],'--scope',plan['scope_sha256'],confirm=lambda _:messagebox.askyesno('確認需求','請先閱讀畫面中的需求及待辦。確認批准此版本？'));refresh()
    def export_job():
        if not job.get(): return
        path=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('ZIP','*.zip')])
        if path:
            run('export',job.get(),path,confirm=lambda _:messagebox.askyesno('確認交接','交接包包含原始 MD、需求、原始碼、決策、下一步、素材及測試證據（如有），請先確認沒有私密資訊。確定匯出？'))
    def import_job():
        path=filedialog.askopenfilename(filetypes=[('ZIP','*.zip')])
        if not path:return
        name=simpledialog.askstring('匯入交接','輸入新的商品代號')
        if name and run('import',name,path)==0:job.set(name);refresh()
    def checkpoint():
        if job.get(): run('checkpoint',job.get(),confirm=lambda _:messagebox.askyesno('建立快照','保存目前商品及文件？'))
    def history():
        if job.get(): run('checkpoints',job.get())
    def compare():
        if not job.get(): return
        left=simpledialog.askstring('比較版本','第一個快照 ID')
        if not left:return
        right=simpledialog.askstring('比較版本','第二個快照 ID')
        if right:run('compare',job.get(),left,right)
    def restore():
        if not job.get():return
        checkpoint_id=simpledialog.askstring('恢復版本','快照 ID')
        if not checkpoint_id:return
        name=simpledialog.askstring('恢復版本','新商品代號')
        if name and run('restore',job.get(),checkpoint_id,name,confirm=lambda _:messagebox.askyesno('確認恢復','建立新任務，不覆蓋現有成果，且需重新批准需求。'))==0:
            job.set(name);refresh()
    def text_handover():
        if not job.get():return
        code,data=controller.run('handover-text',job.get(),confirm=lambda _:messagebox.askyesno('文字交接','文字含原始需求及決策，確認可分享？'))
        if code:show(data);return
        output.delete('1.0','end');output.insert('end',data['text'])
    def control(cmd):
        if not job.get():return
        snap=controller.snapshot(job.get());args=[cmd,job.get(),'--revision',snap['state']['revision']]
        if cmd in ('start','resume','revise'):
            if not snap['planning']:raise ValueError('plan required')
            if not messagebox.askyesno('確認操作','確認變更任務狀態？此操作不會自動生成商品。'):return
            args+=['--scope',snap['planning']['scope_sha256']]
        else:
            reason=simpledialog.askstring('原因','請輸入操作原因')
            if not reason:return
            args+=['--reason',reason]
        run(*args);refresh()
    for items in [[('建立任務',create),('重新整理',refresh),('環境偵測',lambda:run('doctor')),('匯入 MD',intake),('匯入審查 JSON',review),('批准需求',approval)],[(label,lambda c=cmd:control(c)) for label,cmd in [('開始','start'),('暫停','pause'),('恢復','resume'),('修改','revise'),('阻塞','block'),('送審','submit-review'),('取消','cancel')]]]:
        row=ttk.Frame(frame);row.pack(fill='x',pady=3)
        for label,fn in items:ttk.Button(row,text=label,command=safe(fn)).pack(side='left',padx=2)
    row=ttk.Frame(frame);row.pack(fill='x',pady=3)
    ttk.Button(row,text='匯出交接',command=safe(export_job)).pack(side='left')
    ttk.Button(row,text='匯入交接',command=safe(import_job)).pack(side='left')
    for label,fn in [('建立快照',checkpoint),('快照歷史',history),('比較版本',compare),('恢復版本',restore),('文字交接',text_handover)]:
        ttk.Button(row,text=label,command=safe(fn)).pack(side='left',padx=2)
    combo.bind('<<ComboboxSelected>>',lambda _:safe(refresh)());refresh()
    return frame


def build_language_selector(root, controller, on_confirm):
    """First-use language selection; no probes or preference writes before consent."""
    import tkinter as tk
    from tkinter import ttk, messagebox
    from .locales import LANGUAGES, selector
    import locale
    hint = locale.getlocale()[0]
    info = selector(hint)
    frame = ttk.Frame(root, padding=20); frame.pack(fill='both', expand=True)
    ttk.Label(frame, text=info['prompt']).pack(anchor='w')
    names = {name: code for code, (name, _) in LANGUAGES.items()}
    value = tk.StringVar(value=LANGUAGES[info['recommended']][0])
    ttk.Combobox(frame, textvariable=value, values=list(names), state='readonly').pack(fill='x', pady=12)
    ttk.Label(frame, text='Confirm language / 確認語言 / 确认语言').pack(anchor='w')
    def save():
        code, result = controller.run('setup', '--language', names[value.get()], confirm=lambda _: True)
        if code:
            messagebox.showerror('Setup', 'Unable to save preferences.'); return
        frame.destroy(); on_confirm()
    ttk.Button(frame, text='Confirm / 確認 / 确认', command=save).pack(anchor='e', pady=8)
    return frame


def launch(workspace,license_path=None):
    controller=Controller(workspace,license_path)
    from .bootstrap import load_preferences
    import tkinter as tk
    root=tk.Tk()
    if load_preferences(controller.workspace/'profiles/preferences.json')['language_confirmed']:
        build_window(root,controller)
    else:
        build_language_selector(root,controller,lambda:build_window(root,controller))
    root.mainloop()


def build_operation_panel(parent, controller):
    """Actual desktop controls for independent modules and canonical service commands."""
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from .locales import resource_language
    from .bootstrap import load_preferences
    lang=resource_language(load_preferences(controller.workspace/'profiles/preferences.json')['language'])
    labels={
        'zh-TW':('獨立模組','選擇模組','功能分類','操作','執行操作','清除結果','確認操作','操作失敗','必填','選擇','工作範圍先確認，未執行不代表通過。'),
        'zh-CN':('独立模块','选择模块','功能分类','操作','执行操作','清除结果','确认操作','操作失败','必填','选择','先确认任务范围，未执行不代表通过。'),
        'en':('Independent module','Select module','Group','Operation','Run operation','Clear result','Confirm operation','Operation failed','required','Browse','Review scope first. NOT_RUN is not a pass.')
    }[lang]
    frame=ttk.Frame(parent,padding=8);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text=labels[10]).pack(anchor='w')
    row=ttk.Frame(frame);row.pack(fill='x',pady=4)
    module=tk.StringVar(value='opportunity')
    ttk.Label(row,text=labels[0]).pack(side='left')
    ttk.Combobox(row,textvariable=module,values=list(MODULE_GROUPS),state='readonly',width=24).pack(side='left',padx=4)
    group=tk.StringVar(value='research');command=tk.StringVar(value='discover')
    row2=ttk.Frame(frame);row2.pack(fill='x',pady=4)
    ttk.Label(row2,text=labels[2]).pack(side='left')
    groups=ttk.Combobox(row2,textvariable=group,values=list(GROUPS),state='readonly',width=16);groups.pack(side='left',padx=4)
    ttk.Label(row2,text=labels[3]).pack(side='left')
    commands=ttk.Combobox(row2,textvariable=command,state='readonly',width=24);commands.pack(side='left',padx=4)
    panel=ttk.Panedwindow(frame,orient='vertical');panel.pack(fill='both',expand=True)
    area=ttk.Frame(panel);result_area=ttk.Frame(panel);panel.add(area,weight=1);panel.add(result_area,weight=1)
    canvas=tk.Canvas(area,height=200,highlightthickness=0);scroll=ttk.Scrollbar(area,orient='vertical',command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
    form=ttk.Frame(canvas);window=canvas.create_window((0,0),window=form,anchor='nw')
    form.bind('<Configure>',lambda _:canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))
    form.columnconfigure(1,weight=1)
    output=tk.Text(result_area,wrap='word',height=10,state='disabled');output.pack(fill='both',expand=True)
    variables={}; descriptors=[]
    def show(value):
        output.configure(state='normal');output.delete('1.0','end');output.insert('end',json.dumps(value,ensure_ascii=False,indent=2));output.configure(state='disabled')
    def browse(field,var):
        if field['name']=='output': value=filedialog.asksaveasfilename(parent=parent)
        elif field['name']=='source_root': value=filedialog.askdirectory(parent=parent)
        else: value=filedialog.askopenfilename(parent=parent)
        if value:var.set(value)
    def rebuild():
        for w in form.winfo_children():w.destroy()
        variables.clear();descriptors[:]=schema(command.get())['fields']
        for i,f in enumerate(descriptors):
            name=f['name'];kind=f['kind'];title=name+(' ('+labels[8]+')' if f['required'] else '')
            ttk.Label(form,text=title).grid(row=i,column=0,sticky='w',padx=4,pady=3)
            var=tk.BooleanVar(value=False) if kind=='boolean' else tk.StringVar()
            variables[name]=var
            if kind=='boolean': widget=ttk.Checkbutton(form,variable=var)
            elif f['choices']:widget=ttk.Combobox(form,textvariable=var,values=f['choices'],state='readonly')
            else:widget=ttk.Entry(form,textvariable=var)
            widget.grid(row=i,column=1,sticky='ew',padx=4,pady=3)
            if kind=='path':ttk.Button(form,text=labels[9],command=lambda f=f,v=var:browse(f,v)).grid(row=i,column=2,padx=4)
            elif kind=='list':ttk.Label(form,text='JSON array').grid(row=i,column=2)
        canvas.yview_moveto(0)
    def select_group():
        choices=GROUPS[group.get()];commands['values']=choices
        command.set(choices[0]);rebuild()
    def open_module():
        # No job ID or production action is required merely to choose a module.
        _,route=controller.run_form('mode-route',{'module':module.get()});show(route)
        group.set(MODULE_GROUPS[module.get()]);select_group()
        preferred={'pricing':'economics','quality':'audit','repair':'quality-diagnose',
                   'upgrade':'artifact-preview','convert':'blueprint-preview',
                   'package':'delivery-preview','maintenance':'catalog-list'}
        if module.get() in preferred:
            command.set(preferred[module.get()]);rebuild()
        if command.get()=='discover':
            pref=load_preferences(controller.workspace/'profiles/preferences.json')
            variables['mode'].set(route['research_mode'] or 'market')
            variables['market'].set(pref['target_market']);variables['language'].set(pref['research_language'])
    def execute():
        try:
            values={}
            for f in descriptors:
                value=variables[f['name']].get()
                if value=='':continue
                if f['kind']=='integer':value=int(value)
                elif f['kind']=='list':value=json.loads(value)
                values[f['name']]=value
            def consent(proposal):
                show({'command':command.get(),'fields':values,'proposal':proposal})
                parent.update_idletasks()
                return messagebox.askyesno(labels[6],json.dumps(proposal,ensure_ascii=False,indent=2)[:4000],parent=parent)
            code,data=controller.run_form(command.get(),values,confirm=consent);show(data)
            if code:messagebox.showwarning(labels[7],str(data.get('error',{}).get('code','CHECK_FAILED')),parent=parent)
        except (ValueError,OSError,KeyError,TypeError):
            show({'ok':False,'error':{'code':'INVALID_OR_CONFLICT'}})
            messagebox.showwarning(labels[7],labels[8],parent=parent)
    ttk.Button(row,text=labels[1],command=open_module).pack(side='left',padx=4)
    footer=ttk.Frame(frame);footer.pack(fill='x',pady=4)
    ttk.Button(footer,text=labels[4],command=execute).pack(side='left')
    ttk.Button(footer,text=labels[5],command=lambda:show({})).pack(side='left',padx=4)
    groups.bind('<<ComboboxSelected>>',lambda _:select_group());commands.bind('<<ComboboxSelected>>',lambda _:rebuild())
    select_group()
    return frame


def build_window(root,controller):
    import tkinter as tk
    from tkinter import ttk
    root.title('SnowRealm Skill Factory');root.geometry('960x720')
    frame=ttk.Frame(root,padding=8);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='SnowRealm Skill Factory',font=('TkDefaultFont',18,'bold')).pack(anchor='w')
    ttk.Label(frame,text=str(controller.workspace)).pack(anchor='w')
    tabs=ttk.Notebook(frame);tabs.pack(fill='both',expand=True)
    workspace=ttk.Frame(tabs);operations=ttk.Frame(tabs)
    tabs.add(workspace,text='任務 / Jobs');tabs.add(operations,text='工作台 / Operations')
    _build_job_panel(workspace,controller);build_operation_panel(operations,controller)
    ttk.Label(frame,text='Local desktop • No local HTTP listener • Shared core').pack(anchor='w')
    return frame
