/* Independent cooperative expedition. Original adaptation, not the official ruleset. */
(function(root){
'use strict';
const W=6,N=36,types={landing:'Refugi de l’expedició',portal:'Portal ancestral',crystal:'Cristall d’energia',config:'Configurador',nest:'Niu de criatures',workshop:'Taller perdut',jungle:'Camí de la selva'};
const roles=[
{name:'Exploradora',color:'#e4b46a',power:'Pot revelar una localització adjacent sense moure-s’hi.'},
{name:'Pilot',color:'#76bfe5',power:'Un cop per torn, es mou a qualsevol localització revelada.'},
{name:'Enginyer',color:'#d47d6d',power:'Pot activar cristalls i operar configuradors adjacents.'},
{name:'Biòloga',color:'#91bd7a',power:'En retirar una criatura o teranyina, pot retirar-ne dues del mateix tipus.'},
{name:'Rastrejador',color:'#c6a9dc',power:'Pot caminar en diagonal.'},
{name:'Guardiana',color:'#e2d17e',power:'Té quatre punts de resistència en lloc de tres.'}
];
const catalog=[['landing','Refugi de l’expedició'],['portal','Portal del sol'],['portal','Portal de la lluna'],['portal','Portal del bosc'],['portal','Portal de les arrels'],['crystal','Cristall de jade'],['crystal','Cristall de llum'],['crystal','Cristall d’ambre'],['crystal','Cristall de boira'],['config','Mecanisme de pedra'],['config','Rellotge ancestral'],['config','Control de gravetat'],['config','Obelisc de connexió'],['nest','Niu de les arrels'],['nest','Niu de la cova'],['nest','Niu de la boira'],['workshop','Taller de la nau'],['workshop','Magatzem perdut'],['jungle','Clariana de falgueres'],['jungle','Pont de les lianes'],['jungle','Llacuna amagada'],['jungle','Ruïnes del monòlit'],['jungle','Sender de les orquídies'],['jungle','Cascada del temple']];
const equipment={Ració:'Recupera un punt de resistència.',Tallador:'Retira totes les teranyines de la teva casella.',Repel·lent:'Retira totes les criatures de la teva casella.',Bateria:'Guanya una acció addicional.'};
const directions=[[0,-1],[1,0],[0,1],[-1,0]],at=(s,pos)=>s.tiles.find(t=>t.pos===pos&&!t.gone),tile=(s,id)=>s.tiles.find(t=>t.id===id&&!t.gone),current=s=>s.players[s.turn],pos=(x,y)=>x>=0&&x<W&&y>=0&&y<W?y*W+x:-1;
function adj(a,b,diag=false){if(a<0||b<0||a===b)return false;const dx=Math.abs(a%W-b%W),dy=Math.abs(Math.floor(a/W)-Math.floor(b/W));return diag?Math.max(dx,dy)===1:dx+dy===1}
function neighbors(p){return directions.map(([dx,dy])=>pos(p%W+dx,Math.floor(p/W)+dy)).filter(x=>x>=0)}
function shuffle(a,r){a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function note(s,msg,type='info'){s.seq++;s.log.unshift({seq:s.seq,msg,type});s.log=s.log.slice(0,40)}
function connected(s){const live=s.tiles.filter(t=>!t.gone);if(!live.length)return false;const seen=new Set([live[0].pos]),q=[live[0].pos];while(q.length){for(const p of neighbors(q.shift()))if(at(s,p)&&!seen.has(p)){seen.add(p);q.push(p)}}return seen.size===live.length}
function slideTargets(s,id){const t=tile(s,id);if(!t)return [];return neighbors(t.pos).filter(p=>{if(at(s,p))return false;const old=t.pos;t.pos=p;const ok=connected(s);t.pos=old;return ok})}
function threatDeck(r){return shuffle(['egg','egg','egg','hatch','hatch','grow','grow','web','web','move','move','move','rise','collapse','egg','move','web'],r)}
function create(chosen=[0,2],difficulty=0,rng=Math.random){
 if(!Array.isArray(chosen)||chosen.length<2||chosen.length>4||new Set(chosen).size!==chosen.length||chosen.some(x=>!Number.isInteger(x)||!roles[x])||![0,1,2,3].includes(difficulty))throw Error('Configuració incorrecta');
 const slots=[];for(let y=0;y<5;y++)for(let x=0;x<5;x++)if(x||y)slots.push(pos(x,y));
 const fixed={0:pos(4,4),1:pos(2,2),5:pos(2,1),6:pos(3,2),7:pos(2,3),8:pos(1,2),9:pos(1,1)};
 const rest=shuffle(slots.filter(x=>!Object.values(fixed).includes(x)),rng);
 const s={tiles:catalog.map(([type,name],id)=>({id,type,name,pos:fixed[id]??rest.shift(),open:id===0,lit:false,eggs:0,young:0,adults:0,web:0,gone:false})),players:chosen.map(role=>({role,tile:0,hp:role===5?4:3,max:role===5?4:3,gear:['Ració']})),turn:0,round:1,actions:3,threat:difficulty,status:'playing',reason:'',seq:0,log:[],deck:threatDeck(rng),discard:[],rng,flown:false,workshopUsed:false,gearDeck:shuffle(Object.keys(equipment).flatMap(k=>[k,k,k]),rng)};
 // Scramble by legal, reversible moves, preserving a known reachable arrangement.
 for(let k=0;k<8+difficulty*4;k++){const moves=s.tiles.flatMap(t=>slideTargets(s,t.id).map(p=>[t.id,p]));if(moves.length){const [id,p]=moves[Math.floor(rng()*moves.length)];tile(s,id).pos=p}}
 const nests=s.tiles.filter(t=>t.type==='nest');nests.forEach((t,i)=>{t.eggs=1;if(i<difficulty)t.young=1});
 note(s,'L’expedició ha arribat al port espacial. Exploreu la selva i alineeu els quatre cristalls.','start');return s;
}
function ready(s){return s.status==='playing'}
function spend(s){if(!ready(s)||s.actions<=0)return false;s.actions--;return true}
function nearby(s,t,diagonal=false){const here=tile(s,current(s).tile);return !!here&&!!t&&adj(here.pos,t.pos,diagonal)}
function accessible(s,t,type){const p=current(s);return !!t&&t.open&&t.type===type&&(p.tile===t.id||p.role===2&&nearby(s,t))}
function hasConfig(s){return s.tiles.some(t=>accessible(s,t,'config'))}
function power(s,id){const t=tile(s,id);return !!t&&t.type==='portal'&&t.open&&neighbors(t.pos).filter(p=>{const q=at(s,p);return q?.type==='crystal'&&q.open&&q.lit}).length===4}
function canEscape(s,id){const t=tile(s,id);return ready(s)&&s.actions>0&&power(s,id)&&!t.eggs&&!t.young&&!t.adults&&!t.web&&s.players.every(p=>p.tile===id)}
function lose(s,msg){s.status='lost';s.reason=msg;note(s,msg,'loss')}
function check(s){if(!ready(s))return;const total=k=>s.tiles.filter(t=>!t.gone).reduce((a,t)=>a+t[k],0);if(s.players.some(p=>p.hp<=0))return lose(s,'Un explorador ha esgotat la resistència.');if(s.threat>=8)return lose(s,'La selva ha superat el nivell màxim d’amenaça.');if(total('eggs')>20||total('young')>15||total('adults')>12||total('web')>24)return lose(s,'La colònia ha desbordat l’expedició.');if(s.tiles.filter(t=>!t.gone&&t.type==='crystal').length<4||!s.tiles.some(t=>!t.gone&&t.type==='portal'))return lose(s,'Ja no es pot alimentar cap portal.')}
function targets(s,action){if(!ready(s)||s.actions<=0)return [];const p=current(s),here=tile(s,p.tile);if(!here)return [];
 if(action==='move')return s.tiles.filter(t=>!t.gone&&adj(here.pos,t.pos,p.role===4)&&!here.web).map(t=>t.id);
 if(action==='explore')return s.tiles.filter(t=>!t.gone&&!t.open&&(t.id===p.tile||p.role===0&&nearby(s,t))).map(t=>t.id);
 if(action==='activate')return s.tiles.filter(t=>accessible(s,t,'crystal')&&!t.lit&&!t.web&&!t.adults).map(t=>t.id);
 if(action==='slide')return hasConfig(s)?s.tiles.filter(t=>!t.gone&&slideTargets(s,t.id).length).map(t=>t.id):[];
 if(action==='fly')return p.role===1&&!s.flown?s.tiles.filter(t=>!t.gone&&t.open&&t.id!==p.tile).map(t=>t.id):[];
 return [];
}
function act(s,action,id,extra){
 if(!ready(s)||s.actions<=0)return false;const p=current(s),here=tile(s,p.tile),t=tile(s,id);
 if(['move','explore','activate','fly','slide'].includes(action)&&!targets(s,action).includes(id))return false;
 if(action==='move'||action==='fly'){spend(s);p.tile=id;if(action==='fly')s.flown=true;note(s,roles[p.role].name+' arriba a '+(t.open?t.name:'una zona desconeguda')+'.')}
 else if(action==='explore'){spend(s);t.open=true;note(s,'Descoberta: '+t.name+'.','explore')}
 else if(action==='activate'){spend(s);t.lit=true;note(s,t.name+' activat.','good')}
 else if(action==='slide'){if(!slideTargets(s,id).includes(extra))return false;spend(s);t.pos=extra;note(s,'S’ha desplaçat una localització.','slide')}
 else if(action==='clear'){if(!['web','eggs','young','adults'].includes(extra)||!here[extra])return false;spend(s);here[extra]=Math.max(0,here[extra]-(p.role===3?2:1));note(s,'Obstacle retirat.','good')}
 else if(action==='gear'){if(here.type!=='workshop'||!here.open||s.workshopUsed||!s.gearDeck.length||p.gear.length>=4)return false;spend(s);s.workshopUsed=true;const c=s.gearDeck.pop();p.gear.push(c);note(s,'Equipament trobat: '+c+'.','draw')}
 else if(action==='escape'){if(!canEscape(s,p.tile))return false;spend(s);s.status='won';s.reason='El portal està alimentat i tota l’expedició ha escapat!';note(s,s.reason,'win')}
 else return false;check(s);return true;
}
function use(s,index){if(!ready(s)||!Number.isInteger(index))return false;const p=current(s),t=tile(s,p.tile),c=p.gear[index];if(!c)return false;
 if(c==='Ració'){if(p.hp>=p.max)return false;p.hp++}
 else if(c==='Tallador'){if(!t.web)return false;t.web=0}
 else if(c==='Repel·lent'){if(!t.eggs&&!t.young&&!t.adults)return false;t.eggs=t.young=t.adults=0}
 else if(c==='Bateria'){if(s.actions>=4)return false;s.actions++}
 else return false;p.gear.splice(index,1);note(s,'Equipament utilitzat: '+c+'.','good');return true;
}
function drawThreat(s,forced=null){if(!ready(s))return;const pick=a=>a[Math.floor(s.rng()*a.length)],live=s.tiles.filter(t=>!t.gone),nests=live.filter(t=>t.type==='nest');if(!s.deck.length){s.deck=shuffle(s.discard,s.rng);s.discard=[]}
 const card=forced||s.deck.pop();if(!card)return;if(!forced)s.discard.push(card);
 if(card==='egg'){const t=pick(nests.length?nests:live);t.eggs++;note(s,'Un ou nou al niu.','threat')}
 else if(card==='hatch'){let n=0;for(const t of live)if(t.eggs){t.eggs--;t.young++;n++}note(s,n?n+' ous s’han desclòs.':'No hi havia ous per descloure.','threat')}
 else if(card==='grow'){let n=0;for(const t of live)if(t.young){t.young--;t.adults++;n++}note(s,n?n+' criatures han crescut.':'La colònia encara no ha crescut.','threat')}
 else if(card==='web'){const t=pick(live.filter(t=>t.adults||t.young).length?live.filter(t=>t.adults||t.young):nests.length?nests:live);t.web++;note(s,'Una teranyina bloqueja '+(t.open?t.name:'una zona desconeguda')+'.','threat')}
 else if(card==='move'){const dir=pick(directions),moves=[];for(const t of live){const q=at(s,pos(t.pos%W+dir[0],Math.floor(t.pos/W)+dir[1]));if(q&&(t.young||t.adults))moves.push([t,q,t.young,t.adults])}for(const [t,q,y,a] of moves){t.young-=y;t.adults-=a;q.young+=y;q.adults+=a}note(s,'La colònia s’ha desplaçat.','threat')}
 else if(card==='rise'){s.threat++;note(s,'Augmenta l’amenaça de la selva.','threat')}
 else if(card==='collapse'){const candidates=live.filter(t=>['jungle','nest','workshop'].includes(t.type)&&!s.players.some(p=>p.tile===t.id)).filter(t=>{t.gone=true;const ok=connected(s);t.gone=false;return ok});if(candidates.length){const t=pick(candidates);t.gone=true;note(s,(t.open?t.name:'Una zona desconeguda')+' ha col·lapsat.','danger')}else note(s,'El terreny tremola, però res no col·lapsa.','threat')}
 check(s);
}
function end(s){if(!ready(s))return false;const count=s.threat<3?1:s.threat<6?2:3;for(let i=0;i<count&&ready(s);i++)drawThreat(s);if(ready(s)){for(const p of s.players){const t=tile(s,p.tile);if(t.adults){p.hp=Math.max(0,p.hp-1);note(s,roles[p.role].name+' perd resistència.','danger')}}check(s)}if(ready(s)){s.turn=(s.turn+1)%s.players.length;if(!s.turn)s.round++;s.actions=3;s.flown=false;s.workshopUsed=false;note(s,'Torn de '+roles[current(s).role].name+'.','turn')}return true}
root.Jungle={W,N,types,roles,catalog,equipment,create,at,tile,current,adj,neighbors,connected,slideTargets,targets,power,canEscape,hasConfig,act,use,end,drawThreat};
})(globalThis);
