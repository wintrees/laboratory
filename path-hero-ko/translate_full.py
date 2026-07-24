#!/usr/bin/env python3
from __future__ import annotations
import base64, concurrent.futures, gzip, html, json, os, random, re, sys, threading, time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parent
INPUT=ROOT/'translation_input.json.gz.b64'
OUT=ROOT/'translations_machine_full.tsv'
CACHE=ROOT/'translation_cache.json'
REPORT=ROOT/'translation_report.json'
API='https://translate.googleapis.com/translate_a/single'
TOKEN_RE=re.compile(r'(\[[^\]]+\]|<[0-9A-Fa-f]{2}>)')
MARK_RE=re.compile(r'XQZ([ECN])(\d{6})ZQX', re.I)
ASCII_LETTER_RE=re.compile(r'[A-Za-z]')

GLOSSARY={
    'Black Fang':'검은 송곳니', "Dragon's Gate":'용의 문', 'Lycian Alliance':'리키아 동맹',
    'Lycian League':'리키아 동맹', 'Dread Isle':'마의 섬',
    'Bramimond':'브라미몬드','Limstella':'리무스텔라','Santaruz':'산타루즈',
    'Lundgren':'룬드그렌','Merlinus':'멀리너스','Batta':'바타','Lyndis':'린디스',
    'Eliwood':'엘리우드','Ninian':'니니안','Hector':'헥터','Caelin':'키아란',
    'Pherae':'페레','Scollan':'스콜란','Wallace':'왈레스','Eagler':'이글러',
    'Nergal':'네르갈','Marcus':'마커스','Lucius':'루세아','Rebecca':'레베카',
    'Fiora':'피오라','Hausen':'하우젠','Elbert':'엘버트','Louise':'루이즈',
    'Linus':'라이너스','Uther':'우제르','Badon':'바돈','Ostia':'오스티아',
    'Karla':'카아라','Lloyd':'로이드','Helman':'헬먼','Oswin':'오즈윈',
    'Sacae':'사카','Lorca':'로르카','Bern':'베른','Elibe':'엘리베','Lycian':'리키아',
    'Legault':'레갈트','Mensen':'멘센','Aries':'아리에스','Jasmine':'자스민',
    'Glass':'글래스','Gass':'가스','Zugu':'주구','Darin':'다린','Nino':'니노',
    'Raven':'레이븐','Heath':'히스','Guy':'가이','Serra':'세라','Biggs':'빅스',
    'Erik':'에릭','Nils':'닐스','Idunn':'이둔','Mark':'마크','Lyn':'린',
    'Kaim':'카임','Wedge':'웨지','Paul':'폴',
}
GLOSS_KEYS=sorted(GLOSSARY,key=len,reverse=True)

def get_cache():
    if CACHE.exists():
        try:return json.loads(CACHE.read_text(encoding='utf-8'))
        except Exception:return {}
    return {}

cache=get_cache(); cache_lock=threading.Lock(); request_count=0; request_lock=threading.Lock()

def normalize_plain(s:str)->str:
    s=html.unescape(s)
    repl={'“':'"','”':'"','„':'"','’':"'",'‘':"'",'—':'-','–':'-','…':'...',' ':' ','·':'・','•':'・','〜':'~','～':'~'}
    for a,b in repl.items():s=s.replace(a,b)
    s=s.replace('\r',' ').replace('\n',' ')
    s=re.sub(r'[ \t]+',' ',s)
    return s.strip()

def api_translate(text:str)->str:
    global request_count
    if not ASCII_LETTER_RE.search(text): return text
    with cache_lock:
        if text in cache:return cache[text]
    params=urlencode({'client':'gtx','sl':'en','tl':'ko','dt':'t','q':text})
    url=API+'?'+params
    last=None
    for attempt in range(8):
        try:
            req=Request(url,headers={'User-Agent':'Mozilla/5.0 PathHeroLocalization/1.0'})
            with urlopen(req,timeout=45) as r:data=json.loads(r.read().decode('utf-8'))
            translated=''.join(x[0] for x in data[0] if x and x[0] is not None)
            translated=normalize_plain(translated)
            with cache_lock:
                cache[text]=translated
                with request_lock:
                    request_count+=1; n=request_count
                if n%25==0:
                    CACHE.write_text(json.dumps(cache,ensure_ascii=False,indent=1),encoding='utf-8')
            return translated
        except Exception as e:
            last=e
            time.sleep(min(30,1.5**attempt)+random.random())
    raise RuntimeError(f'translation request failed after retries: {last}')

def protect_entry(text:str, entry_no:int):
    controls=[]; names=[]
    def protect_names(plain:str)->str:
        for key in GLOSS_KEYS:
            pat=re.compile(r'(?<![A-Za-z])'+re.escape(key)+r"('s)?(?![A-Za-z])",re.I)
            def sub(m):
                idx=len(names); names.append(GLOSSARY[key])
                suffix='의' if m.group(1) else ''
                return f'XQZN{idx:06d}ZQX'+suffix
            plain=pat.sub(sub,plain)
        return plain
    out=[]; pos=0
    for m in TOKEN_RE.finditer(text):
        out.append(protect_names(text[pos:m.start()]))
        idx=len(controls);controls.append(m.group(0));out.append(f'XQZC{idx:06d}ZQX')
        pos=m.end()
    out.append(protect_names(text[pos:]))
    return ''.join(out),controls,names

def restore_entry(translated:str, controls:list[str], names:list[str])->str:
    translated=re.sub(r'XQZ\s*([ECN])\s*(\d{6})\s*ZQX',lambda m:f'XQZ{m.group(1).upper()}{m.group(2)}ZQX',translated,flags=re.I)
    found=[(m.group(1).upper(),int(m.group(2))) for m in MARK_RE.finditer(translated)]
    for typ,count in [('C',len(controls)),('N',len(names))]:
        seq=[i for t,i in found if t==typ]
        if seq!=list(range(count)):
            raise ValueError(f'{typ} marker sequence mismatch expected {count}, got {seq[:20]}')
    def sub(m):
        typ=m.group(1).upper();i=int(m.group(2))
        if typ=='C':return controls[i]
        if typ=='N':return names[i]
        return ''
    out=MARK_RE.sub(sub,translated)
    out=normalize_plain_around_tokens(out)
    return out

def normalize_plain_around_tokens(s:str)->str:
    s=re.sub(r'\s+(?=(?:\[[^\]]+\]|<[0-9A-Fa-f]{2}>))','',s)
    s=re.sub(r'(?<=(?:\]|>))\s+','',s)
    s=s.replace(' .','.').replace(' ,',',').replace(' !','!').replace(' ?','?').replace(' :',':')
    return s.strip()

def marker_sequence(s:str):
    return TOKEN_RE.findall(s)

def translate_entry_individually(text:str)->str:
    out=[];pos=0
    for m in TOKEN_RE.finditer(text):
        plain=text[pos:m.start()]
        if plain:
            protected,ctrl,names=protect_entry(plain,0)
            tr=api_translate(protected)
            out.append(restore_entry(tr,ctrl,names))
        out.append(m.group(0));pos=m.end()
    plain=text[pos:]
    if plain:
        protected,ctrl,names=protect_entry(plain,0)
        tr=api_translate(protected)
        out.append(restore_entry(tr,ctrl,names))
    return ''.join(out)

def translate_one(row:dict)->dict:
    original=row['text']
    protected,controls,names=protect_entry(original,0)
    try:
        tr=restore_entry(api_translate(protected),controls,names)
        if marker_sequence(tr)!=marker_sequence(original):
            raise ValueError('restored control sequence differs')
        method='whole_entry'
    except Exception:
        tr=translate_entry_individually(original)
        method='span_fallback'
    if marker_sequence(tr)!=marker_sequence(original):
        raise RuntimeError(f"control mismatch after fallback {row['id']}")
    return {'id':row['id'],'original':original,'korean':tr,'method':method}

def main():
    raw=gzip.decompress(base64.b64decode(INPUT.read_bytes()))
    rows=json.loads(raw)
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs={ex.submit(translate_one,r):r for r in rows}
        done=0
        for fut in concurrent.futures.as_completed(futs):
            r=futs[fut]
            try:results.append(fut.result())
            except Exception as e:
                print(f"ERROR {r['id']}: {e}",file=sys.stderr);raise
            done+=1
            if done%25==0:print(f'{done}/{len(rows)}',flush=True)
    order={r['id']:i for i,r in enumerate(rows)};results.sort(key=lambda r:order[r['id']])
    with OUT.open('w',encoding='utf-8-sig',newline='') as f:
        f.write('text_id_hex\tstatus\toriginal\tkorean\tnotes\n')
        for r in results:
            orig=r['original'].replace('\t',' ').replace('\r',' ').replace('\n',' ')
            ko=r['korean'].replace('\t',' ').replace('\r',' ').replace('\n',' ')
            f.write(f"{r['id']}\tMACHINE_DRAFT\t{orig}\t{ko}\tGoogle MT; {r['method']}\n")
    CACHE.write_text(json.dumps(cache,ensure_ascii=False,indent=1),encoding='utf-8')
    report={'count':len(results),'whole_entry':sum(r['method']=='whole_entry' for r in results),'span_fallback':sum(r['method']!='whole_entry' for r in results),'api_cache_entries':len(cache),'control_sequence_valid':True}
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
