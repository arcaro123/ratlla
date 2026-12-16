import {CATALOG,EXTRAS,PACKS,type CosmeticTab} from './catalog.js';
import {buy,buyExtra,requirement,achievements,refreshAchievements,dailyDeal,itemPrice,buyPack,packPrice,packRequirement,packItems,type Economy} from './economy.js';
import {el,button,asset} from './dom.js';
let tab:CosmeticTab|'extras'|'packs'='boards';
const labels={backgrounds:'Fons',boards:'Taulers',pieces:'Fitxes',marks:'Marques',fx:'Victòria',extras:'Extres',packs:'Col·leccions'};
const backgrounds:Record<string,string>={alps:'mountains',forestlake:'forest_lake',citylights:'city_night',desert:'desert',coast:'coast',sakura:'japanese_garden',casino:'casino',mist:'mist_forest',forest:'mist_forest',sunset:'canyon',paper:'paper',violet:'mineral',marble:'marble',mineral_luxe:'mineral',obsidian_hall:'obsidian',bronze_atelier:'bronze',valley_prime:'prehistoric_valley',volcanic_land:'volcano',canyon_rocks:'canyon',glacial_peak:'glacier'};
const materials:Record<string,string>={walnut:'walnut',marble_stone:'marble',obsidian:'obsidian',cyber:'teal_mineral',medieval:'natural_stone',crystal_ice:'crystal',jade_inlay:'teal_mineral',steel_forged:'brushed_steel',bronze_inlay:'engraved_bronze',onyx_glass:'obsidian'};
const art=(path:string)=>'url("'+asset(path)+'")';
export function applyCosmetics(p:Economy){
 const root=document.documentElement;
 const bg=backgrounds[p.equipped.backgrounds];root.style.setProperty('--background-art',art(bg?'backgrounds/'+bg+'.jpg':'home/background.jpg'));
 const material=materials[p.equipped.boards];if(material)root.style.setProperty('--board-art',art('textures/materials/'+material+'.jpg'));else root.style.removeProperty('--board-art');
 const classic=p.equipped.pieces==='classic';for(const [key,suffix] of [['first','w'],['second','b'],['c4first','c1'],['c4second','c2']])root.style.setProperty('--piece-'+key,art(classic&&key.startsWith('c4')?'gameplay/c4_disc'+(suffix==='c1'?1:2)+'.png':'pieces/'+p.equipped.pieces+'_'+suffix+'.png'));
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
  if(tab==='packs'){
 const grid=el('div','grid');for(const pack of PACKS){const card=el('section','panel'),price=packPrice(p,pack),why=packRequirement(p,pack),items=packItems(pack),active=items.every(c=>p.equipped[c.tab]===c.id);if(['imperial','obsidiana','kyoto','industrial','atelier','arctic','roma'].includes(pack.id)){const im=el('img','shop-art');im.src=asset('shop/'+pack.id+'.jpg');im.alt=pack.name;im.loading='lazy';card.append(im)}card.append(el('h3','',pack.name),el('p','muted',items.map(c=>c.name).join(' · ')),el('p','',why|| (price?price+' punts':'En propietat')),button(active?'Equipat':price?'Comprar col·lecció':'Equipar',()=>{msg=buyPack(p,pack)||'Col·lecció equipada.';applyCosmetics(p);changed();render()},'primary',active||!!why||p.points<price));grid.append(card)}body.append(grid)
 }else if(tab==='extras'){
   body.append(el('p','','Inventari: '+p.items.hints+' pistes · '+p.items.undos+' desfer · '+p.items.double+' multiplicadors'));
   const grid=el('div','grid');for(const e of EXTRAS){const card=el('section','panel');card.append(el('h3','',e.name),el('p','muted','Usos: '+e.amount),button(e.price+' punts',()=>{msg=buyExtra(p,e.id)||'Comprat.';changed();render()},'primary',p.points<e.price));grid.append(card)}body.append(grid)
  }else{
   const grid=el('div','grid');for(const c of CATALOG.filter(c=>c.tab===tab).sort((a,b)=>a.price-b.price)){
    const card=el('section','panel'),preview=el('div','shop-preview');for(const color of c.colors.slice(0,4)){const swatch=el('span');swatch.style.backgroundColor=color;preview.append(swatch)}
    if(!c.colors.length)preview.textContent=c.tab==='fx'?'✦':'♛';
    if(c.tab==='backgrounds'&&backgrounds[c.id]){preview.replaceChildren();const im=el('img','shop-art');im.src=asset('backgrounds/'+backgrounds[c.id]+'.jpg');im.alt=c.name;im.loading='lazy';preview.append(im)}
    if(c.tab==='boards'&&materials[c.id])preview.style.backgroundImage=art('textures/materials/'+materials[c.id]+'.jpg');
    if(c.tab==='pieces'){preview.replaceChildren();for(const suffix of ['w','b']){const im=el('img','shop-piece');im.src=asset('pieces/'+c.id+'_'+suffix+'.png');im.alt=c.name;im.loading='lazy';preview.append(im)}}
    const price=itemPrice(p,c),deal=dailyDeal(),discount=deal.tab===c.tab&&deal.id===c.id&&!p.owned[c.tab].includes(c.id);
    const owned=p.owned[c.tab].includes(c.id),active=p.equipped[c.tab]===c.id,why=owned?'':requirement(p,c);
    card.append(preview,el('h3','',c.name),el('p','muted',why|| (owned?'En propietat':price+' punts'+(discount?' · Oferta −30%':''))));
    card.append(button(active?'Equipat':owned?'Equipar':'Comprar',()=>{msg=buy(p,c)||'Equipat.';applyCosmetics(p);changed();render()},'primary',active||!!why||!owned&&p.points<price));grid.append(card)
   }body.append(grid)
  }
  message.textContent=msg; if(msg)body.prepend(message)
 }render()
}
export function renderAchievements(parent:HTMLElement,p:Economy){
 refreshAchievements(p);const all=achievements(p),done=all.filter(a=>p.achievements.includes(a.id)).length;const panel=el('section','panel');panel.append(el('h2','',done+' / '+all.length+' assoliments'));
 const list=el('div','grid');for(const a of all){const complete=p.achievements.includes(a.id),hidden=a.secret&&!complete;const card=el('section','panel');card.append(el('h3','',hidden?'Assoliment secret':a.name),el('p',complete?'status':'muted',complete?'Completat':hidden?'Per descobrir':Math.min(a.value,a.target)+' / '+a.target));if(!hidden){const progress=el('progress');progress.max=a.target;progress.value=complete?a.target:Math.min(a.value,a.target);card.append(progress)}list.append(card)}panel.append(list);parent.append(panel)
}
