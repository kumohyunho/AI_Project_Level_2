# 파일 역할: 공통 색상·글꼴·ttk 위젯 스타일과 상단 배너를 구성한다.
"""공통 색상·글꼴·위젯 스타일. 외부 패키지 없이 ttk로 구성한다."""
from tkinter import ttk, font

BACKGROUND = '#edf2f8'
SURFACE = '#ffffff'
INK = '#172b46'
BLUE = '#245edb'
NAVY = '#132846'


# 함수 기능: 사용 가능한 한국어 글꼴을 선택하고 버튼·입력·메뉴 이동·표·스크롤바의 공통 색상과 상태별 스타일을 설정한다.
def apply_theme(root):
    available = set(font.families(root))
    family = next((name for name in ('맑은 고딕', 'Malgun Gothic', 'Noto Sans CJK KR')
                   if name in available), 'TkDefaultFont')
    root.option_add('*Font', (family, 11))
    root.option_add('*TCombobox*Listbox.font', (family, 11))
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', font=(family, 11), background=SURFACE, foreground=INK)
    style.configure('TFrame', background=SURFACE)
    style.configure('Background.TFrame', background=BACKGROUND)
    style.configure('Banner.TFrame', background=NAVY)
    style.configure('TLabel', background=SURFACE, foreground=INK)
    style.configure('Title.TLabel', font=(family, 21, 'bold'))
    style.configure('BannerTitle.TLabel', font=(family, 23, 'bold'), background=NAVY, foreground='white')
    style.configure('BannerSub.TLabel', font=(family, 10), background=NAVY, foreground='#c4d5ef')
    style.configure('Badge.TLabel', font=(family, 10, 'bold'), background='#24476e', foreground='#c4f2e3', padding=(14, 8))
    style.configure('Section.TLabel', font=(family, 12, 'bold'), foreground=BLUE)
    style.configure('Muted.TLabel', font=(family, 10), foreground='#4c617b')
    style.configure('Status.TLabel', font=(family, 12, 'bold'), background='#eaf1ff', foreground='#1947a7', padding=(10, 12))
    style.configure('Preview.TLabel', font=(family, 14, 'bold'), foreground='#1947a7', padding=(0, 6))
    style.configure('TButton', padding=(12, 8), background='#f1f5fb', foreground=INK,
                    bordercolor='#d3dfed', lightcolor='#f1f5fb', darkcolor='#f1f5fb', relief='flat', borderwidth=1)
    style.map('TButton', background=[('disabled', '#f3f5f8'), ('pressed', '#cdddf5'), ('active', '#e0eaff')],
              foreground=[('disabled', '#718096')], bordercolor=[('focus', BLUE)])
    for name, color, hover in (('Primary', BLUE, '#194dbd'), ('Danger', '#b33c4d', '#942d3c')):
        style.configure(name+'.TButton', font=(family, 11, 'bold'), background=color, foreground='white',
                        bordercolor=color, lightcolor=color, darkcolor=color)
        style.map(name+'.TButton', background=[('disabled', '#e3e8f0'), ('pressed', hover), ('active', hover)],
                  foreground=[('disabled', '#69798f'), ('!disabled', 'white')])
    # 표시 원이 없는 라디오 버튼도 키보드 초점과 선택 상태의 의미를 유지한다.
    for name in ('Nav.TRadiobutton', 'Algorithm.TRadiobutton'):
        style.layout(name, style.layout('Toolbutton'))
        style.configure(name, padding=(14, 10), background='#f0f4fa', foreground='#344d6b',
                        font=(family, 11, 'bold'), borderwidth=1, bordercolor='#b9c9dd', relief='solid', lightcolor='#b9c9dd', darkcolor='#b9c9dd')
        style.map(name, background=[('disabled', '#f3f5f8'), ('selected', '#e3edff'), ('active', '#e8effa')],
                  foreground=[('disabled', '#718096'), ('selected', '#174cae')],
                  bordercolor=[('focus', BLUE), ('selected', '#7fa9f6')])
    style.configure('Nav.TRadiobutton', padding=(16, 11), relief='solid', borderwidth=1,
                    bordercolor='#aebfd6', lightcolor='#aebfd6', darkcolor='#aebfd6')
    style.map('Nav.TRadiobutton', background=[('selected', BLUE), ('active', '#dce8fb')],
              foreground=[('selected', 'white')])
    style.configure('TCheckbutton', padding=(3, 6), background=SURFACE)
    style.configure('TRadiobutton', padding=(3, 5), background=SURFACE)
    style.map('TCheckbutton', background=[('active', '#eef4ff')])
    style.configure('TCombobox', padding=6, fieldbackground=SURFACE, bordercolor='#bdcde0', arrowsize=15)
    style.map('TCombobox', fieldbackground=[('readonly', SURFACE), ('disabled', '#edf1f6')],
              foreground=[('readonly', INK), ('disabled', '#718096')], selectbackground=[('readonly', '#dce8ff')],
              selectforeground=[('readonly', INK)])
    style.configure('TEntry', padding=6, fieldbackground=SURFACE, bordercolor='#bdcde0')
    style.configure('TSpinbox', padding=6, fieldbackground=SURFACE, bordercolor='#bdcde0')
    style.configure('TLabelframe', bordercolor='#dce5f0', borderwidth=1, relief='solid', background=SURFACE)
    style.configure('TLabelframe.Label', foreground=BLUE, background=SURFACE, font=(family, 11, 'bold'))
    style.configure('Treeview', rowheight=34, background=SURFACE, fieldbackground=SURFACE, foreground=INK,
                    bordercolor='#dce5f0', font=(family, 10))
    style.configure('Treeview.Heading', padding=(8, 10), background='#e7eef9', foreground='#243e61', font=(family, 10, 'bold'))
    style.map('Treeview', background=[('selected', '#dce9ff')], foreground=[('selected', '#133e8f')])
    style.configure('Vertical.TScrollbar', background='#cfdaea', troughcolor='#f1f5fb', borderwidth=0, arrowsize=12)
    style.configure('TSeparator', background='#dce5f0')
    root.configure(background=BACKGROUND)


# 함수 기능: 제목·부제와 선택적 배지를 갖는 상단 배너 프레임을 만들어 배치하고 반환한다.
def banner(master, title, subtitle, badge=None):
    frame = ttk.Frame(master, style='Banner.TFrame', padding=(24, 18))
    frame.pack(fill='x')
    if badge:
        ttk.Label(frame, text=badge, style='Badge.TLabel').pack(side='right', padx=(20, 0))
    ttk.Label(frame, text=title, style='BannerTitle.TLabel').pack(anchor='w')
    ttk.Label(frame, text=subtitle, style='BannerSub.TLabel').pack(anchor='w', pady=(6, 0))
    return frame
