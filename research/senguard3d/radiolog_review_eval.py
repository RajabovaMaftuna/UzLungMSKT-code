# Radiologning «UzLungMSKT» platformasidagi qarorlari (review.json) asosida mahalliy klinik sinov statistikasi.
# Chiqish faqat anonim kodlar bilan (LCxxx, E1..E3), sanasiz. n < 59 — natijalar tavsifiy.
import json, os, glob, re, csv, io, random, collections
import sys
# Usage: python radiolog_review_eval.py <platform workspace jobs dir> <results/local_anonymised dir>
# Reads the radiologist's decisions saved by the platform (review.json); writes only anonymised codes (LCxxx, E1..E3), no dates.
JOBS = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\User\AppData\Local\UzLungMSKT\workspace\jobs'
ANON = sys.argv[2] if len(sys.argv) > 2 else r'results\local_anonymised'
OUT = ANON
ORD = ['1', '2', '3', '4A', '4B', '4X']

ex_ref = {(r['patient_code'], r['exam']): r for r in csv.DictReader(io.open(rf'{ANON}\platform_local_exams.csv', encoding='utf-8'))}
les_ref = {(r['patient_code'], r['exam'], int(r['lesion'])): r for r in csv.DictReader(io.open(rf'{ANON}\platform_local_lesions.csv', encoding='utf-8'))}

# ishlar -> (kod, sana) ; sana faqat tartiblash uchun, chiqishga yozilmaydi
jobs = []
for d in sorted(glob.glob(JOBS + r'\*')):
    J = json.load(io.open(rf'{d}\job.json', encoding='utf-8'))
    m = re.match(r'^(LC\d{3})_(\d{4}-\d{2}-\d{2})_(CT|PETCT)$', J.get('params', {}).get('case', '') or '')
    if not m: continue
    jobs.append((m.group(1), m.group(2), d))
by_pat = collections.defaultdict(list)
for pc, dt, d in jobs: by_pat[pc].append((dt, d))
exams = []
for pc, lst in by_pat.items():
    for k, (dt, d) in enumerate(sorted(lst)):
        exams.append((pc, f'E{k + 1}', d))
assert len(exams) == 30, len(exams)

rows_e, rows_l = [], []
for pc, ex, d in sorted(exams):
    R = json.load(io.open(rf'{d}\report.json', encoding='utf-8'))
    ref = ex_ref[(pc, ex)]
    assert int(ref['platform_lesions']) == R['n_lesions'], (pc, ex)
    rv = rf'{d}\review.json'
    V = json.load(io.open(rv, encoding='utf-8')) if os.path.exists(rv) else None
    dec = {l['id']: l.get('decision') for l in (V['lesions'] if V else [])}
    c = collections.Counter(dec.get(l['id']) or 'qarorsiz' for l in R['lesions'])
    rows_e.append(dict(patient_code=pc, exam=ex, modality=ref['modality'], reference_annotated=ref['reference_annotated'],
                       reference_lung_tumours=ref['reference_lung_tumours'], lesions=R['n_lesions'],
                       primary=ref['primary'], secondary=ref['secondary'], reviewed=bool(V),
                       tumor=c['tumor'], node=c['node'], uncertain=c['uncertain'], reject=c['reject'], undecided=c['qarorsiz'],
                       ai_lung_rads=R['patient'].get('lung_rads') or '', rad_lung_rads=(V or {}).get('final_lung_rads') or '',
                       ai_conclusion=ref['ai_conclusion'], rad_final_diagnosis=(V or {}).get('final_diagnosis') or ''))
    for l in R['lesions']:
        lr = les_ref[(pc, ex, l['id'])]
        rows_l.append(dict(patient_code=pc, exam=ex, lesion=l['id'], tier=l.get('tier'), ai_lung_rads=l.get('lung_rads') or '',
                           volume_ml=l.get('volume_ml'), reference_annotated=lr['reference_annotated'], reference_match=lr['match'],
                           decision=dec.get(l['id']) or ('qarorsiz' if V else 'ko‘rilmagan')))

os.makedirs(OUT, exist_ok=True)
for name, rows in (('radiolog_review_exams.csv', rows_e), ('radiolog_review_lesions.csv', rows_l)):
    with io.open(rf'{OUT}\{name}', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

S = {}
rev = [e for e in rows_e if e['reviewed']]
S['tekshiruvlar'] = len(rows_e); S['korilgan'] = len(rev); S['subyektlar'] = len({e['patient_code'] for e in rev})
L = [l for l in rows_l if l['decision'] not in ('ko‘rilmagan',)]
S['ochoqlar_korilgan_tekshiruvlarda'] = len(L)
S['qarorlar'] = dict(collections.Counter(l['decision'] for l in L))
dec_L = [l for l in L if l['decision'] != 'qarorsiz']

def ratio(ls): return (sum(l['decision'] == 'tumor' for l in ls), len(ls))
def boot(ls, it=10000, seed=20261126):
    pats = sorted({l['patient_code'] for l in ls}); g = collections.defaultdict(list)
    for l in ls: g[l['patient_code']].append(l)
    rnd = random.Random(seed); vals = []
    for _ in range(it):
        smp = [x for p in (rnd.choice(pats) for _ in pats) for x in g[p]]
        a, b = ratio(smp); vals.append(a / b if b else 0)
    vals.sort(); return round(vals[int(0.025 * it)], 3), round(vals[int(0.975 * it) - 1], 3)
for name, sel in (('hammasi', dec_L), ('asosiy', [l for l in dec_L if l['tier'] == 'asosiy']), ('qoshimcha', [l for l in dec_L if l['tier'] != 'asosiy'])):
    a, b = ratio(sel); S[f'osimta_ulushi_{name}'] = dict(tumor=a, n=b, ulush=round(a / b, 3), ci95=boot(sel))
rej = sorted(e['reject'] for e in rev)
q = lambda p: rej[int(round(p * (len(rej) - 1)))]
S['rad_etilgan_tekshiruvga'] = dict(mediana=q(0.5), q1=q(0.25), q3=q(0.75), jami=sum(rej))
S['tumor_tekshiruvga'] = dict(jami=sum(e['tumor'] for e in rev), tumorli_tekshiruvlar=sum(e['tumor'] > 0 for e in rev))
S['yakuniy_tashxis'] = dict(collections.Counter(e['rad_final_diagnosis'] for e in rev))
S['radiolog_lung_rads'] = dict(collections.Counter(e['rad_lung_rads'] or 'yo‘q' for e in rev))

# Lung-RADS moslik (SI va radiolog), ikkalasida ham toifa bor tekshiruvlar
pairs = [(e['ai_lung_rads'], e['rad_lung_rads']) for e in rev if e['ai_lung_rads'] in ORD and e['rad_lung_rads'] in ORD]
def kappa(pairs, weighted=False):
    n = len(pairs); K = len(ORD); idx = {c: i for i, c in enumerate(ORD)}
    O = [[0] * K for _ in range(K)]
    for a, b in pairs: O[idx[a]][idx[b]] += 1
    ra = [sum(O[i]) for i in range(K)]; cb = [sum(O[i][j] for i in range(K)) for j in range(K)]
    w = lambda i, j: (abs(i - j) / (K - 1)) if weighted else (0 if i == j else 1)
    po = sum(w(i, j) * O[i][j] for i in range(K) for j in range(K)) / n
    pe = sum(w(i, j) * ra[i] * cb[j] for i in range(K) for j in range(K)) / (n * n)
    return round(1 - po / pe, 3) if pe else None
S['lung_rads_moslik'] = dict(n=len(pairs), aniq_mos=sum(a == b for a, b in pairs), kappa=kappa(pairs), kappa_chiziqli=kappa(pairs, True),
                             radiolog_pastroq=sum(ORD.index(b) < ORD.index(a) for a, b in pairs), radiolog_yuqoriroq=sum(ORD.index(b) > ORD.index(a) for a, b in pairs))
# saraton gumoni: SI (4A/4B/4X) va radiolog yakuniy tashxisi
susp = lambda x: x in ('4A', '4B', '4X')
pp = [(susp(e['ai_lung_rads']), e['rad_final_diagnosis'] == 'lung_cancer_suspected') for e in rev]
S['saraton_gumoni'] = dict(n=len(pp), ikkalasi_ha=sum(a and b for a, b in pp), ikkalasi_yoq=sum((not a) and (not b) for a, b in pp),
                           SI_ha_rad_yoq=sum(a and not b for a, b in pp), SI_yoq_rad_ha=sum(b and not a for a, b in pp))
# etalonli tekshiruvlarda radiolog qarori va etalon (o'choq darajasida)
E = [l for l in dec_L if l['reference_annotated'] == 'True']
tum = [l for l in E if l['reference_match'] == 'tumour']; nc = [l for l in E if l['reference_match'] == 'not_confirmed']
S['etalon_bilan'] = dict(etalonli_tekshiruvlar=len({(l['patient_code'], l['exam']) for l in E}), ochoqlar=len(E),
                         etalon_osimta_ochoqlari=len(tum), ulardan_radiolog_tumor=sum(l['decision'] == 'tumor' for l in tum),
                         etalon_tasdiqlanmagan=len(nc), ulardan_radiolog_reject=sum(l['decision'] == 'reject' for l in nc),
                         tasdiqlanmaganda_radiolog_tumor=sum(l['decision'] == 'tumor' for l in nc))
bin_pairs = [(l['reference_match'] == 'tumour', l['decision'] == 'tumor') for l in E]
n = len(bin_pairs); a = sum(x and y for x, y in bin_pairs); d_ = sum((not x) and (not y) for x, y in bin_pairs)
po = (a + d_) / n; px = sum(x for x, _ in bin_pairs) / n; py = sum(y for _, y in bin_pairs) / n; pe = px * py + (1 - px) * (1 - py)
S['etalon_bilan']['kappa_ochoq'] = round((po - pe) / (1 - pe), 3)
S['etalon_bilan']['mos_ulush'] = round(po, 3)
io.open(rf'{OUT}\radiolog_review_summary.json', 'w', encoding='utf-8').write(json.dumps(S, ensure_ascii=False, indent=1))
print(json.dumps(S, ensure_ascii=False, indent=1))
