/* Independent cooperative expedition, adapted rules. */
(function(root){
'use strict';
const W=6,N=36,types={landing:'Refugi',portal:'Portal',crystal:'Cristall il·luminat',config:'Configurador',compeller:'Impulsor',destruct:'Desintegrador',electrifier:'Electrificador',broken:'Cristall trencat',tunnel:'Túnel',workshop:'Taller'};
const roles=[
{name:'Exploradora',color:'#e4b46a',power:'Pot avançar fins a dues caselles per acció.'},
{name:'Pilot',color:'#76bfe5',power:'Un vol per torn a una zona explorada (una acció).'},
{name:'Enginyer',color:'#d47d6d',power:'Pot operar màquines també des d’una casella adjacent.'},
{name:'Biòloga',color:'#91bd7a',power:'Retira totes les cries i adults de la seva casella amb una acció.'},
{name:'Rastrejador',color:'#c6a9dc',power:'Pot caminar en diagonal si no hi ha teranyines als passos.'},
{name:'Guardiana',color:'#e2d17e',power:'Té quatre punts de resistència i pot curar un company a la seva casella amb una acció.'}
];
const catalog=[['landing','Refugi de l’expedició'],['portal','Portal del sol'],['portal','Portal de la lluna'],['portal','Portal del bosc'],['portal','Portal de les arrels'],['crystal','Cristall de jade'],['crystal','Cristall de llum'],['crystal','Cristall d’ambre'],['crystal','Cristall de boira'],['config','Configurador de pedra'],['config','Rellotge ancestral'],['config','Control de gravetat'],['config','Obelisc de connexió'],['compeller','Impulsor de les arrels'],['compeller','Impulsor de la cova'],['compeller','Impulsor de la boira'],['workshop','Taller de la nau'],['destruct','Desintegrador de roca'],['destruct','Desintegrador del bosc'],['electrifier','Electrificador'],['broken','Cristall apagat'],['broken','Cristall fracturat'],['tunnel','Túnel de les orquídies'],['tunnel','Túnel del temple']];
const equipment={'Farmaciola':'Recupera tota la resistència d’un explorador a la teva casella.','Tallador':'Retira totes les teranyines connectades a una casella.','Repel·lent':'Retira tots els ous, cries i adults d’una casella.','Bateria':'Guanya dues accions si ets el jugador actiu.','Propulsor':'Mou el propietari a qualsevol casella existent, amb un company opcional.','Escut':'Protegeix el propietari de la pròxima picada.','Escàner':'Mira el contingut d’una casella oculta sense revelar-la.'};
const gearCards=['Farmaciola','Farmaciola','Tallador','Tallador','Repel·lent','Repel·lent','Bateria','Propulsor','Propulsor','Propulsor','Escut','Escut','Escàner'];
const features={nest:[2,5,7,13,14,15],tunnel:[1,6,8,19,22,23],gear:[9,10,11,12,13,14,15,16,17,18]};
const D=[[0,-1],[1,0],[0,1],[-1,0]],at=(s,p)=>s.tiles.find(t=>t.pos===p&&!t.gone),tile=(s,id)=>s.tiles.find(t=>t.id===id&&!t.gone),current=s=>s.players[s.turn],pos=(x,y)=>x>=0&&x<W&&y>=0&&y<W?y*W+x:-1;
function adj(a,b,diag=false){if(a<0||b<0||a===b)return false;const x=Math.abs(a%W-b%W),y=Math.abs(Math.floor(a/W)-Math.floor(b/W));return diag?Math.max(x,y)===1:x+y===1}
function neighbors(p){return D.map(([x,y])=>pos(p%W+x,Math.floor(p/W)+y)).filter(x=>x>=0)}
function shuffle(a,r){a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function note(s,msg,type='info',detail={}){s.log.unshift({seq:++s.seq,msg,type,...detail});s.log=s.log.slice(0,40)}
const edge=(a,b)=>a<b?a+':'+b:b+':'+a;
const blocked=(s,a,b)=>!!s.webs[edge(a.id,b.id)];
function syncWeb(s){for(const t of s.tiles)t.web=0;for(const [k,n] of Object.entries(s.webs)){const [a,b]=k.split(':').map(Number),x=tile(s,a),y=tile(s,b);if(!x||!y||!adj(x.pos,y.pos)||n<=0)delete s.webs[k];else{x.web+=n;y.web+=n}}}
function webEdges(s,id){return Object.entries(s.webs).filter(([k])=>k.split(':').map(Number).includes(id)).map(([k,n])=>({id:k.split(':').map(Number).find(x=>x!==id),n}))}
function clearWeb(s,id){for(const e of webEdges(s,id))delete s.webs[edge(id,e.id)];syncWeb(s)}
function connected(s){const live=s.tiles.filter(t=>!t.gone);if(!live.length)return false;const seen=new Set([live[0].pos]),q=[live[0].pos];while(q.length)for(const p of neighbors(q.shift()))if(at(s,p)&&!seen.has(p)){seen.add(p);q.push(p)}return seen.size===live.length}
function slideTargets(s,id){const t=tile(s,id);if(!t)return [];const out=[];for(const [dx,dy] of D){let x=t.pos%W+dx,y=Math.floor(t.pos/W)+dy,p;while((p=pos(x,y))>=0&&!at(s,p)){if(neighbors(p).some(q=>{const n=at(s,q);return n&&n.id!==id}))out.push(p);x+=dx;y+=dy}}return out}
const deckCards=[...D.map((_,i)=>'move'+i),...D.map((_,i)=>'web'+i),'spawn','hatch','grow','egg','emerge','adult','collapse','rise','shuffle'];
function create(chosen=[0,2],difficulty=0,rng=Math.random){
 if(!Array.isArray(chosen)||chosen.length<2||chosen.length>5||new Set(chosen).size!==chosen.length||chosen.some(x=>!Number.isInteger(x)||!roles[x])||![0,1,2,3].includes(difficulty))throw Error('Configuració incorrecta');
 const slots=[];for(let y=0;y<5;y++)for(let x=0;x<5;x++)if(x||y)slots.push(pos(x,y));
 const fixed={0:pos(4,4),1:pos(2,2),5:pos(2,1),6:pos(3,2),7:pos(2,3),8:pos(1,2),9:pos(1,1)};
 const rest=shuffle(slots.filter(x=>!Object.values(fixed).includes(x)),rng);
 const s={tiles:catalog.map(([type,name],id)=>({id,type,name,pos:fixed[id]??rest.shift(),open:id===0,lit:false,nest:features.nest.includes(id),tunnel:features.tunnel.includes(id),reward:features.gear.includes(id)?(id===16?2:1):0,eggs:0,young:0,adults:0,web:0,gone:false})),players:chosen.map(role=>({role,tile:0,hp:role===5?4:3,max:role===5?4:3,gear:[],shield:0})),turn:0,round:1,actions:4,threat:difficulty,status:'playing',reason:'',seq:0,log:[],deck:shuffle(deckCards,rng),discard:[],rng,flown:false,gearDeck:shuffle(gearCards,rng),webs:{},peek:{},rescue:[],pendingThreat:0};
 for(let k=0;k<8+difficulty*4;k++){const moves=s.tiles.flatMap(t=>slideTargets(s,t.id).filter(p=>{const old=t.pos;t.pos=p;const ok=connected(s);t.pos=old;return ok}).map(p=>[t.id,p]));if(moves.length){const [id,p]=moves[Math.floor(rng()*moves.length)];tile(s,id).pos=p}}
 const initial=shuffle(s.tiles.filter(t=>t.id!==0),rng);for(let i=0;i<3;i++){initial[i].eggs++;initial[3+i].young++;initial[6+i].adults++}
 note(s,'Exploreu la selva i reuniu els quatre cristalls il·luminats.','start');return s;
}
function ready(s){return s.status==='playing'&&!s.rescue.length}
function spend(s){if(!ready(s)||s.actions<=0)return false;s.actions--;return true}
function nearby(s,t){const h=tile(s,current(s).tile);return !!h&&!!t&&adj(h.pos,t.pos)&&!blocked(s,h,t)}
function accessible(s,t,type){const p=current(s);return !!t&&t.open&&t.type===type&&(p.tile===t.id||p.role===2&&nearby(s,t))}
function hasMachine(s,k){return s.tiles.some(t=>!t.gone&&accessible(s,t,k))}
function hasConfig(s){return hasMachine(s,'config')}
function power(s,id){const t=tile(s,id);return !!t&&t.type==='portal'&&t.open&&neighbors(t.pos).filter(p=>{const q=at(s,p);return q?.type==='crystal'&&q.open&&q.lit}).length===4}
function canEscape(s,id){const t=tile(s,id);return ready(s)&&s.actions>0&&power(s,id)&&!t.eggs&&!t.young&&!t.adults&&s.players.every(p=>p.tile===id)}
function lose(s,msg){s.status='lost';s.reason=msg;s.rescue=[];s.pendingThreat=0;note(s,msg,'loss')}
function check(s){if(s.status!=='playing')return;const total=k=>s.tiles.filter(t=>!t.gone).reduce((a,t)=>a+t[k],0);if(s.players.some(p=>p.hp<=0))return lose(s,'Un explorador ha esgotat la resistència.');if(s.threat>=8)return lose(s,'La selva ha superat el nivell màxim d’amenaça.');if(total('eggs')>20||total('young')>15||total('adults')>12||Object.values(s.webs).reduce((a,n)=>a+n,0)>24)return lose(s,'La colònia ha desbordat l’expedició.');if(s.tiles.filter(t=>!t.gone&&t.type==='crystal').length<4||!s.tiles.some(t=>!t.gone&&t.type==='portal'))return lose(s,'Ja no es pot alimentar cap portal.')}
function zap(s){for(const t of s.tiles)if(!t.gone&&t.open&&t.type==='electrifier'&&(t.young||t.adults)){const count=t.young+t.adults;t.young=t.adults=0;note(s,'L’electrificador ha neutralitzat '+count+' criatures.','good',{event:'zap',count,tiles:[t.id]})}}
function clean(t){return !t.eggs&&!t.young&&!t.adults&&!t.web}
function directMoves(s,t,role){const out=s.tiles.filter(q=>!q.gone&&adj(t.pos,q.pos)&&!blocked(s,t,q));if(t.open&&t.tunnel)out.push(...s.tiles.filter(q=>!q.gone&&q.id!==t.id&&q.open&&q.tunnel));if(role===4)for(const q of s.tiles){if(q.gone||!adj(t.pos,q.pos,true)||adj(t.pos,q.pos))continue;if(out.some(mid=>adj(mid.pos,q.pos)&&!blocked(s,mid,q)))out.push(q)}return [...new Set(out)]}
function pushTargets(s,id){const t=tile(s,id);return t?s.tiles.filter(q=>!q.gone&&q.id!==id&&(adj(t.pos,q.pos)||t.open&&t.tunnel&&q.open&&q.tunnel)).map(q=>q.id):[]}
function targets(s,action){if(!ready(s)||s.actions<=0)return [];const p=current(s),h=tile(s,p.tile);if(!h)return [];
 if(action==='move'){const first=directMoves(s,h,p.role);return [...new Set((p.role===0?[...first,...first.flatMap(t=>directMoves(s,t,p.role))]:first).filter(t=>t.id!==h.id).map(t=>t.id))]}
 if(action==='explore')return !h.open&&clean(h)?[h.id]:[];
 if(action==='activate')return [];
 if(action==='slide')return hasConfig(s)?s.tiles.filter(t=>!t.gone&&slideTargets(s,t.id).length).map(t=>t.id):[];
 if(action==='push')return hasMachine(s,'compeller')?s.tiles.filter(t=>!t.gone&&(t.young||t.adults)&&pushTargets(s,t.id).length).map(t=>t.id):[];
 if(action==='destroy')return hasMachine(s,'destruct')?s.tiles.filter(t=>!t.gone&&!s.players.some(q=>q.tile===t.id)).map(t=>t.id):[];
 if(action==='fly')return p.role===1&&!s.flown?s.tiles.filter(t=>!t.gone&&t.open&&t.id!==p.tile).map(t=>t.id):[];
 return [];
}
function removeTile(s,t){clearWeb(s,t.id);t.gone=true;t.eggs=t.young=t.adults=0;syncWeb(s)}
function act(s,action,id,extra){
 if(!ready(s)||s.actions<=0)return false;const p=current(s),h=tile(s,p.tile),t=tile(s,id);
 if(['move','explore','fly','slide','push','destroy'].includes(action)&&!targets(s,action).includes(id))return false;
 if(action==='move'||action==='fly'){spend(s);p.tile=id;if(action==='fly')s.flown=true;note(s,roles[p.role].name+' arriba a '+(t.open?t.name:'una zona desconeguda')+'.')}
 else if(action==='explore'){spend(s);t.open=true;t.lit=t.type==='crystal';delete s.peek[t.id];note(s,'Descoberta: '+t.name+'.','explore');for(let i=0;i<t.reward&&s.gearDeck.length;i++){const c=s.gearDeck.pop();p.gear.push(c);note(s,'Equipament trobat: '+c+'.','draw')}zap(s)}
 else if(action==='slide'){if(!slideTargets(s,id).includes(extra))return false;spend(s);clearWeb(s,id);t.pos=extra;note(s,'El configurador ha desplaçat una localització.','slide')}
 else if(action==='push'){if(!pushTargets(s,id).includes(extra))return false;const q=tile(s,extra);spend(s);const count=t.young+t.adults;q.young+=t.young;q.adults+=t.adults;t.young=t.adults=0;note(s,'L’impulsor ha traslladat '+count+' criatures.','good',{event:'move',count,tiles:[t.id,q.id]});zap(s)}
 else if(action==='destroy'){spend(s);removeTile(s,t);note(s,'Localització eliminada pel desintegrador.','danger',{event:'collapse',tiles:[id]})}
 else if(action==='clear'){if(!['web','eggs','young','adults','aliens'].includes(extra))return false;if(extra==='aliens'){if(p.role!==3||!h.young&&!h.adults)return false;spend(s);h.young=h.adults=0}else if(extra==='web'){const es=webEdges(s,h.id);const e=es.find(e=>e.id===id)??(id==null?es[0]:null);if(!e)return false;spend(s);s.webs[edge(h.id,e.id)]--;syncWeb(s)}else{if(!h[extra])return false;spend(s);h[extra]--}note(s,'Obstacle retirat.','good')}
 else if(action==='heal'){const q=s.players[id];if(p.role!==5||!q||q.tile!==p.tile||q.hp>=q.max)return false;spend(s);q.hp=q.max;note(s,'La guardiana ha recuperat la resistència.','good')}
 else if(action==='escape'){if(!canEscape(s,p.tile))return false;spend(s);s.status='won';s.reason='El portal està alimentat i tota l’expedició ha escapat!';note(s,s.reason,'win')}
 else return false;check(s);return true;
}
function gearTargets(s,owner,index){if(!ready(s))return [];const p=s.players[owner],c=p?.gear[index];if(!c)return [];const live=s.tiles.filter(t=>!t.gone);if(c==='Tallador')return live.filter(t=>t.web).map(t=>t.id);if(c==='Repel·lent')return live.filter(t=>t.eggs||t.young||t.adults).map(t=>t.id);if(c==='Propulsor')return live.filter(t=>t.id!==p.tile).map(t=>t.id);if(c==='Escàner')return live.filter(t=>!t.open&&!s.peek[t.id]).map(t=>t.id);if(c==='Farmaciola')return s.players.map((q,i)=>q.tile===p.tile&&q.hp<q.max?i:-1).filter(i=>i>=0);return []}
function use(s,index,target,owner=s.turn,companion=null){if(!ready(s)||!Number.isInteger(index))return false;const p=s.players[owner],c=p?.gear[index];if(!c)return false;
 if(c==='Bateria'){if(owner!==s.turn)return false;s.actions+=2}
 else if(c==='Escut'){if(p.shield)return false;p.shield=1}
 else{if(!gearTargets(s,owner,index).includes(target))return false;const t=tile(s,target);if(c==='Farmaciola')s.players[target].hp=s.players[target].max;else if(c==='Tallador')clearWeb(s,target);else if(c==='Repel·lent')t.eggs=t.young=t.adults=0;else if(c==='Escàner')s.peek[target]=t.name;else if(c==='Propulsor'){const q=s.players[companion];if(companion!=null&&(!q||q===p||q.tile!==p.tile))return false;if(q&&companion!=null)q.tile=target;p.tile=target}}
 p.gear.splice(index,1);note(s,'Equipament utilitzat: '+c+'.','good');return true;
}
function share(s,owner,index,recipient){const p=s.players[owner],q=s.players[recipient];if(!ready(s)||!p||!q||p===q||p.tile!==q.tile||!p.gear[index])return false;q.gear.push(p.gear.splice(index,1)[0]);note(s,'Equipament compartit.','good');return true}
function drawThreat(s,forced=null){if(!ready(s))return;const live=s.tiles.filter(t=>!t.gone);if(!s.deck.length){s.deck=shuffle(s.discard,s.rng);s.discard=[]}
 const card=forced||s.deck.pop();if(!card)return;if(!forced)s.discard.push(card);
 const direction=['nord','est','sud','oest'];const announce=(event,count,tiles,msg)=>note(s,count?msg:'Aquesta amenaça no ha afectat cap criatura ni casella.','threat',{event,count,tiles:[...new Set(tiles)]});
 if(card==='spawn'){let n=0,ids=[];for(const t of live)if(t.adults){t.eggs+=t.adults;n+=t.adults;ids.push(t.id)}announce('eggs',n,ids,n===1?'Un adult ha posat un ou.':n+' ous nous posats pels adults.')}
 else if(card==='egg'){let n=0,ids=[];for(const t of live)if(t.open&&t.nest){t.eggs++;n++;ids.push(t.id)}announce('eggs',n,ids,n===1?'Ha aparegut un ou en un niu descobert.':n+' ous nous als nius descoberts.')}
 else if(card==='emerge'){let n=0,ids=[];for(const t of live)if(t.open&&t.tunnel){t.young++;n++;ids.push(t.id)}announce('young',n,ids,n===1?'Ha sortit una cria d’un túnel.':n+' cries han sortit dels túnels.')}
 else if(card==='adult'){let n=0,ids=[];for(const t of live)if(t.open&&t.type==='portal'){t.adults++;n++;ids.push(t.id)}announce('adults',n,ids,n===1?'Ha aparegut un adult en un portal.':n+' adults han aparegut als portals.')}
 else if(card==='hatch'){let n=0,ids=[];for(const t of live){if(t.eggs){n+=t.eggs;ids.push(t.id)}t.young+=t.eggs;t.eggs=0}announce('hatch',n,ids,n===1?'Un ou s’ha obert i n’ha sortit una cria.':n+' ous s’han convertit en cries.')}
 else if(card==='grow'){let n=0,ids=[];for(const t of live){if(t.young){n+=t.young;ids.push(t.id)}t.adults+=t.young;t.young=0}announce('grow',n,ids,n===1?'Una cria ha evolucionat a adult.':n+' cries han evolucionat a adults.')}
 else if(/^web[0-3]$/.test(card)){const dir=+card.at(-1),[dx,dy]=D[dir];let n=0,ids=[];for(const t of live){const q=at(s,pos(t.pos%W+dx,Math.floor(t.pos/W)+dy));if(q&&t.adults){const k=edge(t.id,q.id);s.webs[k]=(s.webs[k]||0)+t.adults;n+=t.adults;ids.push(t.id,q.id)}}syncWeb(s);announce('web',n,ids,(n===1?'Una teranyina nova':n+' teranyines noves')+' cap al '+direction[dir]+'.')}
 else if(/^move[0-3]$/.test(card)){const dir=+card.at(-1),[dx,dy]=D[dir],moves=[];for(const t of live){const q=at(s,pos(t.pos%W+dx,Math.floor(t.pos/W)+dy));if(q&&(t.young||t.adults))moves.push([t,q,t.young,t.adults])}let n=0,ids=[];for(const [t,q,y,a] of moves){t.young-=y;t.adults-=a;q.young+=y;q.adults+=a;n+=y+a;ids.push(t.id,q.id)}announce('move',n,ids,(n===1?'Una criatura s’ha desplaçat':n+' criatures s’han desplaçat')+' cap al '+direction[dir]+'.');zap(s);for(const p of s.players){let n=tile(s,p.tile).adults;if(n&&p.shield){p.shield=0;n--}if(n){p.hp=Math.max(0,p.hp-n);note(s,roles[p.role].name+' perd '+n+' de resistència.','danger',{event:'damage',count:n,tiles:[p.tile]})}}}
 else if(card==='rise'||card==='shuffle'){s.threat++;if(card==='shuffle'){s.deck=[...shuffle(s.discard,s.rng),...s.deck];s.discard=[]}note(s,'Augmenta l’amenaça de la selva.','threat',{event:'rise'})}
 else if(card==='collapse'){const t=live.filter(t=>t.open).sort((a,b)=>a.id-b.id)[0];if(t){const exits=neighbors(t.pos).map(p=>at(s,p)).filter(Boolean).map(q=>q.id);const occupants=s.players.map((p,i)=>p.tile===t.id?i:-1).filter(i=>i>=0);removeTile(s,t);for(const i of occupants)s.rescue.push({player:i,exits});note(s,t.name+' ha col·lapsat.','danger',{event:'collapse',tiles:[t.id]});for(const r of s.rescue)if(!r.exits.length&&!s.players[r.player].gear.includes('Propulsor'))return lose(s,'Un explorador ha quedat aïllat sense propulsor.')}else note(s,'No hi ha cap localització revelada per col·lapsar.','threat',{event:'collapse',count:0,tiles:[]})}zap(s);check(s);
}
function advance(s){if(s.status!=='playing'||s.rescue.length)return;while(s.pendingThreat>0&&ready(s)){s.pendingThreat--;drawThreat(s)}if(ready(s)){s.turn=(s.turn+1)%s.players.length;if(!s.turn)s.round++;s.actions=4;s.flown=false;note(s,'Torn de '+roles[current(s).role].name+'.','turn')}}
function rescueTargets(s){const r=s.rescue[0];return !r?[]:r.exits.length?r.exits:s.tiles.filter(t=>!t.gone).map(t=>t.id)}
function rescue(s,id){const r=s.rescue[0];if(s.status!=='playing'||!r||!rescueTargets(s).includes(id))return false;const p=s.players[r.player];if(!r.exits.length){const i=p.gear.indexOf('Propulsor');if(i<0)return false;p.gear.splice(i,1)}p.tile=id;s.rescue.shift();note(s,'Explorador evacuat.','good',{event:'rescue',tiles:[id]});advance(s);return true}
function threatCount(s){return Math.min(5,1+Math.floor(s.threat/2)+(s.players.length===2?0:1))}
function end(s){if(!ready(s))return false;s.actions=0;s.pendingThreat=threatCount(s);advance(s);return true}
root.Jungle={W,N,types,roles,catalog,equipment,gearCards,create,at,tile,current,adj,neighbors,connected,slideTargets,pushTargets,targets,power,canEscape,hasConfig,hasMachine,webEdges,act,use,share,gearTargets,end,drawThreat,rescueTargets,rescue,threatCount};
})(globalThis);
