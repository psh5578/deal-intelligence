"""DEAL INTELLIGENCE — reproducible, local multi-role pipeline."""
from __future__ import annotations
import argparse, json, os, re, time
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'매수인':'buyer','매도인':'seller','투자자 유형':'investor_type','취득 지분율':'stake_pct','지분 대가(억원)':'consideration_eok','거래 단계':'stage','종결 예정일':'expected_close','거래 종결일':'closed_on','투자 펀드':'fund'}
ROLES = ['01-researcher','02-deal-analyst','03-pe-analyst','04-writer','05-fact-checker']

def read_json(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def byid(rows): return {r['id']:r for r in rows}
def research(cases):
    rows=[]
    for c in cases:
        collected={k:[] for k in FIELDS.values()}
        for s in c['sources']:
            for line in s['text'].splitlines():
                key,sep,value=line.partition(': ')
                if not sep or key not in FIELDS or value.strip() in ('미공개','확인 불가',''): continue
                k=FIELDS[key]; value=value.strip()
                if k in ('stake_pct','consideration_eok'): value=float(value)
                collected[k].append((value,s['id']))
        facts={}; evidence={}; conflicts=[]
        for k,items in collected.items():
            vals=list(dict.fromkeys(v for v,s in items)); ids=list(dict.fromkeys(s for v,s in items))
            facts[k]=vals[0] if len(vals)==1 else None; evidence[k]=ids
            if len(vals)>1: conflicts.append({'field':k,'values':vals,'sources':ids})
        rows.append(dict(id=c['id'],target=c['target'],facts=facts,evidence=evidence,conflicts=conflicts))
    return rows

def deal(rows):
    out=[]
    for r in rows:
        f=r['facts']; p=f['stake_pct']; v=f['consideration_eok']; eq=round(v/(p/100),1) if p is not None and 0<p<=100 and v is not None and v>=0 else None
        out.append(dict(id=r['id'],implied_equity_eok=eq,formula='대가 / (지분율 / 100)' if eq is not None else None,stage=f['stage']))
    return out

def pe(rows):
    out=[]
    for r in rows:
        f=r['facts']; t=f['investor_type']; fund=f['fund']; follow='펀드 약정액·집행액 확인' if t=='PE' and fund else '투자 재원·펀드 확인' if t=='PE' else '전략적 인수 목적 확인' if t=='SI' else '투자자 유형 확인'
        out.append(dict(id=r['id'],investor_type=t,buyer=f['buyer'],fund=fund,follow_up=follow))
    return out

def fmt(v): return f'{v:,.1f}'.rstrip('0').rstrip('.') if v is not None else '미공개'
def write(rows,analysis,investors):
    out=[]; a=byid(analysis); p=byid(investors)
    for r in rows:
        f=r['facts']; i=r['id']; target=r['target']; ids=sorted(set(s for v in r['evidence'].values() for s in v)); buyer=f['buyer'] or '미공개 매수인'
        if r['conflicts']:
            fields = ', '.join(label for label, key in FIELDS.items() if any(c['field'] == key for c in r['conflicts']))
            h=f'[보류] {target}, 원문 간 {fields} 충돌'
            s=f'가상 자료의 {fields} 값이 서로 달라 브리핑을 보류한다. 원문 정정 여부를 확인해야 한다.'
        else:
            h=f'{buyer}, {target} {f["stage"] or "거래 검토"}'
            s=f'가상 시연 자료상 {buyer}가 {target} 지분 {fmt(f["stake_pct"])}% 관련 {f["stage"] or "거래"} 단계에 있다. 지분 대가는 {fmt(f["consideration_eok"])+"억원" if f["consideration_eok"] is not None else "미공개"}다.'
            if a[i]['implied_equity_eok'] is not None: s+=f' 동일 주당 가격 가정의 단순 환산 전체 지분가치는 {fmt(a[i]["implied_equity_eok"])}억원이다.'
            if f['expected_close']: s+=f' 종결 예정일은 {f["expected_close"]}이다.'
            if f['closed_on']: s+=f' 거래 종결일은 {f["closed_on"]}이다.'
            if p[i]['fund']: s+=f' 투자 펀드는 {p[i]["fund"]}다.'
            elif f['investor_type']=='PE': s+=' 투자 펀드는 미공개다.'
        out.append(dict(id=i,headline=h,summary=s,sources=ids))
    return out

def check(cases,rows,analysis,investors,drafts):
    # Deterministic audit independent of the model's reviewer.
    truth=byid(research(cases)); r=byid(rows); a=byid(analysis); p=byid(investors); w=byid(drafts)
    expected_a=byid(deal(list(truth.values()))); expected_p=byid(pe(list(truth.values())))
    out=[]
    for i,t in truth.items():
        issues=[]
        if r[i]!=t: issues.append('원문 구조화 불일치')
        if a[i]!=expected_a[i]: issues.append('환산 지분가치 또는 거래 단계 불일치')
        if p[i]!=expected_p[i]: issues.append('PE·펀드 매핑 불일치')
        for conflict in t['conflicts']:
            issues.append(f'{conflict["field"]} 충돌: '+ ' / '.join(fmt(v) if isinstance(v,(int,float)) else str(v) for v in conflict['values'])+' ['+', '.join(conflict['sources'])+']')
        if sorted(set(w[i]['sources']))!=sorted(set(s for v in t['evidence'].values() for s in v)): issues.append('원문 ID 불일치')
        if t['conflicts'] and any('보류' not in str(w[i][key]) for key in ('headline', 'summary')): issues.append('보류 문구 누락')
        if not isinstance(w[i]['summary'],str) or not w[i]['summary'].strip(): issues.append('빈 초안')
        out.append(dict(id=i,verdict='HOLD' if issues else 'REVIEW',issues=issues))
    return out

def call_llm(role,payload,model):
    from openai import OpenAI
    rules=(ROOT/'AGENTS.md').read_text(encoding='utf-8'); prompt=(ROOT/'agents'/f'{role}.md').read_text(encoding='utf-8')
    response=OpenAI().responses.create(model=model,instructions=rules+'\n\n'+prompt,input=json.dumps(payload,ensure_ascii=False),store=False)
    s=response.output_text.strip(); s=re.sub(r'^```(?:json)?\s*|\s*```$','',s)
    return json.loads(s)

def validate_ids(rows,ids):
    if not isinstance(rows,list) or len(rows)!=len(ids) or set(byid(rows))!=set(ids): raise ValueError('에이전트 결과 ID/개수 불일치')

def run(mode='demo',model=None):
    data=read_json(ROOT/'inputs/deals.json'); cases=data['cases']; ids=[c['id'] for c in cases]; now=datetime.now(timezone.utc).isoformat(); logs=[]; stages={}
    if mode=='live' and (not model or not os.getenv('OPENAI_API_KEY')): raise ValueError('live에는 OPENAI_API_KEY와 --model 또는 OPENAI_MODEL 필요')
    def stage(role,payload,fn):
        start=time.perf_counter(); result=call_llm(role,payload,model) if mode=='live' else fn(); validate_ids(result,ids); stages[role]=result; logs.append({'role':role,'count':len(result),'status':'완료','elapsed_ms':round((time.perf_counter()-start)*1000,2)}); return result
    r=stage(ROLES[0],cases,lambda:research(cases)); a=stage(ROLES[1],r,lambda:deal(r)); p=stage(ROLES[2],{'research':r,'analysis':a},lambda:pe(r)); w=stage(ROLES[3],{'research':r,'analysis':a,'pe':p},lambda:write(r,a,p));
    audit=check(cases,r,a,p,w); q=stage(ROLES[4],{'cases':cases,'research':r,'analysis':a,'pe':p,'drafts':w},lambda:audit)
    audit_by=byid(audit); qa=byid(q); records=[]
    for c in cases:
        i=c['id']; rule=audit_by[i]; llm=qa[i]; issues=list(dict.fromkeys(rule['issues']+llm['issues'])); verdict='HOLD' if rule['verdict']!='REVIEW' or llm['verdict']!='REVIEW' else 'REVIEW'
        records.append({**byid(r)[i],'analysis':byid(a)[i],'pe':byid(p)[i],'draft':byid(w)[i],'review':{'verdict':verdict,'issues':issues},'sources':c['sources']})
    bundle={'dataset':data['dataset'],'as_of':data['as_of'],'mode':mode,'model':model if mode=='live' else None,'executed_at_utc':now,'records':records,'logs':logs}
    folder=ROOT/'runs'/mode
    for role,result in stages.items(): dump(folder/f'{role}.json',result)
    dump(folder/'rule_audit.json',audit); dump(folder/'result.json',bundle)
    md=['# DEAL INTELLIGENCE | 실행 브리핑','',f'실행 모드: {mode} ({model if mode=="live" else "규칙 기반 오프라인 시연"})',f'기준일: {data["as_of"]} · 전 건 합성 데이터 · 사람 검수 전','',f'총 {len(records)}건 / 검수 대기 {sum(x["review"]["verdict"]=="REVIEW" for x in records)}건 / 보류 {sum(x["review"]["verdict"]=="HOLD" for x in records)}건','']
    for x in records:
        md.extend([f'## {x["id"]} | {x["draft"]["headline"]}',f'상태: {x["review"]["verdict"]} / 출처: '+', '.join(x['draft']['sources']), '', x['draft']['summary'],'', '후속 확인: '+x['pe']['follow_up']])
        if x['review']['issues']: md.append('보류 사유: '+'; '.join(x['review']['issues']))
        md.append('')
    (folder/'briefing.md').write_text('\n'.join(md),encoding='utf-8')
    if mode=='demo':
        template=(ROOT/'scripts'/'site_template.html').read_text(encoding='utf-8'); encoded=json.dumps(bundle,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026'); (ROOT/'index.html').write_text(template.replace('__BUNDLE__',encoded),encoding='utf-8')
    return bundle

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--mode',choices=['demo','live'],default='demo'); parser.add_argument('--model',default=os.getenv('OPENAI_MODEL')); args=parser.parse_args(); b=run(args.mode,args.model); print(f'{b["mode"]}: {len(b["records"])}건, 검수대기 {sum(x["review"]["verdict"]=="REVIEW" for x in b["records"])}건, 보류 {sum(x["review"]["verdict"]=="HOLD" for x in b["records"])}건')
