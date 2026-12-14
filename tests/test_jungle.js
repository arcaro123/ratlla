/* Local engine and DOM-contract regression tests, no network. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const base=path.join(__dirname,'../web/selva-prohibida');
require(path.join(base,'engine.js'));require(path.join(base,'art.js'));
const J=globalThis.Jungle,A=globalThis.JungleArt;
let seed=17;const r=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
let turns=0,slides=0;
for(let i=0;i<80;i++){
 const s=J.create([0,2,3,5].slice(0,2+i%3),i%4,r);
 assert.equal(s.tiles.length,24);assert.equal(new Set(s.tiles.map(t=>t.pos)).size,24);assert.ok(J.connected(s));assert.equal(s.players.length,2+i%3);
 for(let j=0;j<20&&s.status==='playing';j++){
  let a=J.targets(s,'explore');if(a.length)assert.ok(J.act(s,'explore',a[0]));
  a=J.targets(s,'move');if(a.length&&s.actions)assert.ok(J.act(s,'move',a[0]));
  a=J.targets(s,'slide');if(a.length&&s.actions){assert.ok(J.act(s,'slide',a[0],J.slideTargets(s,a[0])[0]));slides++}
  assert.ok(J.end(s));assert.ok(J.connected(s));assert.equal(new Set(s.tiles.filter(t=>!t.gone).map(t=>t.pos)).size,s.tiles.filter(t=>!t.gone).length);turns++;
 }
}
assert.throws(()=>J.create([0,0]));assert.throws(()=>J.create([0,9]));
const s=J.create([0,2],0,r);s.tiles.forEach(t=>{t.open=true;t.eggs=t.young=t.adults=t.web=0});
assert.equal(J.act(s,'move',999),false);
const p=J.tile(s,1),adj=J.neighbors(p.pos);assert.equal(adj.length,4);
const cs=s.tiles.filter(t=>t.type==='crystal');
for(let i=0;i<4;i++){const t=cs[i],q=J.at(s,adj[i]),old=t.pos;if(q&&q!==t)q.pos=old;t.pos=adj[i];t.lit=true}
assert.ok(J.power(s,1));assert.equal(J.canEscape(s,1),false);s.players.forEach(p=>p.tile=1);
assert.ok(J.canEscape(s,1));p.web=1;assert.equal(J.canEscape(s,1),false);p.web=0;assert.ok(J.act(s,'escape'));assert.equal(s.status,'won');
const loss=J.create([1,5],3,r);loss.threat=7;J.drawThreat(loss,'rise');assert.equal(loss.status,'lost');
const art=Array.from({length:24},(_,i)=>A.terrain(i));
assert.equal(new Set(art).size,24);assert.ok(art.every(x=>x.startsWith('<svg')&&x.endsWith('</svg>')&&!/NaN|undefined/.test(x)));
const html=fs.readFileSync(path.join(base,'index.html'),'utf8'),js=html.match(/<script>\n([\s\S]*)<\/script><\/body>/)[1];
new Function(js);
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
const ui=new Function('Jungle','JungleArt','document','matchMedia','confirm','setTimeout','clearTimeout',js+'\nreturn {state:()=>s,select,perform,render};')(J,A,document,()=>({matches:false}),()=>true,()=>1,()=>{});
assert.equal(ids.roles.children.length,6);ids.roles.children[0].onclick();ids.roles.children[2].onclick();assert.equal(ids.start.disabled,false);ids.start.onclick();assert.equal(ui.state().players.length,2);assert.equal(ids.board.children.length,37);
assert.equal(ids.board.querySelectorAll('[data-tile]').length,24);assert.equal(ids.players.children.length,2);
const target=J.targets(ui.state(),'move')[0];ui.select('move');ui.perform('move',target);assert.equal(ui.state().players[0].tile,target);assert.equal(ui.state().actions,2);
ui.select('explore');if(J.targets(ui.state(),'explore').length)ui.perform('explore',J.targets(ui.state(),'explore')[0]);
assert.ok(ids.crystals.children.length===4);ui.perform('end');assert.equal(ui.state().turn,1);
ids.chatInput.value='<test>';ids.chatPlayer.value='1';ids.chatForm.onsubmit({preventDefault(){}});assert.equal(ids.chatbox.children.length,1);assert.equal(ids.chatbox.children[0].children[1].textContent,'<test>');
console.log('PASS: 80 simulations, '+turns+' turns, '+slides+' slides, victory, defeat, 24 illustrations, role picker, board, moves, turns and local chat.');