import {el,button} from './dom.js';
import {clearSlot,storeSlot,recoverClassicSlot,type Profile} from './storage.js';
import {LEVELS,unlocked} from './economy.js';
import {LABELS,KINDS,type GameRecord} from './types.js';
export function renderSlots(parent:HTMLElement,p:Profile,current:GameRecord|null,resume:(r:GameRecord)=>void,changed:()=>void){
 const body=el('section','panel');parent.append(body);let msg='';
 function render(){
  body.replaceChildren();body.append(el('h2','',p.slots.filter(Boolean).length+' / 10 espais ocupats'));
  if(msg)body.append(el('p','notice',msg));
  const grid=el('div','grid');
  p.slots.forEach((slot,i)=>{const card=el('section','panel');card.append(el('h3','','Espai '+(i+1)));
   if(slot){card.append(el('strong','',LABELS[slot.kind]),el('p','muted',slot.moves.length+' jugades · '+slot.difficulty+' · '+slot.date.slice(0,10)),button('Continuar',()=>resume(slot),'primary',slot.mode==='bot'&&!unlocked(p,slot.difficulty)),button('Eliminar',()=>{if(confirm('Eliminar aquest desament?')){clearSlot(p,i);changed();render()}}))}
   else card.append(el('p','muted','Espai lliure'));
   if(current&&!current.finished&&['local','bot'].includes(current.mode))card.append(button(slot?'Substituir amb partida actual':'Desar partida actual',()=>{if(slot&&!confirm('Substituir aquest desament?'))return;msg=storeSlot(p,i,current)?'Partida desada.':'No es pot desar aquesta partida.';changed();render()}));
   grid.append(card)
  });body.append(grid);
  const old=p.legacySlots.filter(Boolean).length;if(old){body.append(el('h3','','Desaments clàssics · '+old));p.legacySlots.forEach((slot,i)=>{if(!slot)return;const row=el('div','row');const raw=slot as {kind?:string;date?:string};row.append(el('span','','Espai '+(i+1)+' · '+(raw.kind??'Partida')+' · '+(raw.date??'')),button('Recuperar partida antiga',()=>{msg=recoverClassicSlot(p,i)?'Partida reconstruïda i desada.':'No es pot recuperar sense risc: format, regles o espai incompatible. L’original es conserva.';changed();render()}));body.append(row)})}
 }render()
}
export function renderStatistics(parent:HTMLElement,p:Profile){
 const panel=el('section','panel');parent.append(panel);let tab=0;
 function render(){panel.replaceChildren();const tabs=el('div','row');['Estratègia','Dificultats','Arcade'].forEach((name,i)=>tabs.append(button(name,()=>{tab=i;render()},tab===i?'active':'')));panel.append(tabs);
 if(tab===2){const a=p.arcade;for(const [k,v] of [['Curses finalitzades',a.runs],['Rècord Dino Run',a.best],['Monedes',a.coins],['Millor temps (s)',a.time],['Sprints',a.sprint],['Expedicions',a.expedition],...Object.entries(a.mines).map(([k,v])=>['Victòries '+k,v])])panel.append(el('p','',k+' · '+v));return}
 const rows=tab===0?KINDS.map(k=>[LABELS[k],LEVELS.map(d=>p.results[k+':'+d]) ] as const):LEVELS.map(d=>[d,KINDS.map(k=>p.results[k+':'+d])] as const);
 const totals=Object.values(p.results).reduce((s,r)=>[s[0]+r[0],s[1]+r[1],s[2]+r[2]],[0,0,0]),n=totals.reduce((a,b)=>a+b,0);panel.append(el('h2','','Partides contra bots: '+n),el('p','','Victòries '+totals[0]+' · Derrotes '+totals[1]+' · Empats '+totals[2]),el('p','muted','Millor ratxa: '+Math.max(0,...Object.values(p.bestStreaks))+' · Victòries sense ajuda: '+p.cleanWins));
 for(const [name,values] of rows){const r=values.reduce((s,v)=>[s[0]+(v?.[0]??0),s[1]+(v?.[1]??0),s[2]+(v?.[2]??0)],[0,0,0]),count=r.reduce((a,b)=>a+b,0),line=el('div','panel');line.append(el('strong','',name),el('p','muted',r[0]+' V · '+r[1]+' D · '+r[2]+' E · '+(count?(100*r[0]/count).toFixed(1)+'%':'—')));const bar=el('div','stat-bar');r.forEach((v,i)=>{const part=el('span');part.style.width=(count?v/count*100:0)+'%';part.className='stat-'+i;bar.append(part)});line.append(bar);panel.append(line)}
 panel.append(el('p','muted','Partides locals: '+(p.legacyLocalGames+p.records.filter(r=>r.mode==='local').length)+' · Les partides en línia no compten per al progrés.'));
 }render()
}
