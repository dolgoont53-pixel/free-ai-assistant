"""Read-only project search, token budgets and static checks. Never import user files."""
import ast
import collections
import functools
import hashlib
import json
import math
import re
import threading
import warnings
from pathlib import Path

MAX_TOKENS = 1_000_000
MAX_FILES = 1000
MAX_BYTES = 16_000_000
CODE_CONTEXT = 16384
LANG = set("py pyi js jsx ts tsx mjs cjs cs csx fs java c cpp cc h hh hpp go rs rb php swift kt kts scala sql lua r dart vue svelte css scss html zig ex exs sh ps1 bat cmd gd asm csproj ipynb".split())
STOP = set("a am and any are as at be by can code do does file fix for from have help how if in is it me my of on or please should that the their then this to use using what when where which why with you your".split())
WORD = re.compile(r'[^\W\d]\w*|\d+',re.UNICODE)
DEF = re.compile(r'(?m)^[ \t]*(?:(?:pub|public|private|protected|static|async|export|default|final|abstract|inline)\s+)*(?:def|class|function|fn|func|struct|enum|interface|type|const|let|var|namespace|trait|impl|module|record)\s+([^\W\d]\w*)')
CALL = re.compile(r'\b([^\W\d]\w{2,})\s*\(')
_lock = threading.Lock()
_counts = collections.OrderedDict()

@functools.lru_cache(maxsize=1)
def tokenizer():
    try:
        from .encoding.tokenizers import Tokenizer
    except ImportError:
        try:
            from tokenizers import Tokenizer
        except ImportError:
            return None
    t = Tokenizer.from_file(str(Path(__file__).parent/'encoding'/'qwen.json'))
    t.no_truncation()
    t.no_padding()
    return t

def tokens(text):
    """Count bounded chunks to avoid materializing one enormous token array."""
    if not text:
        return 0
    t = tokenizer()
    if not t:
        return len(text.encode('utf-8'))
    total = 0
    start = 0
    while start < len(text):
        end = min(start+65536,len(text))
        if end < len(text):
            br = text.rfind('\n',start+32768,end)
            if br >= 0:
                end = br+1
        total += len(t.encode(text[start:end],add_special_tokens=False))
        start = end
    return total

def measure(sources):
    if not isinstance(sources,list) or len(sources)>MAX_FILES:
        raise ValueError('Choose up to 1,000 files.')
    size = total = 0
    for s in sources:
        if not isinstance(s,dict) or not isinstance(s.get('title'),str) or len(s['title'])>512 or not isinstance(s.get('text'),str) or '\0' in s['text']:
            raise ValueError('Choose UTF-8 text or source files with names up to 512 characters.')
        data = s['text'].encode('utf-8')
        size += len(data)
        if size>MAX_BYTES:
            raise ValueError('Choose a smaller folder. The project limit is 16 MB of text.')
        key = hashlib.sha256(data).digest()
        with _lock:
            if key not in _counts:
                _counts[key] = tokens(s['text'])
                if len(_counts)>2048:
                    _counts.popitem(last=False)
            total += _counts[key]
        if total>MAX_TOKENS:
            raise ValueError('This project exceeds 1,000,000 searchable tokens. Select a smaller folder.')
    return {'tokens':total,'files':len(sources),'unit':'Qwen tokens' if sources and tokenizer() else 'bytes'}

def is_code(sources):
    return any(s['title'].lower().rsplit('.',1)[-1] in LANG for s in sources if not s.get('url'))

def static_notes(tree):
    """Return bounded, line-specific review leads, never eval code or expressions."""
    findings=[]
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            defaults=node.args.defaults+node.args.kw_defaults
            if any(isinstance(d,(ast.List,ast.Set,ast.Dict)) for d in defaults):
                findings.append((node.lineno,f'{node.name} shares a mutable default across calls. Check whether this is intended.'))
        elif isinstance(node,ast.Dict):
            known={}
            for key in node.keys:
                if not isinstance(key,ast.Constant):continue
                if key.value in known:
                    findings.append((key.lineno,f'Duplicate dictionary key replaces the value from line {known[key.value]}.'))
                known[key.value]=key.lineno
        elif isinstance(node,ast.Assert) and isinstance(node.test,ast.Tuple) and node.test.elts:
            findings.append((node.lineno,'This assert checks a nonempty tuple, which is always truthy.'))
        elif isinstance(node,ast.Compare) and any(
                isinstance(op,(ast.Is,ast.IsNot)) and isinstance(value,ast.Constant)
                and isinstance(value.value,(str,bytes,int,float)) and not isinstance(value.value,bool)
                for op,value in zip(node.ops,node.comparators)):
            findings.append((node.lineno,'Identity comparison with a literal. Check if value comparison was intended.'))
        if len(findings)>=5:break
    return ['Line '+str(line)+' — '+note for line,note in sorted(findings)]

def lint(source):
    text = source['text']
    if len(text)>250000 or any(len(line)>30000 for line in text.splitlines()):
        return 'Skipped large file'
    try:
        if source['title'].lower().endswith(('.py','.pyi')):
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                compile(text,'<source>','exec',dont_inherit=True)
                notes=static_notes(ast.parse(text))
                if notes:return '  '.join(notes)
        else:
            json.loads(text)
    except (SyntaxError,json.JSONDecodeError) as exc:
        return f'Line {exc.lineno} — {exc.msg}'
    except (ValueError,RecursionError,OverflowError,MemoryError):
        return 'Could not parse this file'
    return 'Syntax OK'

def diagnostics(sources,query):
    files=[(i,s) for i,s in enumerate(sources,1) if s['title'].lower().endswith(('.py','.json'))]
    files.sort(key=lambda item:item[1]['title'].rsplit('/',1)[-1].casefold() not in query.casefold())
    notes={}
    left=1_200_000
    for i,src in files:
        if len(src['text'])>min(left,250000):continue
        left-=len(src['text'])
        msg=lint(src)
        if msg.startswith('Line '):notes[i]=msg[:320]
        if len(notes)>=8 or left<=0:break
    return notes

def inspect(command, arg, sources):
    if not sources:
        raise ValueError('Attach files or use Tools → Add code folder first.')
    if command=='/find' and not arg:
        raise ValueError('Use /find followed by a literal name or phrase.')
    result=[]
    count=0
    for src in sources:
        path=src['title']
        text=src['text']
        if command=='/lint':
            if path.lower().endswith(('.py','.pyi','.json')):
                result.append(f'{path}  {lint(src)}')
            continue
        if command=='/symbols':
            line,offset=1,0
            for match in DEF.finditer(text):
                if arg.casefold() not in match[1].casefold(): continue
                line+=text.count('\n',offset,match.start())
                offset=match.start()
                count+=1
                if count<=60:
                    result.append(f'{path}:{line}  {match[1]}')
        else:
            needle=arg.casefold()
            for n,line in enumerate(text.split('\n'),1):
                pos=line.casefold().find(needle)
                if pos<0: continue
                count+=1
                if count<=60:
                    result.append(f'{path}:{n}  '+line[max(0,pos-80):pos+150].strip())
    if command=='/lint':
        if not result: return 'Attach Python or JSON files for syntax checks.'
        result.sort(key=lambda s:s.endswith('Syntax OK'))
        title=f'{len(result)} files listed for syntax checks. No code was executed.'
    else:
        title=f'{count} matching lines or symbols across {len(sources)} files.'
    if max(count,len(result))>60: title+=' Showing the first 60.'
    return title+'\n\n'+('\n'.join(result[:60]))[:22000]

def words(text):
    raw=WORD.findall(text)
    parts=WORD.findall(re.sub(r'([a-z])([A-Z])',r'\1 \2',text.replace('_',' ')))
    return {w.casefold() for w in raw+parts if 1<len(w)<100 and w.casefold() not in STOP}

def chunks(text):
    # Keep functions together where possible. Split minified lines too.
    start=0
    line=1
    while start<len(text):
        end=min(len(text),start+1900)
        if end<len(text):
            cut=text.rfind('\n',start+850,end)
            if cut>=0:
                end=cut+1
                for m in DEF.finditer(text,start+850,end):
                    end=m.start()
        value=text[start:end]
        yield line,line+value.rstrip('\n').count('\n'),value
        line+=value.count('\n')
        start=end

def select(sources, query, budget, previous='', notes=None):
    """Rank across the whole project, then follow calls to declarations and tests."""
    keys=words(query[:6000])
    old=words(previous[:1500])-keys
    focus=set(int(n) for n in re.findall(r'(?:line\s+|:|#|L)(\d{1,8})\b',query,re.I))
    notes=notes or {}
    alerts={i:[int(n) for n in re.findall(r'Line (\d+)',msg)] for i,msg in notes.items()}
    docs=[]
    freq=collections.Counter()
    targets=keys|old
    for i,src in enumerate(sources,1):
        path=src['title']
        path_words=words(path)
        direct=path.rsplit('/',1)[-1].casefold() in query.casefold()
        for first,last,block in chunks(src['text']):
            ids=words(block)
            hits=ids&targets
            defs={x.casefold() for x in DEF.findall(block)}
            calls={x.casefold() for x in CALL.findall(block)}-STOP
            freq.update(hits)
            docs.append((i,path,first,last,block,hits,defs,calls,direct,path_words))
    def score(d):
        i,path,first,last,block,hits,defs,calls,direct,pwords=d
        relevance=sum((1 if w in keys else .45)*math.log(1+len(docs)/freq[w]) for w in hits)
        relevance+=12*len(defs&keys)+5*len(defs&old)+4*len(pwords&keys)+int(direct)*14
        if any(first<=n<=last for n in focus):relevance+=40 if direct else 8
        if any(first<=n<=last for n in alerts.get(i,())):relevance+=10
        if first==1: relevance+=0.4
        if path.endswith(('/main.py','/index.ts','/app.js','/README.md')):relevance+=.15
        return relevance
    ranked=sorted(((score(d),j) for j,d in enumerate(docs)),key=lambda v:-v[0])
    if not ranked:return []
    anchors=[docs[j] for s,j in ranked[:3] if s>1]
    nearby=set().union(*(d[7] for d in anchors))-keys
    defined=set().union(*(d[6] for d in anchors))
    top=ranked[0][1]
    def related(j):
        d=docs[j]
        tests=bool(re.search(r'test|spec',d[1],re.I))
        return (9 if d[6]&nearby else 0)+(8 if tests and d[7]&(defined|keys) else 0)+(3 if d[7]&defined else 0)
    ranked.sort(key=lambda pair: (pair[1]!=top,-pair[0]-related(pair[1])))
    used=collections.Counter()
    output=[]
    # Avoid letting one file with many hits crowd out its callers.
    trail=[]
    for s,j in ranked:
        used[docs[j][0]]+=1
        if used[docs[j][0]]>2:trail.append(j)
    delayed=set(trail)
    for j in ([j for _,j in ranked if j not in delayed]+trail)[:70]:
        i,path,first,last,block=docs[j][:5]
        entry={'number':i,'title':path,'lines':[first,last],'excerpt':block}
        if any(first<=n<=last for n in alerts.get(i,())):entry['static_check']=notes[i]
        n=tokens(json.dumps(entry,ensure_ascii=False))+4
        if n>budget:
            if not output and budget>160:
                entry['excerpt']=block[:max(1,(budget-120)//2)]
                entry['lines'][1]=first+entry['excerpt'].rstrip('\n').count('\n')
                if tokens(json.dumps(entry,ensure_ascii=False))<=budget:output.append(entry)
            if len(output)>0 and budget>250 and n>budget and len(output)<4:continue
            break
        output.append(entry)
        budget-=n
        if budget<100 or len(output)>=36:break
    return output

def patch_issues(answer,sources):
    """Compare proposed unified diff context/removals to uploaded lines without writing."""
    issues=[]
    for match in re.finditer(r'(?ms)^ *\x60{3}(?:diff|patch)\s*\n(.*?)^ *\x60{3}',answer):
        path=None
        base=None
        line=None
        for row in match[1].splitlines():
            if row.startswith('--- '):
                path=row[4:].split('\t')[0].removeprefix('a/')
                matches=[s for s in sources if s['title']==path or s['title'].endswith('/'+path)]
                base=matches[0]['text'].splitlines() if len(matches)==1 else None
                line=None
            elif row.startswith('@@ '):
                h=re.match(r'@@ -(\d{1,8})(?:,\d+)? \+\d+(?:,\d+)? @@',row)
                line=int(h[1])-1 if h else None
            elif line is not None and base is not None and row.startswith((' ','-')):
                if line<0 or line>=len(base) or base[line]!=row[1:]:
                    issues.append(f'The proposed patch does not match {path} at line {line+1}.')
                    line=None
                    if len(issues)>=3:return issues
                else:line+=1
    return issues
