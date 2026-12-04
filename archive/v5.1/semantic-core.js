/* Japan semantic core 5.1 — deterministic read model, no speculative identity merge. */
(function(root){
'use strict';
const str=x=>String(x??''), exact=x=>str(x).normalize('NFC').trim().replace(/\s+/g,' '), id=(t,x)=>t+':'+encodeURIComponent(exact(x)), mbid=x=>/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(str(x)), norm=x=>str(x).normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase(), list=x=>Array.isArray(x)?x:[], uniq=x=>[...new Set(x.filter(Boolean))], http=x=>/^https?:\/\//i.test(str(x)), url=x=>{const v=str(x).trim();if(!http(v)||/[\u0000-\u0020\u007f]/.test(v))return '';const m=v.match(/^(https?):\/\/([a-z0-9.-]+(?::[0-9]+)?)([/?#].*)?$/i);if(!m)return '';return m[1].toLowerCase()+'://'+m[2].toLowerCase()+(m[3]||'/')};
const instruments=[['guitarra',/\bguitarras?\b|\bguitars?\b/],['baixo',/\bbaixo\b|\bbass\b/],['bateria',/\bbateria\b|\bdrums?\b/],['percussão',/\bpercussao\b|\bpercussion\b/],['sintetizador',/\bsintetizadores?\b|\bsynthesizers?\b|\bsynthesisers?\b/],['teclado',/\bteclados?\b|\bkeyboards?\b/],['piano',/\bpiano\b/],['vibrafone',/\bvibrafone\b|\bvibraphone\b/],['violoncelo',/\bvioloncelo\b|\bcello\b/],['violino',/\bviolino\b|\bviolin\b/],['flauta',/\bflauta\b|\bflute\b/],['trompete',/\btrompete\b|\btrumpet\b/],['mellotron',/\bmellotron\b/],['voz',/\bvoz\b|\bvocais\b|\bvocals?\b/],['saxofone',/\bsaxofone\b|\bsaxophone\b/]];
function build(data,graph,history){
 const entities=new Map(), relations=new Map(), assertions=new Map(), oldToNew=new Map(), known=new Set(list(data.profiles).map(p=>exact(p.name))), refById=new Map(), occById=new Map(), edgeAdj=new Map();
 function put(key,type,label,properties={},state='catalogado'){
  if(!key||!exact(label))return '';
  let n=entities.get(key);if(!n){n={id:key,type,label:exact(label),status:state,attributes:{},variants:[]};entities.set(key,n)}
  if(n.type!==type)throw Error('Colisão de tipo: '+key);
  if(exact(label)!==n.label&&!n.variants.includes(exact(label)))n.variants.push(exact(label));
  for(const [k,v] of Object.entries(properties)){if(v==null||v===''||Array.isArray(v)&&!v.length)continue;const a=n.attributes[k]||(n.attributes[k]=[]);for(const item of Array.isArray(v)?v:[v])if(!a.some(old=>JSON.stringify(old)===JSON.stringify(item)))a.push(item)}
  return key;
 }
 function edge(from,to,predicate,status='catalogado',sources=[],context=''){
  if(!from||!to||from===to||!entities.has(from)||!entities.has(to))return;
  const key=JSON.stringify([from,to,predicate,status,context]);let e=relations.get(key);
  if(!e){e={from,to,predicate,status,context,sources:[]};relations.set(key,e)}
  e.sources=uniq([...e.sources,...sources.filter(Boolean)]);
 }
 function source(u,label){const v=url(u);return v?put(id('source',v),'source',label||v,{url:v},'referência documental'):''}
 function person(name,profile){name=exact(name);return name?put(id(known.has(name)?'person':'name',name),known.has(name)?'person':'name',name,profile?{biografia:profile.bio,função:profile.role,projetos:profile.projects}: {},known.has(name)?'identidade local do integrante':'nome documental; identidade externa pendente'):''}
 function artist(name){return known.has(exact(name))?person(name):put(id('artist',name),'artist',name,{},'projeto ou artista catalogado')}
 function work(m,title){return mbid(m)?put('work:'+m.toLowerCase(),'work',title,{mbid:m,url:'https://musicbrainz.org/work/'+m},'MBID documentado na base'):''}
 function recording(m,title){return mbid(m)?put('recording:'+m.toLowerCase(),'recording',title,{mbid:m,url:'https://musicbrainz.org/recording/'+m},'MBID documentado na base'):''}
 function edition(m,title){return mbid(m)?put('edition:'+m.toLowerCase(),'edition',title,{mbid:m,url:'https://musicbrainz.org/release/'+m},'MBID de edição registrado'):''}
 function release(m,title,local){return put(mbid(m)?'release-group:'+m.toLowerCase():id('release-candidate',local),mbid(m)?'release-group':'release-candidate',title,mbid(m)?{mbid:m,url:'https://musicbrainz.org/release-group/'+m}:{referência:local},mbid(m)?'MBID de grupo registrado':'referência individual; identidade pendente')}
 const srcs=rs=>uniq(list(rs).map(x=>source(data.sources?.[x]||x)));
 for(const p of list(data.profiles))person(p.name,p);
 for(const [k,v] of Object.entries(data.sources||{}))source(v,k);
 for(const r of list(data.records)){
  const a=artist(r.artist), lid=release(r.mb,r.title,r.id), rid=put(id('catalog',r.id),'catalog',r.title,{idLegado:r.id,data:r.date,formato:r.type,gravadora:r.label,nota:r.note,créditosGerais:r.credits},'referência editorial preservada'), ss=srcs(r.source);
  refById.set(r.id,{rid,lid,a});oldToNew.set('release:'+r.id,rid);edge(rid,lid,'referencia lançamento','catalogado',ss);edge(lid,a,'artista creditado no catálogo','catalogado',ss);
  for(const p of list(r.people))edge(rid,person(p),'associação catalográfica (não crédito de faixa)','contextual',ss);
  if(r.editionId)edge(edition(r.editionId,r.title),lid,'edição do lançamento','catalogado',ss);
  for(const k of ['yt','sp','lyrics','stream3'])if(http(r[k])){const u=url(r[k]);const pid=source(u);edge(rid,pid,'link externo de lançamento','herdado; reprodução não testada',ss,k)}
  for(const s of ss)edge(rid,s,'fonte de catálogo');
 }
 for(const o of list(graph.occurrences)){
  const ref=refById.get(o.recordId);if(!ref)continue;const ss=srcs(o.source), oid=put(id('occurrence',o.id),'occurrence',o.title,{idLegado:o.id,referência:o.recordId,posição:o.position,duração:o.duration,versão:o.kind,escopo:o.scope,nota:o.notes,créditosTexto:o.rawCredits},'ocorrência preservada');
  occById.set(o.id,oid);oldToNew.set('occ:'+o.id,oid);
  const w=work(o.workId,o.base||o.title), rec=o.recordingStatus==='contestado'?'':recording(o.recordingId,o.title), ed=edition(o.editionId,o.release), a=artist(o.project||o.artist);
  if(w)edge(oid,w,'ocorrência da composição','MBID explícito na ocorrência',ss);
  else {const key=id('work-candidate',o.groupId||o.id), cand=put(key,'work-candidate',o.base||o.title,{grupoLegado:o.groupId},'hipótese de agrupamento, não identidade');edge(oid,cand,'candidato de composição','candidato',ss);if(str(o.groupId).startsWith('work:')){const maybe=work(str(o.groupId).slice(5),o.base||o.title);if(maybe)edge(cand,maybe,'possível correspondência','candidato',ss)}}
  if(rec){edge(oid,rec,'ocorrência da gravação','MBID explícito na ocorrência',ss);if(w)edge(rec,w,'gravação da composição','vínculo por ocorrência documentada',ss,oid)}
  else {const cand=put(id('recording-candidate',o.id),'recording-candidate',o.title,{versão:o.kind,ponteiroContestado:o.recordingPointer},'identidade não resolvida');edge(oid,cand,'candidato de gravação',o.recordingStatus==='contestado'?'contestado':'candidato',ss)}
  edge(oid,ref.rid,'consta na referência editorial','catalogado',ss);if(ed){edge(oid,ed,'consta em edição','vínculo catalogado',ss);edge(ed,ref.lid,'edição associada ao lançamento','catalogado',ss)}
  edge(oid,a,'projeto da ocorrência','catalogado',ss);
  for(const c of list(o.credits)){
   const pn=person(c.name), status=c.status||'herdado';edge(oid,pn,'crédito: '+str(c.role),status,ss,str(c.scope));
   if(!/não comprova|não identificad|ideia original|citad[oa] na entrevista/i.test(str(c.role)))for(const [label,re] of instruments)if(re.test(norm(c.role))){const instr=put(id('instrument',label),'instrument',label,{},'vocabulário de instrumentos e voz');edge(oid,instr,'termo de instrumento extraído do crédito','extração textual',ss,exact(c.name)+' · '+str(c.scope))}
  }
  if(/^\d{4}-\d{2}-\d{2}$/.test(str(o.performanceDate))&&exact(o.venue)&&a){const ev=put(id('concert',JSON.stringify([a,o.performanceDate,exact(o.venue)])),'concert',o.venue+' · '+o.performanceDate,{data:o.performanceDate,local:o.venue,artista:o.project||o.artist},'evento identificado por data, local e artista; referência local');edge(oid,ev,'captação associada ao evento','documentado no catálogo',ss);edge(ev,a,'artista associado','catalogado',ss)}
  for(const s of ss)edge(oid,s,'fonte da ocorrência');
  for(const [k,v] of Object.entries(o.links||{}))if(http(v)&&!k.endsWith('Search')){let u=url(v),li=source(u);edge(oid,li,k.endsWith('Direct')?'reprodução vinculada à ocorrência':'link de lançamento',k.endsWith('Direct')?'documentado; reprodução não testada':'herdado; reprodução não testada',ss,k)}
 }
 for(const r of list(graph.relations))edge(occById.get(r.from),occById.get(r.to),r.relation,r.status,srcs([r.source]));
 const provenance=graph.provenance||{};for(const c of list(provenance.claims)){const cid=exact(c.id);if(!cid)continue;const ss=srcs(c.sources), oid=occById.get(provenance.claimOccurrence?.[cid]);const row={...c,subject:oid||null,sourceIds:ss};if(!assertions.has(cid))assertions.set(cid,row);if(oid)for(const s of ss)edge(oid,s,'evidência de '+c.field,c.status,ss,cid)}
 const japan=artist('Japan');
 for(const s of list(history.sources)){const sid=source(s.url,s.title);if(sid)put(sid,'source',s.title,{código:s.code,nota:s.note,referência:s.title},'referência documental')}
 const hm=new Map(list(history.sources).map(s=>[s.code,source(s.url,s.title)]));
 for(const item of list(history.items)){const h=put(id(item.type,item.key),item.type,item.title,{texto:item.text,rota:item.anchor},'registro historiográfico existente');edge(h,japan,'assunto principal','contexto editorial');for(const c of list(item.codes))edge(h,hm.get(c),'fonte historiográfica','referência editorial');for(const r of list(item.releases)){const target=refById.get(r);if(target)edge(h,target.lid,'lançamento citado','referência editorial')}}
 const all=[...entities.values()], rels=[...relations.values()];for(const e of rels){for(const k of [e.from,e.to]){if(!edgeAdj.has(k))edgeAdj.set(k,[]);edgeAdj.get(k).push(e)}}
 const counts={};for(const n of all)counts[n.type]=(counts[n.type]||0)+1;
 const issues={duplicateIds:all.length-new Set(all.map(n=>n.id)).size,dangling:rels.filter(e=>!entities.has(e.from)||!entities.has(e.to)||e.sources.some(s=>!entities.has(s))).length,unmappedClaims:[...assertions.values()].filter(x=>!x.subject).length,sourceOccurrences:list(graph.occurrences).length,modeledOccurrences:counts.occurrence||0};
 if(issues.duplicateIds||issues.dangling||issues.modeledOccurrences!==issues.sourceOccurrences)throw Error(JSON.stringify(issues));
 const searchIndex=all.map(n=>({n,text:norm([n.label,n.type,n.id,...n.variants,...Object.values(n.attributes).flat().map(x=>typeof x==='object'?JSON.stringify(x):x)].join(' '))}));
 return {schema:'japan-semantic-5.1',entities:all,relations:rels,assertions:[...assertions.values()],conflicts:list(provenance.conflicts),counts,issues,lookup:key=>entities.get(key),adj:key=>edgeAdj.get(key)||[],search(q,type){const terms=norm(q).split(/\s+/).filter(Boolean);return searchIndex.filter(x=>(!type||x.n.type===type)&&terms.every(t=>x.text.includes(t))).map(x=>x.n)}};
}
root.JapanSemantic={build};
})(typeof globalThis!=='undefined'?globalThis:window);