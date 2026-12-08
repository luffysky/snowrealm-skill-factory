"""Local owner desktop interface, using the current CLI and shared core."""
import contextlib
import io
import json
from pathlib import Path
from . import licensing
from .core_cli import main
from .intake_service import IntakeService
from .workbench import allowed_commands, arguments, schema, GROUPS, MODULE_GROUPS
from .presentation import words, error_message, direction
from .bootstrap import load_preferences
from .interaction import LABELS, menu


def ui_language(controller):
    return load_preferences(controller.workspace/'profiles/preferences.json')['language']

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
        if len(args)>150 or any(str(a).split('=',1)[0] in ('--workspace','--license','--human-language','--help','-h') for a in args[1:]):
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
        from .navigation import desktop_snapshot
        return desktop_snapshot(self.service,job)


def _build_job_panel(root, controller):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, simpledialog
    lang=ui_language(controller);tr=words(lang);rtl=direction(lang)=='rtl';edge='e' if rtl else 'w';side='right' if rtl else 'left'
    frame=ttk.Frame(root,padding=16); frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='SnowRealm Skill Factory',font=('TkDefaultFont',18,'bold')).pack(anchor=edge)
    ttk.Label(frame,text=str(controller.workspace)).pack(anchor=edge)
    job=tk.StringVar(); combo=ttk.Combobox(frame,textvariable=job,state='readonly');combo.pack(fill='x',pady=8)
    output=tk.Text(frame,wrap='word');output.pack(side='bottom',fill='both',expand=True,pady=8)
    def show(data):
        output.delete('1.0','end'); output.insert('end',json.dumps(data,ensure_ascii=False,indent=2))
    def safe(fn):
        def action():
            try: fn()
            except (ValueError,OSError,KeyError,TypeError): messagebox.showerror(tr['operation_failed'],tr['error_forbidden'])
        return action
    def refresh():
        ids=[s['job_id'] for s in controller.jobs()];combo['values']=ids
        if job.get() not in ids: job.set(ids[0] if ids else '')
        if job.get(): show(controller.snapshot(job.get()))
    def run(*args,**kw):
        code,result=controller.run(*args,**kw);show(result)
        if code: messagebox.showwarning(tr['operation_failed'],error_message(lang,(result.get('error') or {}).get('code','CHECK_FAILED')))
        return code
    def create():
        name=simpledialog.askstring(tr['create'],tr['job_id'])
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
                messagebox.showwarning(tr['operation_failed'],tr['error_invalid']);return
            output.update_idletasks()
            if preview['approval_revoked_on_apply'] and not messagebox.askyesno(tr['confirm'],tr['confirm_change']):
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
        run('approve',job.get(),'--revision',plan['revision'],'--scope',plan['scope_sha256'],confirm=lambda _:messagebox.askyesno(tr['approve'],tr['confirm_scope']));refresh()
    def export_job():
        if not job.get(): return
        path=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('ZIP','*.zip')])
        if path:
            run('export',job.get(),path,confirm=lambda _:messagebox.askyesno(tr['confirm'],tr['confirm_export']))
    def import_job():
        path=filedialog.askopenfilename(filetypes=[('ZIP','*.zip')])
        if not path:return
        name=simpledialog.askstring(tr['import_handover'],tr['new_job'])
        if name and run('import',name,path)==0:job.set(name);refresh()
    def checkpoint():
        if job.get(): run('checkpoint',job.get(),confirm=lambda _:messagebox.askyesno(tr['checkpoint'],tr['confirm']+'?'))
    def history():
        if job.get(): run('checkpoints',job.get())
    def compare():
        if not job.get(): return
        left=simpledialog.askstring(tr['compare'],tr['left_snapshot'])
        if not left:return
        right=simpledialog.askstring(tr['compare'],tr['right_snapshot'])
        if right:run('compare',job.get(),left,right)
    def restore():
        if not job.get():return
        checkpoint_id=simpledialog.askstring(tr['restore_version'],tr['snapshot_id'])
        if not checkpoint_id:return
        name=simpledialog.askstring(tr['restore_version'],tr['new_job'])
        if name and run('restore',job.get(),checkpoint_id,name,confirm=lambda _:messagebox.askyesno(tr['confirm'],tr['confirm_restore']))==0:
            job.set(name);refresh()
    def text_handover():
        if not job.get():return
        code,data=controller.run('handover-text',job.get(),confirm=lambda _:messagebox.askyesno(tr['text_handover'],tr['confirm_text']))
        if code:show(data);return
        output.delete('1.0','end');output.insert('end',data['text'])
    def control(cmd):
        if not job.get():return
        snap=controller.snapshot(job.get());args=[cmd,job.get(),'--revision',snap['state']['revision']]
        if cmd in ('start','resume','revise'):
            if not snap['planning']:raise ValueError('plan required')
            if not messagebox.askyesno(tr['confirm'],tr['confirm_state']):return
            args+=['--scope',snap['planning']['scope_sha256']]
        else:
            reason=simpledialog.askstring(tr['reason'],tr['reason'])
            if not reason:return
            args+=['--reason',reason]
        run(*args);refresh()
    for items in [[(tr['create'],create),(tr['refresh'],refresh),(tr['probe'],lambda:run('doctor')),(tr['intake'],intake),(tr['review'],review),(tr['approve'],approval)],[(label,lambda c=cmd:control(c)) for label,cmd in [(tr['start'],'start'),(tr['pause'],'pause'),(tr['resume'],'resume'),(tr['revise'],'revise'),(tr['block'],'block'),(tr['submit'],'submit-review'),(tr['cancel'],'cancel')]]]:
        row=ttk.Frame(frame);row.pack(fill='x',pady=3)
        for label,fn in items:ttk.Button(row,text=label,command=safe(fn)).pack(side=side,padx=2)
    row=ttk.Frame(frame);row.pack(fill='x',pady=3)
    ttk.Button(row,text=tr['export_handover'],command=safe(export_job)).pack(side=side)
    ttk.Button(row,text=tr['import_handover'],command=safe(import_job)).pack(side=side)
    for label,fn in [(tr['checkpoint'],checkpoint),(tr['history'],history),(tr['compare'],compare),(tr['restore_version'],restore),(tr['text_handover'],text_handover)]:
        ttk.Button(row,text=label,command=safe(fn)).pack(side=side,padx=2)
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
    choices=ttk.Combobox(frame, textvariable=value, values=list(names), state='readonly');choices.pack(fill='x', pady=12)
    label=ttk.Label(frame, text=words(info['recommended'])['confirm']);label.pack(anchor='w')
    def save():
        code, result = controller.run('setup', '--language', names[value.get()], confirm=lambda _: True)
        if code:
            lang=names[value.get()];messagebox.showerror(words(lang)['operation_failed'],words(lang)['error_io']); return
        frame.destroy(); on_confirm()
    button=ttk.Button(frame,text=words(info['recommended'])['confirm'],command=save);button.pack(anchor='e',pady=8)
    def update(_):
        lang=names[value.get()];label.configure(text=words(lang)['confirm']);button.configure(text=words(lang)['confirm'])
    choices.bind('<<ComboboxSelected>>',update)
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
    lang=ui_language(controller);tr=words(lang);rtl=direction(lang)=='rtl'
    edge='e' if rtl else 'w';side='right' if rtl else 'left'
    labels=(tr['independent'],LABELS[lang][0],tr['group'],tr['operation'],tr['run'],
            tr['clear_result'],tr['confirm'],tr['operation_failed'],LABELS[lang][1],tr['browse'],tr['scope'])
    frame=ttk.Frame(parent,padding=8);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text=labels[10]).pack(anchor=edge)
    row=ttk.Frame(frame);row.pack(fill='x',pady=4)
    module_labels={r['label']+' ['+r['id']+']':r['id'] for r in menu(lang)['modules']}
    module=tk.StringVar(value=next(label for label,key in module_labels.items() if key=='opportunity'))
    ttk.Label(row,text=labels[0]).pack(side=side)
    ttk.Combobox(row,textvariable=module,values=list(module_labels),state='readonly',width=36).pack(side=side,padx=4)
    group=tk.StringVar(value='research');command=tk.StringVar(value='discover')
    row2=ttk.Frame(frame);row2.pack(fill='x',pady=4)
    ttk.Label(row2,text=labels[2]).pack(side=side)
    groups=ttk.Combobox(row2,textvariable=group,values=list(GROUPS),state='readonly',width=16);groups.pack(side=side,padx=4)
    ttk.Label(row2,text=labels[3]).pack(side=side)
    commands=ttk.Combobox(row2,textvariable=command,state='readonly',width=24);commands.pack(side=side,padx=4)
    panel=ttk.Panedwindow(frame,orient='vertical');panel.pack(fill='both',expand=True)
    area=ttk.Frame(panel);result_area=ttk.Frame(panel);panel.add(area,weight=1);panel.add(result_area,weight=1)
    canvas=tk.Canvas(area,height=200,highlightthickness=0);scroll=ttk.Scrollbar(area,orient='vertical',command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');canvas.pack(side=side,fill='both',expand=True)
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
            from .presentation import field_label
            name=f['name'];kind=f['kind'];title=field_label(lang,name)+(' ('+labels[8]+')' if f['required'] else '')
            ttk.Label(form,text=title).grid(row=i,column=2 if rtl else 0,sticky=edge,padx=4,pady=3)
            var=tk.BooleanVar(value=False) if kind=='boolean' else tk.StringVar()
            variables[name]=var
            if kind=='boolean': widget=ttk.Checkbutton(form,variable=var)
            elif f['choices']:widget=ttk.Combobox(form,textvariable=var,values=f['choices'],state='readonly')
            else:widget=ttk.Entry(form,textvariable=var,justify='right' if rtl else 'left')
            widget.grid(row=i,column=1,sticky='ew',padx=4,pady=3)
            if kind=='path':ttk.Button(form,text=labels[9],command=lambda f=f,v=var:browse(f,v)).grid(row=i,column=0 if rtl else 2,padx=4)
            elif kind=='list':ttk.Label(form,text='JSON array').grid(row=i,column=0 if rtl else 2)
        canvas.yview_moveto(0)
    def select_group():
        choices=GROUPS[group.get()];commands['values']=choices
        command.set(choices[0]);rebuild()
    def open_module():
        # No job ID or production action is required merely to choose a module.
        selected=module_labels[module.get()]
        _,route=controller.run_form('mode-route',{'module':selected});show(route)
        group.set(MODULE_GROUPS[selected]);select_group()
        preferred={'pricing':'economics','quality':'audit','repair':'quality-diagnose',
                   'upgrade':'artifact-preview','convert':'blueprint-preview',
                   'package':'delivery-preview','maintenance':'catalog-list'}
        if selected in preferred:
            command.set(preferred[selected]);rebuild()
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
            if code:messagebox.showwarning(labels[7],error_message(lang,(data.get('error') or {}).get('code','CHECK_FAILED')),parent=parent)
        except (ValueError,OSError,KeyError,TypeError):
            show({'ok':False,'error':{'code':'INVALID_OR_CONFLICT'}})
            messagebox.showwarning(labels[7],tr['error_invalid'],parent=parent)
    ttk.Button(row,text=labels[1],command=open_module).pack(side=side,padx=4)
    footer=ttk.Frame(frame);footer.pack(fill='x',pady=4)
    ttk.Button(footer,text=labels[4],command=execute).pack(side=side)
    ttk.Button(footer,text=labels[5],command=lambda:show({})).pack(side=side,padx=4)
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
    lang=ui_language(controller);tr=words(lang);edge='e' if direction(lang)=='rtl' else 'w'
    tabs.add(workspace,text=tr['jobs']);tabs.add(operations,text=tr['operations'])
    _build_job_panel(workspace,controller);build_operation_panel(operations,controller)
    ttk.Label(frame,text=tr['notice']).pack(anchor=edge)
    def switch_language():
        from tkinter import messagebox, simpledialog
        from .locales import LANGUAGES
        # Explicit selection; persisted jobs and other language preferences are unchanged.
        code=simpledialog.askstring(tr['change'],tr['choose']+'\n'+', '.join(LANGUAGES),parent=root)
        if code not in LANGUAGES:return
        if not messagebox.askyesno(tr['confirm'],tr['switch_notice'],parent=root):return
        status,_=controller.run('setup','--language',code,confirm=lambda _:True)
        if status:messagebox.showerror(tr['operation_failed'],tr['error_invalid'],parent=root);return
        frame.destroy();build_window(root,controller)
    ttk.Button(frame,text=tr['change'],command=switch_language).pack(anchor=edge)
    return frame
