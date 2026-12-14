/* Independent cooperative island game. Original interface and map names. */
(function(root){
'use strict';
const treasures=['Terra','Aire','Foc','Aigua'];
const roles=[
 {name:'Exploradora',power:'Pot caminar i reforçar en diagonal.',color:'#efb46c',start:1},
 {name:'Enginyer',power:'Pot reforçar dues zones per acció.',color:'#e18181',start:2},
 {name:'Pilot',power:'Un vol per torn, per una acció, a qualsevol zona emergida.',color:'#8bc9ef',start:0},
 {name:'Missatgera',power:'Pot donar cartes des de qualsevol lloc.',color:'#f0d47a',start:3},
 {name:'Bussejador',power:'Pot travessar zones inundades o enfonsades.',color:'#a7d7a4',start:4},
 {name:'Navegant',power:'Pot moure un company fins a dues caselles.',color:'#c7a6eb',start:5}
];
const names=['Embarcador','Mirador del vent','Torre de pedra','Bosc dels ecos','Cova blava','Santuari lunar','Temple de les arrels','Jardí de roca','Obelisc dels núvols','Pont del cel','Cràter rogent','Forn antic','Font de corall','Palau de la marea','Badia dels ocells','Observatori','Cascada verda','Dunes daurades','Arxiu perdut','Riu de boira','Porta del sol','Torre del far','Penya-segat','Plaça dels secrets'];
const coords=[];for(let y=0;y<6;y++)for(let x=0;x<6;x++)if((y===0||y===5)?x>=2&&x<=3:(y===1||y===4)?x>=1&&x<=4:true)coords.push([x,y]);
// Classic island shape: rows 2,4,6,6,4,2 = 24.
function shuffle(a,rng){a=[...a];for(let i=a.length-1;i>0;i--){let j=Math.floor(rng()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function create(count=2,difficulty=0,rng=Math.random,chosen=null){
 if(![2,3,4].includes(count)||!Number.isInteger(difficulty)||difficulty<0||difficulty>3)throw Error('Configuració incorrecta');
 const ids=shuffle(names.map((_,i)=>i),rng),tiles=ids.map((id,i)=>({id,name:names[id],x:coords[i][0],y:coords[i][1],state:0,treasure:id>=6&&id<=13?treasures[Math.floor((id-6)/2)]:null}));
 if(chosen!==null&&(!Array.isArray(chosen)||chosen.length!==count||new Set(chosen).size!==count||chosen.some(x=>!Number.isInteger(x)||x<0||x>=roles.length)))throw Error('Exploradors no vàlids');
 const playerRoles=chosen===null?shuffle(roles.map((_,i)=>i),rng).slice(0,count):[...chosen];
 const s={tiles,players:playerRoles.map(role=>({role,pos:roles[role].start,hand:[]})),turn:0,round:1,actions:3,water:[0,1,2,3][difficulty],found:[],flood:shuffle(ids,rng),floodDiscard:[],deck:[],discard:[],phase:'actions',status:'playing',reason:'',rescue:[],log:[],eventSeq:0,flown:false,engineerBonus:false,navBonus:false,rng};
 let cards=shuffle([...treasures.flatMap(t=>Array(5).fill(t)),...Array(3).fill('Helicòpter'),...Array(2).fill('Sacs')],rng);
 for(const p of s.players)p.hand=cards.splice(0,2);
 s.deck=shuffle([...cards,...Array(3).fill('Puja l’aigua')],rng);
 for(let i=0;i<6;i++)floodOne(s);
 note(s,'L’expedició comença. Recupereu els quatre tresors i torneu a l’embarcador.');
 return s;
}
const tile=(s,id)=>s.tiles.find(t=>t.id===id);
const player=s=>s.players[s.turn];
const adjacent=(a,b,diagonal=false)=>a&&b&&a.id!==b.id&&(diagonal?Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y))===1:Math.abs(a.x-b.x)+Math.abs(a.y-b.y)===1);
const neighbors=(s,id,diag=false)=>s.tiles.filter(t=>adjacent(tile(s,id),t,diag));
const floodCount=s=>[2,2,3,3,3,4,4,5,5][s.water]||5;
function note(s,m){s.eventSeq=(s.eventSeq||0)+1;s.log.unshift(m);s.log=s.log.slice(0,35)}
function lose(s,msg){s.status='lost';s.reason=msg;note(s,msg)}
function check(s){
 if(s.status!=='playing')return;
 if(s.water>=9)return lose(s,'El nivell de l’aigua ha arribat al màxim.');
 if(tile(s,0).state===2)return lose(s,'L’embarcador ha desaparegut.');
 for(const t of treasures)if(!s.found.includes(t)&&s.tiles.filter(a=>a.treasure===t).every(a=>a.state===2))return lose(s,'Ja no es pot recuperar el tresor de '+t.toLowerCase()+'.');
 for(const i of s.rescue)if(!rescueTargets(s,i).length)return lose(s,'Un membre de l’equip ha quedat aïllat.');
}
function floodOne(s){
 if(!s.flood.length){s.flood=shuffle(s.floodDiscard,s.rng);s.floodDiscard=[]}
 if(!s.flood.length)return;
 const id=s.flood.shift(),t=tile(s,id);
 if(t.state===0){t.state=1;s.floodDiscard.push(id);note(s,t.name+' s’inunda.')}
 else if(t.state===1){t.state=2;note(s,t.name+' desapareix sota l’aigua.');s.players.forEach((p,i)=>{if(p.pos===id&&!s.rescue.includes(i))s.rescue.push(i)})}
 check(s);
}
function reachable(s,p,steps=1){
 const seen=new Set([p.pos]),queue=[[p.pos,0]],out=[];
 while(queue.length){const [id,d]=queue.shift();if(d>=steps)continue;for(const t of neighbors(s,id,p.role===0)){if(seen.has(t.id)||t.state===2)continue;seen.add(t.id);out.push(t.id);queue.push([t.id,d+1])}}
 return out;
}
function diverTargets(s,p){
 const seen=new Set([p.pos]),queue=[p.pos],out=new Set();
 while(queue.length){for(const t of neighbors(s,queue.shift())){if(seen.has(t.id))continue;seen.add(t.id);if(t.state<2)out.add(t.id);if(t.state>0)queue.push(t.id)}}
 return [...out];
}
function moveTargets(s,p=player(s)){return p.role===4?diverTargets(s,p):reachable(s,p)}
function rescueTargets(s,i){const p=s.players[i];return p.role===2?s.tiles.filter(t=>t.state<2).map(t=>t.id):moveTargets(s,p)}
const ready=s=>s.status==='playing'&&s.phase==='actions'&&!s.rescue.length&&!s.players.some(p=>p.hand.length>5);
function spend(s){if(s.actions<=0)return false;s.actions--;s.engineerBonus=false;return true}
function act(s,kind,id,extra){
 if(!ready(s))return false;
 const p=player(s),t=tile(s,id);
 if(kind==='move'){if(!s.actions||!moveTargets(s).includes(id))return false;spend(s);p.pos=id;note(s,roles[p.role].name+' arriba a '+t.name);}
 else if(kind==='fly'){if(p.role!==2||s.flown||!s.actions||!t||t.state===2||id===p.pos)return false;spend(s);s.flown=true;p.pos=id;note(s,'El pilot vola a '+t.name+'.')}
 else if(kind==='shore'){if(!t||t.state!==1||!(p.pos===id||adjacent(tile(s,p.pos),t,p.role===0))||(!s.actions&&!s.engineerBonus))return false;
  if(s.engineerBonus)s.engineerBonus=false;else{spend(s);s.engineerBonus=p.role===1}t.state=0;note(s,t.name+' torna a estar estable.')}
 else if(kind==='give'){const q=s.players[id],c=extra;if(!q||q===p||!treasures.includes(c)||!p.hand.includes(c)||!s.actions||(p.role!==3&&p.pos!==q.pos))return false;spend(s);p.hand.splice(p.hand.indexOf(c),1);q.hand.push(c);note(s,'Carta de '+c+' compartida.')}
 else if(kind==='collect'){const c=tile(s,p.pos).treasure;if(!c||s.found.includes(c)||!s.actions||p.hand.filter(x=>x===c).length<4)return false;spend(s);for(let i=0;i<4;i++){p.hand.splice(p.hand.indexOf(c),1);s.discard.push(c)}s.found.push(c);note(s,'Tresor recuperat: '+c+'!')}
 else if(kind==='navigate'){const q=s.players[extra];if(p.role!==5||!q||q===p||!s.actions||!reachable(s,q,2).includes(id))return false;spend(s);q.pos=id;note(s,'La navegant guia un company.')}
 else return false;
 check(s);return true;
}
function special(s,owner,card,id){
 if(s.status!=='playing'||s.rescue.length)return false;
 const p=s.players[owner],t=tile(s,id);if(!p||!p.hand.includes(card))return false;
 if(card==='Sacs'){if(!t||t.state!==1)return false;t.state=0;note(s,'Sacs de sorra a '+t.name+'.')}
 else if(card==='Helicòpter'){if(!t||t.state===2||id===p.pos)return false;let from=p.pos;for(const q of s.players)if(q.pos===from)q.pos=id;note(s,'Trasllat en helicòpter a '+t.name+'.')}
 else return false;
 p.hand.splice(p.hand.indexOf(card),1);s.discard.push(card);return true;
}
function escape(s){if(!ready(s)||s.found.length!==4||!s.players.every(p=>p.pos===0))return false;const p=s.players.find(p=>p.hand.includes('Helicòpter'));if(!p)return false;p.hand.splice(p.hand.indexOf('Helicòpter'),1);s.status='won';s.reason='Tots quatre tresors i tota l’expedició són fora de perill!';note(s,s.reason);return true}
function discard(s,i,index){const p=s.players[i];if(!p||p.hand.length<=5||index<0||index>=p.hand.length)return false;s.discard.push(p.hand.splice(index,1)[0]);return true}
function rescue(s,i,id){if(s.rescue[0]!==i||!rescueTargets(s,i).includes(id))return false;s.players[i].pos=id;s.rescue.shift();note(s,roles[s.players[i].role].name+' arriba a una zona segura.');check(s);return true}
function draw(s){if(!s.deck.length){s.deck=shuffle(s.discard,s.rng);s.discard=[]}const c=s.deck.shift();if(!c)return;
 if(c==='Puja l’aigua'){s.water++;s.discard.push(c);s.flood=[...shuffle(s.floodDiscard,s.rng),...s.flood];s.floodDiscard=[];note(s,'El nivell de l’aigua puja!');check(s)}else{player(s).hand.push(c);note(s,roles[player(s).role].name+' rep una carta de '+c+'.')}}
function end(s){if(!ready(s))return false;s.engineerBonus=false;draw(s);if(s.status==='playing')draw(s);s.phase='flood';s.pendingFlood=floodCount(s);advance(s);return true}
function advance(s){if(s.status!=='playing'||s.phase!=='flood'||s.rescue.length||s.players.some(p=>p.hand.length>5))return;
 while(s.pendingFlood>0&&s.status==='playing'&&!s.rescue.length){s.pendingFlood--;floodOne(s)}
 if(s.pendingFlood===0&&!s.rescue.length&&s.status==='playing'){s.turn=(s.turn+1)%s.players.length;if(s.turn===0)s.round++;s.actions=3;s.flown=false;s.phase='actions';note(s,'Torn de '+roles[player(s).role].name+'.')}
}
root.Island={create,treasures,roles,tile,player,neighbors,floodCount,moveTargets,rescueTargets,reachable,ready,act,special,escape,discard,rescue,end,advance};
})(typeof globalThis!=='undefined'?globalThis:this);