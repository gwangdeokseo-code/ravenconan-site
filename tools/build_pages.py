#!/usr/bin/env python3
"""한 장짜리 원본(homepage/index.html)을 메뉴별 여러 페이지로 나눠 github-pages/ 에 만듭니다.
원본 글을 고친 뒤 이 파일을 다시 실행하면 모든 페이지가 같이 바뀝니다.
사용법: python3 build_pages.py [원본 경로] [출력 폴더]
"""
import json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name('index.html'))
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent.parent / 'github-pages')
SITE = 'https://ravenconan.com/'

# 페이지 구성: (파일, 메뉴 이름, 제목, 설명, 들어갈 섹션)
PAGES = [
    ('index.html', '홈', '레이븐 탐정사무소 | 광명 민간조사(탐정) 사무소', None,
     ['hero', 'service', 'safe', 'more', 'ask1']),
    ('process.html', '진행 절차', '진행 절차와 상담 준비 | 레이븐 탐정사무소',
     '레이븐 탐정사무소의 상담부터 자료 폐기까지 5단계 진행 절차와, 첫 상담 전에 준비할 것·하지 말아야 할 것을 안내합니다.',
     ['steps', 'prep', 'ask1']),
    ('method.html', '조사 방법', '합법적인 조사 방법과 확인 가능한 정보 | 레이븐 탐정사무소',
     '레이븐 탐정사무소가 쓰는 합법적인 조사 방법과 하지 않는 일, 대표 자격 등 확인할 수 있는 정보를 안내합니다.',
     ['no', 'trust', 'ask1']),
    ('cost.html', '비용·환불', '비용과 환불 기준 | 레이븐 탐정사무소',
     '외도·가출인 조사 60만원부터. 레이븐 탐정사무소의 비용 구성, 대표 가격, 환불 기준을 계약 전에 공개합니다.',
     ['cost', 'ask1']),
    ('faq.html', '자주 묻는 질문', '자주 묻는 질문 | 레이븐 탐정사무소',
     '탐정 상담 비용, 지역, 조사 방법, 증거·법률, 비밀 유지와 자격에 관해 자주 묻는 질문과 답입니다.',
     ['faq', 'ask2']),
    ('contact.html', '상담 신청·위치', '상담 신청과 상담 방식·위치 | 레이븐 탐정사무소',
     '카카오톡·텔레그램 또는 문의 양식으로 상담을 신청하세요. 수도권(서울·인천·경기)에서 의뢰인이 정한 장소로 찾아갑니다.',
     ['map', 'contact']),
]

# 홈 화면에 넣는 '더 알아보기' 안내 카드
MORE = '''<section class="band alt" id="more"><div class="wrap">
  <h2>더 알아보기</h2>
  <p class="lead">궁금한 내용만 골라서 보세요.</p>
  <div class="cols morecards">
    <a class="pan" href="process.html"><h3>진행 절차 →</h3><p>상담부터 자료 폐기까지 5단계와 첫 상담 준비</p></a>
    <a class="pan" href="method.html"><h3>조사 방법 →</h3><p>합법적인 조사 방법, 하지 않는 일, 확인 가능한 정보</p></a>
    <a class="pan" href="cost.html"><h3>비용·환불 →</h3><p>외도·가출인 조사 60만원부터, 환불 기준</p></a>
    <a class="pan" href="faq.html"><h3>자주 묻는 질문 →</h3><p>비용·지역·증거·비밀 유지에 관한 질문과 답</p></a>
    <a class="pan" href="contact.html"><h3>상담 신청·위치 →</h3><p>카카오톡·텔레그램·문의 양식, 찾아가는 지역</p></a>
  </div>
</div></section>
'''
EXTRA_CSS = '''
.morecards a.pan{display:block;text-decoration:none;color:inherit}
.morecards a.pan:hover{border-color:var(--red)}
.morecards h3{color:var(--red)}
.menu a[aria-current=page]{color:#fff;box-shadow:inset 0 -2px 0 var(--red)}
'''

src = SRC.read_text(encoding='utf-8')
head, rest = src.split('<body>', 1)
pre_main, rest = rest.split('<main id="top">', 1)
main, post_main = rest.split('</main>', 1)

# 섹션 나누기
parts = re.split(r'(?m)^(?=<section )', main)
sections, ask_n = {}, 0
for p in parts:
    if not p.startswith('<section'):
        continue
    m = re.match(r'<section[^>]*\bid="([^"]+)"', p)
    if m:
        key = m.group(1)
    elif 'class="band hero"' in p[:60]:
        key = 'hero'
    elif 'class="band ask"' in p[:60]:
        ask_n += 1
        key = f'ask{ask_n}'
    else:
        raise SystemExit('알 수 없는 섹션: ' + p[:80])
    sections[key] = p
sections['more'] = MORE

needed = {k for _, _, _, _, ks in PAGES for k in ks} - {'more'}
missing = needed - sections.keys()
if missing:
    raise SystemExit(f'원본에 없는 섹션: {missing}')

# 어느 id가 어느 페이지에 있는지
id_page = {}
for fn, _, _, _, keys in PAGES:
    for k in keys:
        for i in re.findall(r'\bid="([^"]+)"', sections[k]):
            id_page.setdefault(i, fn)
id_page['top'] = 'index.html'

# JSON-LD 두 개: 사무소 정보(홈), FAQ(자주 묻는 질문)
lds = re.findall(r'<script type="application/ld\+json">.*?</script>\n?', head, re.S)
ld_org = next(x for x in lds if '"ProfessionalService"' in x)
ld_faq = next(x for x in lds if '"FAQPage"' in x)
head_base = head
for x in lds:
    head_base = head_base.replace(x, '')
head_base = head_base.replace('</style>', EXTRA_CSS + '</style>', 1)

def menu_html(cur):
    items = [f'<a href="{fn}"' + (' aria-current="page"' if fn == cur else '') + f'>{name}</a>'
             for fn, name, *_ in PAGES if fn != 'index.html']
    return '<nav class="menu" aria-label="홈페이지 메뉴">\n    ' + ''.join(items) + '\n  </nav>'

def fix_links(html, cur):
    def rep(m):
        i = m.group(1)
        pg = id_page.get(i)
        if pg is None or pg == cur:
            return m.group(0)
        return f'href="{pg}#{i}"'
    return re.sub(r'href="#([^"]+)"', rep, html)

OUT.mkdir(parents=True, exist_ok=True)
for fn, name, title, desc, keys in PAGES:
    url = SITE if fn == 'index.html' else SITE + fn
    h = head_base
    h = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', h, count=1)
    h = h.replace('<link rel="canonical" href="https://ravenconan.com/">', f'<link rel="canonical" href="{url}">')
    h = h.replace('<meta property="og:url" content="https://ravenconan.com/">', f'<meta property="og:url" content="{url}">')
    if desc:
        h = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', h, count=1)
        h = h.replace('<meta property="og:title" content="레이븐 탐정사무소">', f'<meta property="og:title" content="{title}">')
    ld = ld_org if fn == 'index.html' else (ld_faq if fn == 'faq.html' else '')
    h = h.replace('</head>', ld + '</head>', 1)
    top = re.sub(r'<nav class="menu"[^>]*>.*?</nav>', menu_html(fn), pre_main, count=1, flags=re.S)
    top = top.replace('<a class="cta" href="#contact">', '<a class="cta" href="contact.html#contact">')
    body = ''.join(sections[k] + '\n' for k in keys)
    page = h + '<body>' + top + '<main id="top">\n' + body + '</main>' + post_main
    page = fix_links(page, fn)
    (OUT / fn).write_text(page, encoding='utf-8')
    print('만듦:', fn, len(page) // 1024, 'KB')

# 사이트맵
urls = ''.join(f'  <url><loc>{SITE if fn == "index.html" else SITE + fn}</loc></url>\n' for fn, *_ in PAGES)
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n', encoding='utf-8')
for x in (ld_org, ld_faq):
    json.loads(re.search(r'>(.*)</script>', x, re.S).group(1))
print('사이트맵·JSON-LD 확인 끝')
