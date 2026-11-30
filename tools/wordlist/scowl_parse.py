"""British word list from SCOWL/ESDB data/scowl-pre.txt (data only; none of its code is run).
Returns {word: size}; size = how common (35 common ... 85 rare but valid)."""
import re
import os
SRC=os.environ.get('SCOWL_PRE','scowl-pre.txt')   # data/scowl-pre.txt from https://github.com/en-wl/wordlist
BAD_POS=('abbr','pre','suf','wp','we','x')
OK_LEVELS=set(' .=?v~V@')
def region_ok(tags):
    if not tags: return True
    for t in tags.split():
        if t[0] in 'BZ_' and (t[1:] or ' ') in OK_LEVELS: return True
        if t=='+': return True
    return False
def words_in(s):
    out=[]
    for part in re.split(r'[,|()]',s):
        part=part.strip()
        if ':' in part: part=part.split(':')[-1].strip()      # "(Bv: colours)" -> colours
        if not part or part=='-': continue
        ann=part[-1] if part[-1] in '*-@~!†' else ''
        w=part.rstrip('*-@~!†')
        if ann in ('~','!'): continue
        out.append(w)
    return out
def parse(maxsize=85):
    out={};lemma_tags=None
    for raw in open(SRC,encoding='utf-8'):
        line=raw.split('#')[0].rstrip()
        if not line: lemma_tags=None;continue
        parts=line.split(': ')
        if len(parts)<2: continue
        info=parts[0];rest=parts[1:]
        sizes=[int(x) for x in re.findall(r'(?:^|\s)(\d+)(?=\s|$)',re.sub(r'\[[^\]]*\]','',info))]
        if not sizes: continue
        size=min(sizes)
        if re.search(r'\b(US|CA|AU)\b',info) and not re.search(r'\bGB\b',info): continue
        tags=None
        if re.fullmatch(r'(?:[ABZCD_+][.=?v~V@\-x]?\s*)+',rest[0].strip()) and len(rest)>1:
            tags=rest[0].strip();rest=rest[1:]
        m=re.match(r'^(.+?)(?:\s+<([^>]*)>)?(?:\s+[{(].*)?$',rest[0].strip())
        if not m: continue
        lemma,pos=m.group(1).strip(),(m.group(2) or '')
        if ' ' in lemma: continue                                 # multi-word entries (center field)
        if lemma=='-': tags=tags or lemma_tags
        else: lemma_tags=tags
        if not region_ok(tags) or size>maxsize: continue
        p0=pos.split('/')[0]
        if p0 in BAD_POS or '/' in pos and pos.split('/')[1].rstrip('?') in ('upper','name','person','place'): continue
        forms=[] if lemma=='-' else [lemma.lstrip('-@!').rstrip('*-@~!†')]
        if len(rest)>1: forms+=words_in(': '.join(rest[1:]))
        if lemma!='-' and len(rest)==1 and p0=='n' and re.search(r'(er|or|ist|ian|eer|ster)$',lemma):
            forms.append(lemma+'s')                          # agent nouns listed without their plural (texter -> texters)
        for f in forms:
            if re.fullmatch(r'[a-z]{2,9}',f): out[f]=min(out.get(f,99),size)
    return out
if __name__=='__main__':
    for mx in (60,70,80,85):
        d=parse(mx);print(mx,len(d),[w for w in ['texter','texters','drivers','color','colour','realize','realise','analyze','analyse','centre','center','aahed','selfie','selfies','emoji','emojis','colours','colors','organize','organise'] if w in d])
