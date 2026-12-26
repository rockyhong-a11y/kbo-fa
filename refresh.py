# 다음 스포츠 스토브리그 페이지(KBO 공시·구단 발표 기준)에서 새로 계약한 FA를 data.json에 반영한다.
# 페이지가 예상과 다르면 예외로 끝나 기존 데이터를 그대로 둔다. 이미 계약 완료인 항목은 건드리지 않는다.
import datetime, html, json, re, sys

page = open(sys.argv[1], encoding='utf-8').read()
with open('data.json', encoding='utf-8') as f: d = json.load(f)

players = {}
for cls, body in re.findall(r'<li class="item_player ([^"]+)">(.*?)</li>', page, re.S):
    name = re.search(r'class="txt_name">([^<]+)<', body).group(1).strip()
    state = re.search(r'\bct_(open|stay|move)\b', cls).group(1)
    terms = re.search(r'class="txt_contract"><em[^>]*>[^<]*</em>([^<]+)<', body)
    players[name] = (state, html.unescape(terms.group(1)).strip() if terms else '')

known = {p['name'] for p in d['signed'] + d['unsigned']}
if set(players) != known:
    sys.exit('FA 명단 불일치: ' + ', '.join(sorted(set(players) ^ known)))

new = []
for p in d['unsigned']:
    state, terms = players[p['name']]
    if state == 'open' or not terms: continue  # 조건이 올라올 때까지 미계약으로 둔다
    team = p['detail'].split(' · ')[0]
    if state == 'move':
        to, terms = re.fullmatch(r'(\S+) 이적 · (.+)', terms).groups()
        head = team + ' → ' + to
    else:
        head = team + ' 잔류'
    terms = re.sub(r'(?<=억) (?=\d)|,', '', terms)
    new.append({'name': p['name'], 'detail': head + ' · ' + re.sub(r'(억|만)$', r'\1원', terms)})

d['signed'] = new + d['signed']
d['unsigned'] = [p for p in d['unsigned'] if p['name'] not in {n['name'] for n in new}]
stayed = sum(' 잔류 · ' in p['detail'] for p in d['signed'])
total = 0
for p in d['signed']:
    m = re.search(r'(?:(\d+)억)?(?:(\d+)만)?원', p['detail'])
    if m: total += int(m.group(1) or 0) * 10000 + int(m.group(2) or 0)
d['summary'] = {'stayed': stayed, 'moved': len(d['signed']) - stayed,
                'totalAmountText': f'{total // 10000}억' + (f'{total % 10000}만' if total % 10000 else '') + '원'}

d['checkedAt'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')
with open('data.json', 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=2)
with open('checked-at.json', 'w', encoding='utf-8') as f: f.write(json.dumps({'checkedAt': d['checkedAt']}, indent=2) + '\n')
print('새 계약:', new or '없음', '·', d['summary'], '· 미계약', len(d['unsigned']))
