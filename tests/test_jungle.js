/* Regression tests for local expedition, equipment, machines, threats and UI. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const base=path.join(__dirname,'../web/selva-prohibida');
require(path.join(base,'engine.js'));require(path.join(base,'art.js'));
const J=globalThis.Jungle,A=globalThis.JungleArt;
let seed=17;const r=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
let turns=0,slides=0,rescues=0;
function fixture(roles=[2,3]){const s=J.create(roles,0,r);s.tiles.forEach(t=>{t.open=true;t.lit=t.type==='crystal';t.eggs=t.young=t.adults=0});return s}
function place(s,id,p){const t=J.tile(s,id),q=J.at(s,p),old=t.pos;if(q&&q!==t)q.pos=old;t.pos=p}
for(let i=0;i<100;i++){
 const s=J.create([0,2,3,5,4].slice(0,2+i%4),i%4,r);
 assert.equal(s.tiles.length,24);assert.equal(new Set(s.tiles.map(t=>t.pos)).size,24);assert.ok(J.connected(s));assert.equal(s.players.length,2+i%4);assert.equal(s.actions,4);assert.equal(s.gearDeck.length,13);
 for(let j=0;j<20&&s.status==='playing';j++){
  let a=J.targets(s,'explore');if(a.length)assert.ok(J.act(s,'explore',a[0]));
  a=J.targets(s,'move');if(a.length&&s.actions)assert.ok(J.act(s,'move',a[0]));
  a=J.targets(s,'slide');if(a.length&&s.actions){assert.ok(J.act(s,'slide',a[0],J.slideTargets(s,a[0])[0]));slides++}
  assert.ok(J.end(s));while(s.rescue.length&&s.status==='playing'){assert.ok(J.rescue(s,J.rescueTargets(s)[0]));rescues++}
  assert.equal(new Set(s.tiles.filter(t=>!t.gone).map(t=>t.pos)).size,s.tiles.filter(t=>!t.gone).length);if(s.status==='playing')assert.ok(s.players.every(p=>J.tile(s,p.tile)));turns++;
 }
}
assert.throws(()=>J.create([0,0]));assert.throws(()=>J.create([0,9]));
// Victory requires exactly four illuminated neighbours and all teammates.
const s=fixture();place(s,1,14);const p=J.tile(s,1),adj=J.neighbors(p.pos);assert.equal(adj.length,4);
const cs=s.tiles.filter(t=>t.type==='crystal');
for(let i=0;i<4;i++)place(s,cs[i].id,adj[i]);
assert.ok(J.power(s,1));assert.equal(J.canEscape(s,1),false);s.players.forEach(p=>p.tile=1);
p.eggs=1;assert.equal(J.canEscape(s,1),false);p.eggs=0;assert.ok(J.act(s,'escape'));assert.equal(s.status,'won');
// Exploration rewards, no duplicate, crystal lights by exploration.
let q=fixture();q.players[0].tile=9;J.tile(q,9).open=false;J.tile(q,9).eggs=1;
assert.equal(J.act(q,'explore',9),false);assert.ok(J.act(q,'clear',null,'eggs'));assert.ok(J.act(q,'explore',9));assert.equal(q.players[0].gear.length,1);assert.equal(q.gearDeck.length,12);assert.equal(J.act(q,'explore',9),false);
q=fixture();q.players[0].tile=16;J.tile(q,16).open=false;assert.ok(J.act(q,'explore',16));assert.equal(q.players[0].gear.length,2);
q=fixture();q.players[0].tile=5;J.tile(q,5).open=false;J.tile(q,5).lit=false;assert.ok(J.act(q,'explore',5));assert.ok(J.tile(q,5).lit);
// Compeller moves adult and young but not eggs or players; electrifier removes arrivals.
q=fixture();q.players[0].tile=13;place(q,13,7);place(q,3,14);place(q,19,15);J.tile(q,3).eggs=2;J.tile(q,3).young=3;J.tile(q,3).adults=2;q.players[1].tile=3;
assert.ok(J.targets(q,'push').includes(3));assert.ok(J.act(q,'push',3,19));assert.equal(J.tile(q,3).eggs,2);assert.equal(q.players[1].tile,3);assert.equal(J.tile(q,19).young+J.tile(q,19).adults,0);
q=fixture();q.players[0].tile=17;q.players[1].tile=18;assert.equal(J.act(q,'destroy',18),false);assert.ok(J.act(q,'destroy',20));assert.equal(J.tile(q,20),undefined);assert.ok(J.act(q,'destroy',5));assert.equal(q.status,'lost');
// A slide can move multiple empty spaces, removes webs, carries its occupants.
q=fixture();q.players[0].tile=9;const movable=q.tiles.find(t=>J.slideTargets(q,t.id).length),destination=J.slideTargets(q,movable.id)[0];q.players[1].tile=movable.id;assert.ok(J.act(q,'slide',movable.id,destination));assert.equal(movable.pos,destination);assert.equal(q.players[1].tile,movable.id);
// Threat lifecycle, directional web, rescue and the threat meter.
q=fixture();const t=J.tile(q,9);t.eggs=3;J.drawThreat(q,'hatch');assert.equal(t.young,3);J.drawThreat(q,'grow');assert.equal(t.adults,3);J.drawThreat(q,'spawn');assert.equal(t.eggs,3);
q=fixture();place(q,0,14);place(q,4,15);q.players[0].tile=0;J.tile(q,0).adults=2;J.drawThreat(q,'web1');assert.equal(J.webEdges(q,0).find(e=>e.id===4).n,2);assert.ok(!J.targets(q,'move').includes(4));assert.ok(J.act(q,'clear',4,'web'));assert.ok(J.act(q,'clear',4,'web'));assert.ok(J.targets(q,'move').includes(4));
q=fixture();q.players.forEach(p=>p.tile=0);q.deck=['collapse'];q.discard=[];assert.ok(J.end(q));assert.equal(q.rescue.length,2);while(q.rescue.length)assert.ok(J.rescue(q,J.rescueTargets(q)[0]));assert.equal(q.turn,1);assert.equal(q.actions,4);
q=fixture();q.threat=7;J.drawThreat(q,'rise');assert.equal(q.status,'lost');
// Every equipment effect, sharing and no action cost.
q=fixture();q.players[0].gear=['Farmaciola','Tallador','Repel·lent','Bateria','Propulsor','Escut','Escàner'];q.players[1].hp=1;assert.ok(J.use(q,0,1));assert.equal(q.players[1].hp,q.players[1].max);assert.equal(q.actions,4);
place(q,0,14);place(q,4,15);J.tile(q,0).adults=1;J.drawThreat(q,'web1');assert.ok(J.use(q,0,0));assert.equal(J.tile(q,0).web,0);
J.tile(q,3).eggs=1;J.tile(q,3).young=1;J.tile(q,3).adults=1;assert.ok(J.use(q,0,3));assert.equal(J.tile(q,3).eggs+J.tile(q,3).young+J.tile(q,3).adults,0);
assert.ok(J.use(q,0));assert.equal(q.actions,6);assert.ok(J.use(q,0,3,0,1));assert.equal(q.players[0].tile,3);assert.equal(q.players[1].tile,3);assert.ok(J.use(q,0));assert.equal(q.players[0].shield,1);J.tile(q,8).open=false;assert.ok(J.use(q,0,8));assert.equal(q.peek[8],J.tile(q,8).name);assert.equal(J.tile(q,8).open,false);assert.equal(q.players[0].gear.length,0);
q.players[0].gear=['Bateria'];assert.ok(J.share(q,0,0,1));assert.equal(q.players[1].gear[0],'Bateria');assert.equal(q.actions,6);

let ev=fixture();ev.tiles.forEach(t=>{t.eggs=t.young=t.adults=0});let e=J.tile(ev,9);e.eggs=2;J.drawThreat(ev,'hatch');assert.equal(ev.log[0].event,'hatch');assert.equal(ev.log[0].count,2);assert.equal(ev.log[0].tiles[0],9);
J.drawThreat(ev,'grow');assert.equal(ev.log[0].event,'grow');assert.equal(ev.log[0].count,2);
J.drawThreat(ev,'spawn');assert.equal(ev.log[0].event,'eggs');assert.equal(ev.log[0].count,2);
J.drawThreat(ev,'grow');assert.equal(ev.log[0].event,'grow');assert.equal(ev.log[0].count,0);
ev=fixture();place(ev,0,14);place(ev,4,15);J.tile(ev,0).young=2;J.drawThreat(ev,'move1');let moved=ev.log.find(x=>x.event==='move');assert.equal(moved.count,2);assert.ok(moved.tiles.includes(0)&&moved.tiles.includes(4));assert.ok(moved.msg.includes('est'));
ev=fixture();place(ev,0,14);place(ev,4,15);J.tile(ev,0).adults=2;J.drawThreat(ev,'web1');assert.equal(ev.log.find(x=>x.event==='web').count,2);
ev=fixture();J.drawThreat(ev,'emerge');assert.equal(ev.log.find(x=>x.event==='young').count,6);assert.ok(ev.log.some(x=>x.event==='zap'));
ev=fixture();J.drawThreat(ev,'adult');assert.equal(ev.log.find(x=>x.event==='adults').count,4);
ev=fixture();J.drawThreat(ev,'rise');assert.equal(ev.log[0].event,'rise');
const art=Array.from({length:24},(_,i)=>A.terrain(i));assert.equal(new Set(art).size,24);
assert.ok(art.every(x=>x.startsWith('<svg')&&x.endsWith('</svg>')&&!/NaN|undefined/.test(x)));
assert.equal(new Set(['eggs','young','adults'].map(k=>A.creature(k))).size,3);
const textureWindow={};new Function('window',fs.readFileSync(path.join(base,'creature-textures.js'),'utf8'))(textureWindow);
const textures=textureWindow.JungleCreatureTextures;
assert.equal(Object.keys(textures).length,3);for(const k of ['eggs','young','adults']){const b=Buffer.from(textures[k].split(',')[1],'base64');assert.equal(b.toString('ascii',0,4),'RIFF');assert.equal(b.toString('ascii',8,12),'WEBP');assert.equal(b.readUIntLE(24,3)+1,256);assert.equal(b.readUIntLE(27,3)+1,256);assert.ok(b[20]&16);}
// Load the new visual modules exactly as index.html does.
for(let i=0;i<4;i++)new Function('window',fs.readFileSync(path.join(base,'scenery-'+i+'.js'),'utf8'))(textureWindow);
new Function('window',fs.readFileSync(path.join(base,'painted-jungle.js'),'utf8'))(textureWindow);
const V=textureWindow.JungleVisual,scenery=textureWindow.JungleScenery;
assert.equal(Object.keys(scenery).length,16);
for(const [k,uri] of Object.entries(scenery)){const b=Buffer.from(uri.split(',')[1],'base64');assert.equal(b.toString('ascii',0,4),'RIFF');assert.equal(b.toString('ascii',8,12),'WEBP');assert.ok(b.readUIntLE(24,3)+1>=256,k);assert.ok(b.readUIntLE(27,3)+1>=256,k)}
for(let i=0;i<24;i++){const scene=V.scene(i,true);assert.ok(scene.src);if(i<=21)assert.ok(scene.overlay);for(let v=0;v<8;v++){const hidden=V.scene(i,false,v);assert.equal(hidden.overlay,'');assert.equal(hidden.src,V.scene(0,false,v).src)}}
for(const k of Object.keys(J.equipment))assert.ok(V.gear(k).startsWith('<svg'));
assert.ok(V.web().startsWith('<svg'));
const html=fs.readFileSync(path.join(base,'index.html'),'utf8'),js=html.match(/<script>\n([\s\S]*)<\/script><\/body>/)[1];new Function(js);
// Run UI against a small DOM stand-in, including button interactions.
class El{
 constructor(tag='div'){this.tag=tag;this.children=[];this.style={};this.dataset={};this.className='';this._text='';this._html='';this.value='0';this.hidden=false;this.disabled=false;this.classList={add:k=>{this.className+=' '+k}}}
 append(...nodes){for(const node of nodes){node.parent=this;this.children.push(node)}}
 replaceChildren(...nodes){this.children=[];this.append(...nodes)}
 setAttribute(){}scrollIntoView(){}getBoundingClientRect(){return {left:0,top:0,width:100,height:100}}animate(){}
 querySelectorAll(sel){const result=[];for(const c of this.children){if(sel==='[data-tile]'&&c.dataset.tile!==undefined)result.push(c);result.push(...c.querySelectorAll(sel))}return result}
 remove(){if(this.parent)this.parent.children=this.parent.children.filter(x=>x!==this)}
 set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text}
 set innerHTML(v){this._html=v;this.children=[]}get innerHTML(){return this._html}
}
const ids=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new El()]));
ids.count.value='2';ids.difficulty.value='0';
const document={getElementById:id=>ids[id],createElement:tag=>new El(tag),createTextNode:t=>{const e=new El();e.textContent=t;return e}};
const ui=new Function('Jungle','JungleArt','window','document','matchMedia','confirm','setTimeout','clearTimeout',js+'\nreturn {state:()=>s,select,perform,render};')(J,A,textureWindow,document,()=>({matches:false}),()=>true,()=>1,()=>{});
assert.equal(ids.roles.children.length,6);ids.roles.children[0].onclick();ids.roles.children[2].onclick();assert.equal(ids.start.disabled,false);ids.start.onclick();assert.equal(ids.eventOverlay.hidden,false);assert.equal(ids.gameMain.inert,true);assert.equal(ids.gameHeader.inert,true);const startActions=ui.state().actions,startTurn=ui.state().turn;ui.perform('end');assert.equal(ui.state().actions,startActions);assert.equal(ui.state().turn,startTurn);ids.ackEvent.onclick();assert.equal(ids.eventOverlay.hidden,true);assert.equal(ids.gameMain.inert,false);assert.equal(ids.gameHeader.inert,false);const ackAll=()=>{let n=0;while(!ids.eventOverlay.hidden){assert.ok(n++<40);ids.ackEvent.onclick()}};assert.equal(ui.state().players.length,2);assert.equal(ids.board.children.length,37);
assert.equal(ids.board.querySelectorAll('[data-tile]').length,24);assert.equal(ids.players.children.length,2);
const sceneNodes=ids.board.querySelectorAll('[data-tile]').map(cell=>cell.children.find(x=>x.className==='scene'));assert.equal(sceneNodes.length,24);assert.ok(sceneNodes.every(n=>n.children[0].src.startsWith('data:image/webp')));assert.ok(sceneNodes.some(n=>n.children.some(i=>i.className==='painted-device')));const playerTokens=ids.board.querySelectorAll('[data-tile]').flatMap(cell=>cell.children.filter(x=>x.className==='tokens').flatMap(x=>x.children));assert.equal(playerTokens.length,2);assert.ok(playerTokens.every(x=>x.innerHTML.includes('<svg')));ui.select('slide');assert.equal(ids.board.style.gridTemplateColumns,'repeat(6,minmax(0,1fr))');ui.select('move');const sprites=ids.board.querySelectorAll('[data-tile]').flatMap(cell=>cell.children.filter(x=>x.className==='creature-tokens').flatMap(x=>x.children));assert.equal(sprites.length,9);assert.ok(sprites.every(x=>x.children[0].tag==='img'&&x.children[0].src===textures[x.className.split(' ')[1]]&&x.children[1].tag==='b'));const initial=ui.state().tiles.find(t=>t.eggs);initial.young=2;initial.adults=3;ui.render();const mixed=ids.board.querySelectorAll('[data-tile]').find(x=>+x.dataset.tile===initial.id).children.find(x=>x.className==='creature-tokens');assert.equal(mixed.children.length,3);assert.equal(mixed.children[2].children[1].textContent,'3');initial.young=initial.adults=0;ui.render();
const target=J.targets(ui.state(),'move')[0];ui.select('move');ui.perform('move',target);assert.equal(ui.state().players[0].tile,target);assert.equal(ui.state().actions,3);
ui.select('explore');if(J.targets(ui.state(),'explore').length)ui.perform('explore',J.targets(ui.state(),'explore')[0]);
ackAll();assert.ok(ids.crystals.children.length===4);ui.state().deck=['egg'];ui.perform('end');assert.equal(ui.state().turn,1);ackAll();
assert.ok(ids.eventHistory.children.length>0);const evtState=ui.state();evtState.tiles.forEach(t=>{t.eggs=t.young=t.adults=0});J.tile(evtState,9).eggs=2;J.drawThreat(evtState,'hatch');J.drawThreat(evtState,'grow');ui.render();assert.equal(ids.eventHistory.children[0].children[1].children[0].textContent,'EVOLUCIÓ DE CRIES');assert.equal(ids.eventHistory.children[1].children[1].children[0].textContent,'ECLOSIÓ DELS OUS');assert.ok(ids.board.querySelectorAll('[data-tile]').find(x=>+x.dataset.tile===9).className.includes('event-pulse'));assert.equal(ids.eventOverlay.hidden,false);assert.equal(ids.toastZone.children.length,1);assert.equal(ids.toastZone.children[0].children[1].children[0].textContent,'ECLOSIÓ DELS OUS');const blockedTurn=evtState.turn,blockedActions=evtState.actions;ui.perform('end');assert.equal(evtState.turn,blockedTurn);assert.equal(evtState.actions,blockedActions);let prevented=false;ids.eventOverlay.onkeydown({key:'Escape',preventDefault(){prevented=true}});assert.ok(prevented);assert.equal(ids.eventOverlay.hidden,false);ids.ackEvent.onclick();assert.equal(ids.eventOverlay.hidden,false);assert.equal(ids.toastZone.children[0].children[1].children[0].textContent,'EVOLUCIÓ DE CRIES');ids.ackEvent.onclick();assert.equal(ids.eventOverlay.hidden,true);assert.equal(ids.gameMain.inert,false);ids.chatInput.value='<test>';ids.chatPlayer.value='1';ids.chatForm.onsubmit({preventDefault(){}});assert.equal(ids.chatbox.children.length,1);assert.equal(ids.chatbox.children[0].children[1].textContent,'<test>');
evtState.status='lost';evtState.reason='Test final';evtState.log.unshift({seq:++evtState.seq,type:'loss',msg:'Test final'});ui.render();assert.equal(ids.eventOverlay.hidden,false);assert.equal(ids.outcome.hidden,true);ids.ackEvent.onclick();assert.equal(ids.eventOverlay.hidden,true);assert.equal(ids.outcome.hidden,false);

// UI protocol tests: fake transport, real client event handling.
const onlineUI=new Function('Jungle','JungleArt','window','document','matchMedia','confirm','setTimeout','clearTimeout','WebSocket',js+'\nreturn {state:()=>s,receiveNet,perform,canAct,canGear,render,acknowledgeEvent,net:()=>net};')(J,A,textureWindow,document,()=>({matches:false}),()=>true,()=>1,()=>{},class {constructor(){this.readyState=1;this.sent=[]}send(data){this.sent.push(JSON.parse(data))}close(){this.readyState=3}});
ids.onlineOpen.onclick();assert.equal(ids.onlineDialog.hidden,false);ids.onlineCount.value='2';ids.onlineDifficulty.value='0';ids.onlineName.value='Alzina';ids.onlineCreate.onclick();const socket=onlineUI.net();socket.onopen();assert.equal(socket.sent[0].kind,'jungle_create');
const seats=[{name:'Alzina',role:0,ready:true,online:true},{name:'Lianes',role:2,ready:true,online:true}];
const roomView={kind:'jungle_state',code:'ABCD1234',seat:0,count:2,difficulty:0,version:0,match:0,paused:false,waiting:[],ack:0,seats,state:null,chat:[]};
onlineUI.receiveNet(roomView);assert.equal(ids.onlineRoomCode.textContent,'ABCD1234');assert.equal(ids.onlineSeats.children.length,2);assert.equal(ids.onlineStart.disabled,false);ids.onlineStart.onclick();assert.equal(socket.sent.at(-1).kind,'jungle_start');
const ss=J.create([0,2],0,r);const snapshot={...roomView,version:1,match:1,waiting:[0,1],state:ss};onlineUI.receiveNet(snapshot);assert.equal(ids.onlineDialog.hidden,true);assert.equal(ids.eventOverlay.hidden,false);assert.equal(onlineUI.canAct(),false);ids.ackEvent.onclick();assert.equal(socket.sent.at(-1).kind,'jungle_ack');assert.equal(ids.ackEvent.disabled,true);
onlineUI.receiveNet({...snapshot,ack:1,waiting:[1]});assert.equal(ids.eventOverlay.hidden,true);assert.equal(onlineUI.canAct(),false);
onlineUI.receiveNet({...snapshot,ack:1,waiting:[]});assert.equal(onlineUI.canAct(),true);const before=ss.actions;const m=J.targets(ss,'move')[0];onlineUI.perform('move',m);assert.equal(socket.sent.at(-1).kind,'jungle_action');assert.equal(socket.sent.at(-1).version,1);assert.equal(ss.actions,before);
onlineUI.receiveNet({...snapshot,ack:1,waiting:[],version:2,state:{...ss,turn:1}});assert.equal(onlineUI.canAct(),false);assert.equal(onlineUI.canGear(0),true);assert.equal(onlineUI.canGear(1),false);
onlineUI.receiveNet({...snapshot,ack:1,waiting:[],version:2,paused:true,state:{...ss,turn:1}});assert.equal(onlineUI.canGear(0),false);
console.log('PASS: online room UI, code, join/start, mandatory acknowledgement, server-only mutations and turn locks');
console.log('PASS: modal acknowledgements, sequential queue, blocked input, deferred outcome; 100 simulations, '+turns+' turns, '+slides+' slides, '+rescues+' rescues; machines, equipment, webs, victory, defeat, UI and chat.');