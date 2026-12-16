import {CATALOG,EXTRAS,type CosmeticTab} from './catalog.js';
import {buy,buyExtra,requirement,achievements,refreshAchievements,type Economy} from './economy.js';
import {el,button} from './dom.js';
let tab:CosmeticTab|'extras'='boards';
const labels={backgrounds:'Fons',boards:'Taulers',pieces:'Fitxes',marks:'Marques',fx:'Victòria',extras:'Extres'};
export function applyCosmetics(p:Economy){
 const root=document.documentElement;
 const colors=(t:CosmeticTab)=>CATALOG.find(c=>c.tab===t&&c.id===p.equipped[t])?.colors??[];
 for(const [t,keys,indices] of [['boards',['--theme-light','--theme-dark','--theme-c4','--theme-hole'],[0,1,2,3]],['pieces',['--theme-first','--theme-second','--theme-c4first','--theme-c4second'],[0,2,4,6]],['marks',['--theme-mark'],[0]],['backgrounds',['--theme-bg'],[2]]] as const){
  const c=colors(t);keys.forEach((key,i)=>{if(p.equipped[t]!==({boards:'classic',pieces:'classic',marks:'orange',backgrounds:'auto'} as const)[t]&&c[indices[i]])root.style.setProperty(key,c[indices[i]]);else root.style.removeProperty(key)})
 }
}
export function renderShop(parent:HTMLElement,p:Economy,changed:()=>void){
 const body=el('section','panel'),message=el('p','notice');parent.append(body);let msg='';
 function render(){
  body.replaceChildren();body.append(el('h2','','Saldo: '+p.points+' punts'),el('p','muted','Només punts aconseguits jugant; no hi ha compres amb diners reals.'));
  const row=el('div','row');for(const t of Object.keys(labels) as (keyof typeof labels)[])row.append(button(labels[t],()=>{tab=t;render()},t===tab?'active':''));body.append(row);
  if(tab==='extras'){
   body.append(el('p','','Inventari: '+p.items.hints+' pistes · '+p.items.undos+' desfer · '+p.items.double+' multiplicadors'));
   const grid=el('div','grid');for(const e of EXTRAS){const card=el('section','panel');card.append(el('h3','',e.name),el('p','muted','Usos: '+e.amount),button(e.price+' punts',()=>{msg=buyExtra(p,e.id)||'Comprat.';changed();render()},'primary',p.points<e.price));grid.append(card)}body.append(grid)
  }else{
   const grid=el('div','grid');for(const c of CATALOG.filter(c=>c.tab===tab).sort((a,b)=>a.price-b.price)){
    const card=el('section','panel'),preview=el('div','shop-preview');for(const color of c.colors.slice(0,4)){const swatch=el('span');swatch.style.backgroundColor=color;preview.append(swatch)}
    if(!c.colors.length)preview.textContent=c.tab==='fx'?'✦':'♛';
    const owned=p.owned[c.tab].includes(c.id),active=p.equipped[c.tab]===c.id,why=owned?'':requirement(p,c);
    card.append(preview,el('h3','',c.name),el('p','muted',why|| (owned?'En propietat':c.price+' punts')));
    card.append(button(active?'Equipat':owned?'Equipar':'Comprar',()=>{msg=buy(p,c)||'Equipat.';applyCosmetics(p);changed();render()},'primary',active||!!why||!owned&&p.points<c.price));grid.append(card)
   }body.append(grid)
  }
  message.textContent=msg; if(msg)body.prepend(message)
 }render()
}
export function renderAchievements(parent:HTMLElement,p:Economy){
 refreshAchievements(p);const all=achievements(p),done=all.filter(a=>p.achievements.includes(a.id)).length;const panel=el('section','panel');panel.append(el('h2','',done+' / '+all.length+' assoliments'));
 const list=el('div','grid');for(const a of all){const complete=p.achievements.includes(a.id),hidden=a.secret&&!complete;const card=el('section','panel');card.append(el('h3','',hidden?'Assoliment secret':a.name),el('p',complete?'status':'muted',complete?'Completat':hidden?'Per descobrir':Math.min(a.value,a.target)+' / '+a.target));if(!hidden){const progress=el('progress');progress.max=a.target;progress.value=complete?a.target:Math.min(a.value,a.target);card.append(progress)}list.append(card)}panel.append(list);parent.append(panel)
}
