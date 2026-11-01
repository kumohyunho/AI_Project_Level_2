# 파일 역할: 성능 비교 조건을 입력받고 작업 스레드의 측정 결과를 표와 그래프로 표시한다.
"""실측 성능 표와 Tk Canvas 그래프. 작업 스레드는 Tk 위젯을 호출하지 않는다."""
import csv
from .csv_files import open_numbered_csv
import math
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from .theme import banner
from ..core.registry import ALGORITHMS
from ..analysis.comparison import compare_n

METRICS = {'실행 시간 (초)':'seconds','후보 칸 확인':'attempts','유효 배치 (완전탐색)':'valid_placements',
           '초기 퀸 배치 (최소 충돌)':'initial_assignments','퀸 이동 (최소 충돌)':'moves','백트래킹 (완전탐색)':'backtracks',
           '후보 집합 계산':'domain_checks','발생 이벤트 수':'events'}
SCOPES = {'첫 해 찾기 (7종)':'first', '모든 해 탐색 (6종)':'all'}

COLORS = ['#3467ad','#d46b20','#23836e','#a34591','#9a7926','#6456bf','#b73850']

# 클래스 역할: 알고리즘별 첫 해 또는 모든 해 탐색을 같은 조건에서 측정하는 독립 창이다.
class ComparisonWindow(tk.Toplevel):
    # 함수 기능: 측정 상태와 취소 이벤트·결과 큐를 준비하고 UI와 주기적인 큐 조회를 시작한다.
    def __init__(self,host):
        super().__init__(host)
        self.host = host
        self.running = False
        self.closed = False
        self.rows = []
        self.cancel = threading.Event()
        self.messages = queue.Queue()
        self.poll_id = None
        self.title('알고리즘 성능 비교 · 실제 측정')
        # 화면 크기에 맞춰 초기 창을 제한한다.
        width = min(1240, self.winfo_screenwidth()-80)
        height = min(920, self.winfo_screenheight()-100)
        self.geometry(f'{width}x{height}')
        self.minsize(min(950,width),min(640,height))
        self.protocol('WM_DELETE_WINDOW',self.close)
        self._build()
        self._sync()
        self.poll_id = self.after(50,self._poll)

    # 함수 기능: 알고리즘·목표·N·반복 선택, 지표 전환, 그래프, 결과 표와 CSV 저장 UI를 구성한다.
    def _build(self):
        # 결과 영역은 측정 시작까지 숨기고 같은 창 오른쪽에 펼친다.
        self.panes = ttk.Panedwindow(self,orient='horizontal')
        self.panes.pack(fill='both',expand=True)
        self.main_panel = ttk.Frame(self.panes)
        self.result_panel = ttk.Frame(self.panes)
        self.panes.add(self.main_panel,weight=2)
        self.table_visible = False
        banner(self.main_panel, '알고리즘 성능 비교', '같은 조건에서 측정한 실행 시간과 탐색량을 비교하세요.')
        top = ttk.Frame(self.main_panel,padding=12)
        top.pack(fill='x')
        ttk.Label(top,text='비교할 알고리즘 선택',font=('맑은 고딕',13,'bold')).pack(anchor='w')
        selection = ttk.Frame(top)
        selection.pack(fill='x',pady=6)
        self.selected = {}
        self.checks = []
        self.check_by_mode = {}
        for i,(key,(label,_)) in enumerate(ALGORITHMS.items()):
            self.selected[key] = tk.BooleanVar(value=True)
            check = ttk.Checkbutton(selection,text=label,variable=self.selected[key])
            check.grid(row=i//3,column=i%3,sticky='w',padx=(0,20),pady=3)
            self.checks.append(check)
            self.check_by_mode[key] = check
        scope_row = ttk.Frame(top)
        scope_row.pack(fill='x')
        ttk.Label(scope_row,text='비교 목표').pack(side='left')
        self.scope = tk.StringVar(value='첫 해 찾기 (7종)')
        self.scope_input = ttk.Combobox(scope_row,textvariable=self.scope,values=list(SCOPES),state='readonly',width=24)
        self.scope_input.pack(side='left',padx=8)
        self.scope_input.bind('<<ComboboxSelected>>',lambda _e:self._scope_changed())
        ttk.Label(scope_row,text='최소 충돌은 해 하나 탐색 전용입니다.').pack(side='left')
        options = ttk.Frame(top)
        options.pack(fill='x',pady=6)
        ttk.Label(options,text='측정 N: 4 ~').pack(side='left')
        self.maximum = tk.StringVar(value='9')
        self.n_input = ttk.Combobox(options,textvariable=self.maximum,values=list(range(4,11)),state='readonly',width=4)
        self.n_input.pack(side='left',padx=5)
        ttk.Label(options,text='반복').pack(side='left',padx=(12,0))
        self.repeats = tk.StringVar(value='3')
        self.repeat_input = ttk.Combobox(options,textvariable=self.repeats,values=[1,3,5],state='readonly',width=4)
        self.repeat_input.pack(side='left',padx=5)
        self.start_button = ttk.Button(options,text='성능 비교 시작',style='Primary.TButton',command=self.start)
        self.start_button.pack(side='left',padx=10)
        self.stop_button = ttk.Button(options,text='중단',command=self.stop)
        self.stop_button.pack(side='left')
        self.export_button = ttk.Button(options,text='측정값 CSV 저장',command=self.export)
        self.export_button.pack(side='left',padx=10)
        ttk.Label(top,text='공통 조건: 빈 보드 · 선택한 동일 목표 · 화면 표시/해 목록 저장 제외 · 반복 중앙값\n'
                  '이벤트 생성 비용은 포함합니다. 후보 수가 적어도 후보 집합 계산 비용 때문에 더 빠르다고 보장하지 않습니다.',wraplength=1050).pack(anchor='w',pady=4)
        self.status = tk.StringVar(value='측정을 시작하면 표와 그래프가 표시됩니다.')
        ttk.Label(top,textvariable=self.status).pack(anchor='w',pady=4)
        # 그래프와 결과 표는 같은 창의 좌우 패널에서 동일한 측정값을 표시한다.
        graph_frame = ttk.Frame(self.main_panel)
        graph_frame.pack(fill='both',expand=True,padx=12,pady=(0,12))
        result_header = ttk.Frame(self.result_panel,padding=10)
        result_header.pack(fill='x')
        ttk.Label(result_header,text='측정 결과 표',style='Section.TLabel').pack(side='left')
        ttk.Button(result_header,text='접기',command=self.hide_table).pack(side='right')
        ttk.Label(self.result_panel,textvariable=self.status,padding=(10,0),
                  wraplength=360).pack(fill='x')
        table_frame = ttk.Frame(self.result_panel,padding=10)
        table_frame.pack(fill='both',expand=True)
        self.table_button = ttk.Button(top,text='결과 표 펼치기',command=self.show_table)
        self.table_button.pack(anchor='e')
        controls = ttk.Frame(graph_frame,padding=(0,0))
        controls.pack(fill='x')
        self.metric = tk.StringVar(value='실행 시간 (초)')
        metric_input = ttk.Combobox(controls,textvariable=self.metric,values=list(METRICS),state='readonly',width=24)
        metric_input.pack(side='left')
        metric_input.bind('<<ComboboxSelected>>',lambda _e:self.draw())
        self.logarithmic = tk.BooleanVar(value=False)
        ttk.Checkbutton(controls,text='로그 눈금',variable=self.logarithmic,command=self.draw).pack(side='left',padx=12)
        ttk.Label(controls,text='첫 해 비교는 성공 횟수도 확인하세요. 한도 미발견 시간도 포함합니다.').pack(side='left')
        self.canvas = tk.Canvas(graph_frame,background='white',highlightthickness=0,height=290)
        self.canvas.pack(fill='both',expand=True,padx=12,pady=8)
        self.canvas.bind('<Configure>',lambda _e:self.draw())
        table_frame.rowconfigure(0,weight=1)
        table_frame.columnconfigure(0,weight=1)
        keys = ('n','name','count','success','seconds','range','attempts','placements','domains')
        self.table = ttk.Treeview(table_frame,columns=keys,show='headings',height=6)
        headers = ['N','알고리즘','해 중앙값','성공/반복','중앙값(초)','최소~최대(초)','후보 확인','종류별 배치/이동','후보집합 계산']
        widths = [35,155,70,75,90,120,80,165,90]
        for key,label,width in zip(keys,headers,widths):
            self.table.heading(key,text=label)
            self.table.column(key,width=width,anchor='center',minwidth=width,stretch=False)
        scrollbar = ttk.Scrollbar(table_frame,orient='vertical',command=self.table.yview)
        # 열 너비를 유지하고 좁은 창에서는 가로 스크롤로 나머지 열을 확인한다.
        horizontal = ttk.Scrollbar(table_frame,orient='horizontal',command=self.table.xview)
        self.table.configure(yscrollcommand=scrollbar.set,xscrollcommand=horizontal.set)
        self.table.grid(row=0,column=0,sticky='nsew')
        scrollbar.grid(row=0,column=1,sticky='ns')
        horizontal.grid(row=1,column=0,sticky='ew')
        note = ttk.Label(table_frame,text='시간·성공 횟수를 함께 비교하세요. 유효 배치는 안전한 퀸 추가, 초기 배치는 충돌을 허용한 무작위 배치, 이동은 최소 충돌 열 선택 횟수입니다.\n'
                  '중단하면 선택 알고리즘 모두의 반복 측정이 끝난 N까지만 유지합니다. 해당 없는 통계는 —로 표시하며 그래프에서 제외합니다. 수치는 반복 중앙값입니다. 최소 충돌은 반복별 다른 고정 시드를 사용합니다.',wraplength=600)
        note.grid(row=2,column=0,columnspan=2,sticky='ew',pady=(8,0))
        table_frame.bind('<Configure>',lambda event:note.configure(wraplength=max(240,event.width-24)))

    # 함수 기능: 같은 창 오른쪽에 결과 패널을 추가하고 화면 범위 내에서 창을 넓힌다.
    def show_table(self):
        if self.closed or self.table_visible:
            return
        self.table_visible = True
        self.panes.add(self.result_panel,weight=1)
        self.table_button.configure(state='disabled')
        self.update_idletasks()
        width = min(self.winfo_screenwidth()-60,max(self.winfo_width(),1500))
        height = self.winfo_height()
        x = max(0,min(self.winfo_x(),self.winfo_screenwidth()-width-30))
        y = max(0,self.winfo_y())
        self.geometry(f'{width}x{height}+{x}+{y}')
        self.update_idletasks()
        self.panes.sashpos(0,int(self.panes.winfo_width()*0.66))

    # 함수 기능: 측정값을 보존한 채 오른쪽 표만 접는다.
    def hide_table(self):
        if self.table_visible:
            self.panes.forget(self.result_panel)
            self.table_visible = False
            self.table_button.configure(state='normal')

    # 함수 기능: 측정 상태와 목표에 따라 입력·실행·중단·저장 및 최소 충돌 선택 가능 여부를 갱신한다.
    def _sync(self):
        self.start_button.configure(state='disabled' if self.running else 'normal')
        self.stop_button.configure(state='normal' if self.running else 'disabled')
        self.export_button.configure(state='normal' if self.rows and not self.running else 'disabled')
        for widget in self.checks: widget.configure(state='disabled' if self.running else 'normal')
        self.check_by_mode['min_conflicts'].configure(state='disabled' if self.running or SCOPES[self.scope.get()] == 'all' else 'normal')
        for widget in (self.n_input,self.repeat_input,self.scope_input): widget.configure(state='disabled' if self.running else 'readonly')

    # 함수 기능: 첫 해·모든 해 목표에 맞춰 최소 충돌 선택을 바꾸고 이전 결과를 비운다.
    def _scope_changed(self):
        if self.running: return
        if SCOPES[self.scope.get()] == 'all': self.selected['min_conflicts'].set(False)
        else: self.selected['min_conflicts'].set(True)
        self.rows.clear()
        self.table.delete(*self.table.get_children())
        self.status.set('비교 목표 변경 · 새로 측정하세요.')
        self.draw()
        self._sync()

    # 함수 기능: 동시 작업과 알고리즘 선택을 확인하고 측정 상태를 초기화한 뒤 비교 작업 스레드를 시작한다.
    def start(self):
        if self.running: return
        if self.host.busy() or self.host.play_busy() or self.host.experiment_running:
            messagebox.showinfo('작업 진행 중','기본 탐색·플레이·성능 실험을 먼저 종료하세요.',parent=self)
            return
        modes = tuple(k for k,v in self.selected.items() if v.get())
        if not modes:
            messagebox.showerror('선택 필요','알고리즘을 하나 이상 선택하세요.',parent=self)
            return
        maximum,repeats = int(self.maximum.get()),int(self.repeats.get())
        scope = SCOPES[self.scope.get()]
        self.rows.clear()
        self.table.delete(*self.table.get_children())
        self.cancel.clear()
        self.running = True
        self.status.set('측정 준비 중')
        self.show_table()
        self._sync()
        self.host._sync()
        self.draw()
        # 함수 기능: 작업 스레드의 알고리즘·N·반복 진행 정보를 메시지 큐에 넣는다.
        def progress(mode,n,repeat,total): self.messages.put(('progress',(mode,n,repeat,total)))
        # 함수 기능: N별 비교를 수행해 완료된 행과 종료·오류 메시지를 큐로 보내며 Tk 위젯을 직접 다루지 않는다.
        def worker():
            try:
                for n in range(4,maximum+1):
                    rows = compare_n(modes,n,self.cancel,repeats,progress,scope)
                    if rows is None: break
                    self.messages.put(('rows',rows))
                self.messages.put(('end',self.cancel.is_set()))
            except Exception as exc:
                self.messages.put(('error',str(exc)))
        threading.Thread(target=worker,daemon=True,name='algorithm-comparison').start()

    # 함수 기능: 취소 이벤트를 설정하여 현재 계산이 안전한 지점에서 멈추도록 요청한다.
    def stop(self):
        if self.running:
            self.cancel.set()
            self.status.set('중단 요청 · 현재 계산 정리 중')

    # 함수 기능: 메인 스레드에서 큐 메시지를 읽어 표·그래프·상태 및 메인 창의 사용 가능 상태를 갱신한다.
    def _poll(self):
        self.poll_id = None
        if self.closed: return
        try:
            while True:
                kind,value = self.messages.get_nowait()
                if kind == 'progress':
                    mode,n,repeat,total = value
                    self.status.set(f'N={n} · {ALGORITHMS[mode][0]} · {repeat}/{total}회 측정 중')
                elif kind == 'rows':
                    self.rows.extend(value)
                    for r in value:
                        self.table.insert('', 'end',values=(r['n'],r['label'],r['count'],f"{r['successes']}/{r['repeats']}",f"{r['seconds']:.6f}",
                            f"{r['min_seconds']:.6f}~{r['max_seconds']:.6f}",r['attempts'],(f"초기 {r['initial_assignments']} / 이동 {r['moves']}" if r['family']=='local_search' else f"유효 {r['valid_placements']}"),r['domain_checks'] if r['domain_checks'] is not None else '—'))
                    self.draw()
                elif kind in ('end','error'):
                    self.running = False
                    self.status.set(('오류: '+value) if kind=='error' else ('중단 · 완료된 N만 유지' if value else '측정 완료 · 그래프 항목을 바꿔 비교하세요.'))
                    self._sync()
                    self.host._sync()
        except queue.Empty: pass
        self.poll_id = self.after(50,self._poll)

    # 함수 기능: 선택 지표의 실제 측정값을 선형 또는 로그 눈금으로 변환하여 축·눈금·알고리즘별 선과 범례를 그린다.
    def draw(self):
        c = self.canvas
        c.delete('all')
        width,height = max(c.winfo_width(),300),max(c.winfo_height(),180)
        if not self.rows:
            c.create_text(width/2,height/2,text='측정 후 실제 결과를 그래프로 표시합니다.',fill='#64748b')
            return
        metric = METRICS[self.metric.get()]
        logarithmic = self.logarithmic.get()
        transform = (lambda x:math.log10(max(x,1e-9))) if logarithmic else float
        values = [transform(r[metric]) for r in self.rows if r[metric] is not None]
        if not values:
            c.create_text(width/2,height/2,text='선택한 알고리즘에 해당하는 통계가 없습니다.',fill='#64748b')
            return
        ymin,ymax = (min(values),max(values)) if logarithmic else (0,max(values))
        if ymax<=ymin: ymax=ymin+1
        else: ymax += (ymax-ymin)*.08
        ns = sorted({r['n'] for r in self.rows})
        xmin,xmax = min(ns),max(ns)
        left,right,top,bottom = 95,width-25,28,height-90
        bottom = max(top+40,bottom)
        # 함수 기능: N을 그래프 가로 좌표로 변환하며 측정 N이 하나이면 가운데에 배치한다.
        def x(n): return (left+right)/2 if xmax==xmin else left+(n-xmin)/(xmax-xmin)*(right-left)
        # 함수 기능: 선택 지표 값을 현재 눈금과 그래프 범위에 맞는 세로 좌표로 변환한다.
        def y(v): return bottom-(transform(v)-ymin)/(ymax-ymin)*(bottom-top)
        for i in range(5):
            value = ymin+(ymax-ymin)*i/4
            yy = bottom-(bottom-top)*i/4
            c.create_line(left,yy,right,yy,fill='#e2e8f0')
            actual = 10**value if logarithmic else value
            label = f'{actual:.3g}' if logarithmic or metric=='seconds' else f'{actual:,.0f}'
            c.create_text(left-8,yy,text=label,anchor='e',fill='#475569')
        c.create_line(left,top,left,bottom,right,bottom,fill='#64748b')
        c.create_text(left,12,text=self.metric.get()+(' · 로그 눈금 (0은 1e-9에 표시)' if logarithmic else ''),anchor='w')
        for n in ns:
            c.create_text(x(n),bottom+14,text=str(n))
        c.create_text(right,bottom+14,text='N',anchor='w')
        for i,(mode,(label,_)) in enumerate(ALGORITHMS.items()):
            rows = sorted((r for r in self.rows if r['algorithm']==mode and r[metric] is not None),key=lambda r:r['n'])
            if not rows: continue
            color = COLORS[i]
            points = [(x(r['n']),y(r[metric])) for r in rows]
            if len(points)>1: c.create_line(*[v for p in points for v in p],fill=color,width=2)
            for xx,yy in points: c.create_oval(xx-3,yy-3,xx+3,yy+3,fill=color,outline=color)
            lx = 20+(i%3)*(width-30)/3
            ly = bottom+40+(i//3)*21
            c.create_line(lx,ly,lx+18,ly,fill=color,width=3)
            c.create_text(lx+23,ly,text=label,anchor='w',font=('맑은 고딕',9))

    # 함수 기능: 완료된 비교 결과 사전 목록을 헤더가 있는 UTF-8 BOM CSV로 저장한다.
    def export(self):
        if self.running or not self.rows: return
        path = filedialog.asksaveasfilename(parent=self,defaultextension='.csv',confirmoverwrite=False,initialfile='algorithm_comparison.csv',filetypes=[('CSV','*.csv')])
        if not path: return
        try:
            with open_numbered_csv(path) as f:
                path = f.name
                writer = csv.DictWriter(f,fieldnames=list(self.rows[0]))
                writer.writeheader()
                writer.writerows(self.rows)
            messagebox.showinfo('저장 완료',f'저장했습니다.\n{path}',parent=self)
        except OSError as exc: messagebox.showerror('저장 실패',str(exc),parent=self)

    # 함수 기능: 창 종료 상태를 표시하고 측정 취소와 큐 조회 예약 해제를 수행한다.
    def shutdown(self):
        self.closed = True
        self.cancel.set()
        if self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    # 함수 기능: 측정 중이면 중단 여부를 확인하고, 측정이 끝났으면 창을 닫고 메인 창의 참조와 버튼 상태를 정리한다.
    def close(self):
        if self.running:
            if messagebox.askyesno('측정 중','측정을 중단할까요? 정리 후 창을 닫을 수 있습니다.',parent=self): self.stop()
            return
        self.shutdown()
        self.host.comparison_window = None
        self.destroy()
        self.host._sync()
