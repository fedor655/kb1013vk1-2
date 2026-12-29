# висячие концы: сеть, у которой только один вывод; затворы без источника; ключи, у которых выводы на одной сети
import json, collections, sys
nl=json.load(open(sys.argv[1],encoding='utf8')); T=nl['transistors']; nm={int(k):v.get('name') for k,v in nl['nets'].items()}
G=collections.defaultdict(list); S=collections.defaultdict(list)
for t in T:
    G[t['g']].append(t); S[t['s']].append(t); S[t['d']].append(t)
rail={k for k,v in nm.items() if v in('VDD','VSS')}
print('транзисторов',len(T),collections.Counter(t['type'] for t in T),'шины',len(rail))
one=[(n,S[n][0]) for n in S if len(S[n])==1 and n not in G and n not in rail]
print('сеть = один вывод и больше ничего:',len(one)); print(collections.Counter(t.get('tile') for n,t in one).most_common(8))
for n,t in one:
    if t.get('tile') not in('ROM','RAM'): print('   ',n,nm.get(n),t['type'],t['x'],t['y'],'g',t['g'],'s' if t['s']==n else 'd','другой',t['d'] if t['s']==n else t['s'],t.get('tile'))
f=[n for n in G if n not in S and n not in rail]; print('затворы без источника:',len(f))
for n in f: print('   ',n,nm.get(n),[(t['type'],t['x'],t['y']) for t in G[n]][:4])
sd=[t for t in T if t['s']==t['d']]; print('оба вывода на одной сети:',len(sd),collections.Counter((t.get('tile')=='ROM',t['s'] in rail) for t in sd))
off=[t for t in T if t['g'] in rail]; print('затвор на шине:',len(off)); 
for t in off: print('   ',t['type'],t['x'],t['y'],'затвор',nm[t['g']],'s',nm.get(t['s']) or t['s'],'d',nm.get(t['d']) or t['d'],t.get('tile'))
