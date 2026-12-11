"""WBES country diagnostic: automatic API retrieval, peer benchmarking and PDF.
Python 3.8+; run python main.py --country Uganda. See README.md.
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import statistics
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
API = 'https://api.worldbank.org/v2'
SOURCE = 13
YEAR = dt.datetime.now(dt.timezone.utc).year
# Select only measures whose interpretation is clear; each pattern selects one series.
# All biggest-obstacle series are discovered independently from the official catalog.
RULES = [
    ('performance', 'Real annual sales growth', r'real annual sales growth', 1),
    ('performance', 'Annual employment growth', r'annual employment growth', 1),
    ('finance', 'Firms with bank loan or line of credit', r'firms.*(?:bank loan|line of credit)', 1),
    ('finance', 'Firms using banks to finance investment', r'firms.*using banks.*finance investment', 1),
    ('infrastructure', 'Firms experiencing electrical outages', r'firms.*experienc.*electrical outages', -1),
    ('corruption', 'Bribery incidence', r'^bribery incidence', -1),
    ('regulation', 'Management time spent on regulation', r'(?:senior management time|management.s time).*regulation', -1),
    ('competition', 'Firms competing with informal firms', r'firms.*compet.*(?:unregistered|informal firms)', -1),
    ('innovation', 'Firms introducing new products/services', r'firms.*introduc.*new product', 1),
    ('finance', 'Access to finance as a major constraint', r'access to finance.*major constraint|firms.*access to finance.*major obstacle', -1),
    ('infrastructure', 'Electricity as a major constraint', r'electricity.*major constraint|firms.*electricity.*major obstacle', -1),
]


def http_json(url, body=None, headers=None, timeout=35):
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                     headers={'User-Agent': 'WBES-country-diagnostic/1.0', **(headers or {})})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def wb(path, **params):
    """World Bank V2 pagination; fail explicitly on API messages."""
    rows, page = [], 1
    while True:
        url = API + path + '?' + urllib.parse.urlencode({'format': 'json', 'per_page': 10000, 'page': page, **params})
        payload = http_json(url)
        if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[0], dict) or 'pages' not in payload[0]:
            raise RuntimeError('Unexpected World Bank response: ' + str(payload)[:350])
        rows.extend(payload[1] or [])
        if page >= int(payload[0]['pages']):
            return rows
        page += 1


def country_metadata():
    return {c['id']: c for c in wb('/country') if c.get('region', {}).get('id') not in ('', 'NA', None)}


def resolve(name, countries):
    q = name.strip().casefold()
    for code, c in countries.items():
        if q in {code.casefold(), c.get('iso2Code', '').casefold(), c['name'].casefold()}:
            return code
    raise ValueError('Country not recognized: ' + name + '. Use a World Bank ISO3 code.')


def series_catalog():
    entries = wb('/indicator', source=SOURCE)
    entries = [e for e in entries if str(e.get('source', {}).get('id', SOURCE)) == str(SOURCE)]
    selected = {}
    for topic, label, pattern, direction in RULES:
        matches = [e for e in entries if re.search(pattern, e['name'], re.I) and
                   not re.search(r'\b(?:small|medium|large|female-owned|male-owned|manufacturing|services) firms\b', e['name'], re.I)]
        if matches:
            e = min(matches, key=lambda x: (len(x['name']), x['id']))
            selected[e['id']] = dict(indicator=e['name'], topic=topic, direction=direction, unit='%', code=e['id'])
    for e in entries:
        if re.search(r'biggest obstacle', e['name'], re.I) and re.search(r'percent|percentage|\(\%\)', e['name'], re.I):
            selected[e['id']] = dict(indicator=e['name'], topic='obstacle', direction=-1, unit='%', code=e['id'])
    if len(selected) < 5 or not any(e['topic'] == 'obstacle' for e in selected.values()):
        raise RuntimeError('WBES catalog does not contain the expected indicator definitions.')
    return selected


def fetch_series(countries, codes, start, end):
    """Request multi-indicator batches concurrently; keep nonmissing finite values only."""
    codes = list(codes)
    batches = [codes[i:i+5] for i in range(0, len(codes), 5)]
    def batch(ids):
        return wb('/country/' + countries + '/indicator/' + ';'.join(ids), source=SOURCE, date=f'{start}:{end}')
    output = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for items in pool.map(batch, batches):
            for x in items:
                v = x.get('value')
                if isinstance(v, (int, float)) and math.isfinite(v) and str(x.get('date', '')).isdigit():
                    output.append((x.get('countryiso3code'), int(x['date']), x['indicator']['id'], float(v)))
    return output


def median(values):
    return round(statistics.median(values), 2) if values else None


def rank_result(b):
    records = b['metrics']
    for r in records:
        r['gap_region'] = None if r['region_value'] is None else round(r['value'] - r['region_value'], 2)
        r['gap_income'] = None if r['income_value'] is None else round(r['value'] - r['income_value'], 2)
    comparable = [r for r in records if r['topic'] != 'obstacle' and r['unit'] == '%' and r['gap_region'] is not None]
    # Rank percentage-point differences against the regional benchmark; not a composite index.
    b['strengths'] = [r for r in sorted(comparable, key=lambda r: -r['gap_region']*r['direction']) if r['gap_region']*r['direction'] > 0][:5]
    b['weaknesses'] = [r for r in sorted(comparable, key=lambda r: r['gap_region']*r['direction']) if r['gap_region']*r['direction'] < 0][:5]
    b['obstacles'] = sorted([r for r in records if r['topic'] == 'obstacle'], key=lambda r: -r['value'])
    return b


def online(country, peers, window):
    countries = country_metadata()
    code = resolve(country, countries)
    target = countries[code]
    catalog = series_catalog()
    print(f'Discovered {len(catalog)} WBES series; retrieving {target["name"]}...', flush=True)
    own = fetch_series(code, catalog, 2006, YEAR)
    own = [x for x in own if x[2] in catalog]
    if not own:
        raise RuntimeError('No WBES values returned for target economy.')
    year = max(x[1] for x in own)
    target_values = {k: v for _, y, k, v in own if y == year}
    if not any(catalog[k]['topic'] == 'obstacle' for k in target_values) or len(target_values) < 5:
        raise RuntimeError(f'Latest year {year} has insufficient diagnostic coverage; no earlier values silently substituted.')
    print(f'Latest survey year: {year}. Retrieving comparator data...', flush=True)
    all_values = fetch_series('all', target_values, max(2006, year-window), min(YEAR, year+window))
    # Each economy contributes just one survey year; choose the nearest year, prefer earlier in ties.
    by_country = {}
    for c, y, k, v in all_values:
        if c in countries and c != code:
            by_country.setdefault(c, {}).setdefault(y, {})[k] = v
    chosen = {c: min(ys, key=lambda y: (abs(y-year), y > year, -len(ys[y]))) for c, ys in by_country.items()}
    region = target['region']['value']
    income = target['incomeLevel']['value']
    region_codes = [c for c in chosen if countries[c]['region']['id'] == target['region']['id']]
    income_codes = [c for c in chosen if countries[c]['incomeLevel']['id'] == target['incomeLevel']['id']]
    if peers:
        peer_codes = list(dict.fromkeys(resolve(p, countries) for p in peers))
        if any(p not in chosen for p in peer_codes):
            raise ValueError('Requested comparator lacks eligible survey observations within the year window.')
    else:
        pool = region_codes or income_codes or list(chosen)
        peer_codes = sorted(pool, key=lambda c: (countries[c]['region']['id'] != target['region']['id'], countries[c]['incomeLevel']['id'] != target['incomeLevel']['id'], abs(chosen[c]-year), -len(by_country[c][chosen[c]]), c))[:3]
    def vals(codes, k):
        return [by_country[c][chosen[c]][k] for c in codes if k in by_country[c][chosen[c]]]
    metrics = []
    for k, v in target_values.items():
        regional, incomes = vals(region_codes, k), vals(income_codes, k)
        metrics.append(dict(**catalog[k], value=v, region_value=median(regional) if len(regional) >= 3 else None,
                            income_value=median(incomes) if len(incomes) >= 3 else None,
                            region_n=len(regional), income_n=len(incomes), peers={countries[c]['name']: by_country[c][chosen[c]].get(k) for c in peer_codes},
                            source_url=f'{API}/country/{code}/indicator/{k}?source={SOURCE}&date={year}&format=json'))
    return rank_result(dict(country=target['name'], year=year, region=region, income_group=income,
                            peer_years={countries[c]['name']: chosen[c] for c in peer_codes}, metrics=metrics,
                            group_method='Unweighted medians of other economies, minimum three observations per group and indicator. Current World Bank classifications; not official WBES regional aggregates.',
                            data_mode='World Bank Indicators API, source 13', group_year_window=window,
                            region_years={countries[c]['name']: chosen[c] for c in region_codes}, income_years={countries[c]['name']: chosen[c] for c in income_codes}))


def offline(country, peers, path):
    with open(path, encoding='utf-8-sig') as f:
        data = list(csv.DictReader(f))
    aliases = {'uga': 'Uganda', 'tza': 'Tanzania', 'rwa': 'Rwanda'}
    country = aliases.get(country.casefold(), country)
    target = [r for r in data if r['country'].casefold() == country.casefold()]
    if not target:
        raise ValueError('Offline snapshot supports Uganda, Tanzania and Rwanda only.')
    country = target[0]['country']
    year = max(int(r['year']) for r in target)
    target = [r for r in target if int(r['year']) == year]
    names = sorted({r['country'] for r in data if r['country'] != country})
    if peers:
        names = [next((n for n in names if n.casefold() == aliases.get(p.casefold(), p).casefold()), None) for p in peers]
        if None in names:
            raise ValueError('Requested peer missing in snapshot.')
    peer_years = {n: min({int(r['year']) for r in data if r['country'] == n}, key=lambda y: abs(y-year)) for n in names}
    lookup = {(r['country'], int(r['year']), r['indicator']): r['value'] for r in data}
    def number(v):
        return float(v) if v not in ('', None) else None
    metrics = []
    for r in target:
        if number(r['value']) is None:
            continue
        metrics.append(dict(indicator=r['indicator'], topic=r['topic'], unit=r['unit'], direction=int(r['direction']),
                            value=number(r['value']), region_value=number(r['region_value']), income_value=number(r['income_value']),
                            peers={n: number(lookup.get((n, peer_years[n], r['indicator']))) for n in names},
                            source_url=r['source_url'], source_page=r['source_page']))
    return rank_result(dict(country=country, year=year, region=target[0]['region'], income_group=target[0]['income_group'],
                            peer_years=peer_years, metrics=metrics, data_mode='Bundled WBES country-profile snapshot',
                            group_method='Official regional and income group estimates printed in the target WBES country profile.'))


PROMPT = '''You are an enterprise survey analyst. Use ONLY the supplied JSON evidence.
Return a JSON object with four English string fields: strengths, constraints, triangulation,
implications. Maximum 95 words per field. Use exact values with units and survey years;
identify the largest reported obstacles, compare region and income and named peers where
available, and contrast perceptions with objective indicators. Do not claim causation or
statistical significance. Explicitly distinguish official estimates from custom medians.
Never invent values or missing observations. Suggest follow-up diagnostic questions.'''


def narrative(b, out, no_ai):
    prompt = PROMPT + '\n\n' + json.dumps(b, ensure_ascii=False, indent=2)
    (out/'ai_input.txt').write_text(prompt, encoding='utf-8')
    if not no_ai and os.getenv('OPENAI_API_KEY'):
        try:
            body = {'model': os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'), 'messages': [{'role': 'user', 'content': prompt}], 'response_format': {'type': 'json_object'}}
            reply = http_json('https://api.openai.com/v1/chat/completions', body, {'Authorization': 'Bearer '+os.environ['OPENAI_API_KEY'], 'Content-Type': 'application/json'}, timeout=90)
            n = json.loads(reply['choices'][0]['message']['content'])
            if not all(isinstance(n.get(k), str) for k in ('strengths', 'constraints', 'triangulation', 'implications')):
                raise ValueError('Invalid AI response')
            return n, 'Live OpenAI analysis (review required)'
        except Exception as exc:
            print('AI request failed; using labeled fallback:', exc)
    if not no_ai and b['data_mode'].startswith('Bundled') and b['country'] == 'Uganda' and b['year'] == 2025 and set(b['peer_years']) == {'Tanzania','Rwanda'}:
        return json.loads((ROOT/'uganda_ai.json').read_text()), 'Cached ChatGPT demonstration analysis'
    def describe(rs):
        return '; '.join(f"{r['indicator']}: {r['value']:.1f}{r['unit']}" + (f" (regional {r['region_value']:.1f}{r['unit']})" if r['region_value'] is not None else '') for r in rs[:3]) or 'Insufficient comparable data.'
    return dict(strengths=describe(b['strengths']), constraints=describe(b['obstacles']), triangulation=describe(b['weaknesses']), implications='Investigate reported obstacles by sector and firm size. These descriptive comparisons do not establish causation or statistical significance.'), 'Deterministic fallback (not AI-generated)'


def make_pdf(b, n, mode, path):
    """Three fixed pages with bounded text; full unabridged analysis is in narrative.json."""
    c = canvas.Canvas(str(path), pagesize=A4)
    W, H = A4
    navy, teal, gray = '#18334A', '#137B80', '#526577'
    def text(s, y, size=10, bold=False, color=navy, max_lines=12):
        c.setFont('Helvetica-Bold' if bold else 'Helvetica', size); c.setFillColor(color)
        lines = simpleSplit(str(s), 'Helvetica-Bold' if bold else 'Helvetica', size, W-88)
        if len(lines) > max_lines:
            lines = lines[:max_lines]; lines[-1] = lines[-1][:max(0,len(lines[-1])-4)] + '...'
        for line in lines:
            c.drawString(44, y, line); y -= size+4
        return y-6
    def header(page, title):
        c.setTitle(f"{b['country']} WBES diagnostic")
        text('WBES  /  COUNTRY DIAGNOSTIC', H-40, 9, True, teal)
        y = text(title, H-76, 23, True, max_lines=2)
        c.setStrokeColor(teal); c.line(44, 38, W-44, 38)
        c.setFillColor(gray); c.setFont('Helvetica', 8); c.drawString(44, 24, 'Independent demonstration | World Bank Enterprise Surveys'); c.drawRightString(W-44,24,f'{page} / 3')
        return y-8
    def table(rows, y):
        # Abbreviated display names; full values and peer columns in benchmark.csv.
        c.setFillColor(navy); c.rect(44,y-20,W-88,20,fill=1,stroke=0)
        c.setFont('Helvetica-Bold',9); c.setFillColor('#FFFFFF')
        for x,label in [(50,'Indicator'),(369,'Target'),(424,'Region'),(485,'Income')]: c.drawString(x,y-13,label)
        y-=20
        for i,r in enumerate(rows):
            label=r['indicator']; lines=simpleSplit(label,'Helvetica',8.5,300)[:2]; h=max(22,len(lines)*11+8)
            c.setFillColor('#EDF3F5' if i%2==0 else '#FFFFFF'); c.rect(44,y-h,W-88,h,fill=1,stroke=0)
            c.setFont('Helvetica',8.5); c.setFillColor(navy)
            for j,line in enumerate(lines): c.drawString(50,y-12-j*11,line)
            for x,k in [(369,'value'),(424,'region_value'),(485,'income_value')]:
                v=r[k]; c.drawString(x,y-12,'n/a' if v is None else f'{v:.1f}'+('%' if r['unit']=='%' else ''))
            y-=h
        return y-15
    y=header(1,f"{b['country']} | {b['year']}")
    y=text(f"{b['region']} | {b['income_group']}",y,11,color=gray)
    y=text('Comparator economies: '+(', '.join(f'{p} ({yr})' for p,yr in b['peer_years'].items()) or 'None available'),y,10)
    y=text('01 / Comparative strengths',y-15,15,True,teal)
    y=text(n['strengths'],y,max_lines=10)
    y=table(b['strengths'][:5],y-5)
    y=text('02 / Areas of relative weakness',y-10,15,True,teal)
    y=table(b['weaknesses'][:5],y)
    text('Rankings use directional percentage-point gaps against the regional benchmark. Full indicator and peer values are in benchmark.csv.',y,9,color=gray,max_lines=4)
    c.showPage()
    y=header(2,'Priority growth constraints')
    y=text(n['constraints'],y,max_lines=11)
    y=table(b['obstacles'][:7],y-6)
    y=text('Triangulation',y-10,15,True,teal)
    y=text(n['triangulation'],y,max_lines=11)
    text('Biggest-obstacle shares are firms’ reported perceptions, not causal estimates. Other survey metrics can help triangulate the diagnosis.',y,9,color=gray,max_lines=5)
    c.showPage()
    y=header(3,'Interpretation and methodology')
    y=text('Policy investigation priorities',y,15,True,teal)
    y=text(n['implications'],y,max_lines=12)
    if b['peer_years']:
        y=text('Selected peer comparisons',y-8,15,True,teal)
        peer_names=list(b['peer_years'])[:3]
        y=text('Columns: target; '+ '; '.join(f'{p} ({b["peer_years"][p]})' for p in peer_names),y,9,color=gray,max_lines=3)
        selected=(b['obstacles'][:2]+b['strengths'][:2])
        for r in selected:
            values=[r['value']]+[r['peers'].get(p) for p in peer_names]
            numbers=' / '.join('n/a' if v is None else f'{v:.1f}{r["unit"]}' for v in values)
            y=text(r['indicator']+': '+numbers,y,9,max_lines=2)
    y=text('Data and benchmarking',y-8,15,True,teal)
    y=text(b['data_mode'],y,10,True)
    y=text(b['group_method'],y,max_lines=7)
    y=text('Peer comparison uses a single selected survey year per economy. Differences in survey timing, composition and sampling uncertainty limit comparability. Missing values are not imputed; no significance tests are conducted. Current classifications may differ from historical classifications.',y,max_lines=8)
    y=text('Source: World Bank Enterprise Surveys (www.enterprisesurveys.org). Exact indicator sources, peer values and available group counts are in benchmark.csv and benchmark.json.',y,max_lines=6)
    text('Narrative: '+mode+'. Full narrative and model input are saved separately.',y,9,color=gray,max_lines=5)
    c.showPage(); c.save()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--country', default='Uganda')
    p.add_argument('--peers', nargs='+')
    p.add_argument('--window', type=int, default=5)
    p.add_argument('--offline', action='store_true', help='Use the included WBES profile data only.')
    p.add_argument('--no-ai', action='store_true', help='Use deterministic narrative only.')
    p.add_argument('--strict-online', action='store_true', help='Do not fall back when API is unavailable.')
    p.add_argument('--output', default='results')
    a = p.parse_args()
    if a.window < 0 or a.window > 10:
        p.error('--window must be between 0 and 10 years')
    out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    if a.offline:
        b = offline(a.country, a.peers, ROOT/'wbes_data.csv')
    else:
        try:
            b = online(a.country, a.peers, a.window)
        except Exception as exc:
            if a.strict_online:
                raise
            print('Online retrieval failed:', exc, '\nTrying bundled snapshot...', flush=True)
            b = offline(a.country, a.peers, ROOT/'wbes_data.csv')
            b['online_error'] = str(exc)
    b['retrieved_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
    (out/'benchmark.json').write_text(json.dumps(b, indent=2, ensure_ascii=False), encoding='utf-8')
    metrics = b['metrics']; fields = sorted(set().union(*(r.keys() for r in metrics)) - {'peers'})
    peers = list(b['peer_years'])
    with open(out/'benchmark.csv','w',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields + [f'{n} ({b["peer_years"][n]})' for n in peers]); writer.writeheader()
        for r in metrics:
            writer.writerow({**{k:v for k,v in r.items() if k!='peers'}, **{f'{n} ({b["peer_years"][n]})':r['peers'].get(n) for n in peers}})
    n, mode = narrative(b,out,a.no_ai)
    (out/'narrative.json').write_text(json.dumps({'mode': mode, **n},indent=2,ensure_ascii=False), encoding='utf-8')
    filename = re.sub(r'[^\w-]+','_',b['country'])+'_WBES_report.pdf'
    make_pdf(b,n,mode,out/filename)
    print(f'Finished: {out/filename}\nData: {b["data_mode"]}\nNarrative: {mode}')


if __name__ == '__main__':
    main()
