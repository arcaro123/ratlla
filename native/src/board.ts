import {el,button} from './dom.js';
import type {Position,Move} from './types.js';
const chess=['','♙','♘','♗','♖','♕','♔'];
const shogi=['','歩','香','桂','銀','金','角','飛','王','と','杏','圭','全','馬','龍'];
const shogiNames=['','Peó','Llança','Cavall','Plata','Or','Alfil','Torre','Rei','Peó promocionat','Llança promocionada','Cavall promocionat','Plata promocionada','Cavall drac','Torre drac'];
const points=[[0,0],[.5,0],[1,0],[1,.5],[1,1],[.5,1],[0,1],[0,.5]];
export interface BoardInput {source:number|null;legal:Move[];onCell:(index:number)=>void;locked:boolean;hint?:Move;formation?:boolean;editing?:boolean;publicRanks?:boolean;last?:Move}
export function board(p:Position,opts:BoardInput):HTMLElement{
 const b=el('div','board '+p.kind);
 b.setAttribute('role','group');b.setAttribute('aria-label','Tauler de joc');
 const selected=opts.source;
 const targets=new Set(opts.legal.filter(Array.isArray).filter(m=>m[0]===selected).map(m=>m[1]));
 function cell(i:number,value:number,text:string,label:string){
  const c=button(text,()=>opts.onCell(i),'cell',opts.locked);c.setAttribute('aria-label',label);
  if(value)c.classList.add('occupied',p.kind==='chess'||p.kind==='shogi'||p.kind==='stratego'?(value>0?'first':'second'):(value===1?'first':'second'));
  if(i===selected)c.classList.add('selected');
  if(p.kind!=='c4'&&opts.last!==undefined&&opts.last!==null&&(Array.isArray(opts.last)?opts.last[1]===i:opts.last===i))c.classList.add('last');
  if(targets.has(i))c.classList.add('target');
  const hint=opts.hint;
  if(hint!==undefined&&hint!==null&&(Array.isArray(hint)?hint[1]===i:hint===i))c.classList.add('hint');
  return c;
 }
 if(p.kind==='morris'){
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 100 100');svg.setAttribute('aria-hidden','true');
  for(const inset of [8,22,36]){
   const rect=document.createElementNS(ns,'rect');rect.setAttribute('x',String(inset));rect.setAttribute('y',String(inset));rect.setAttribute('width',String(100-2*inset));rect.setAttribute('height',String(100-2*inset));rect.setAttribute('fill','none');rect.setAttribute('stroke','#cbb58a');rect.setAttribute('stroke-width','.65');svg.append(rect);
  }
  for(const [x1,y1,x2,y2] of [[50,8,50,36],[50,64,50,92],[8,50,36,50],[64,50,92,50]]){
   const line=document.createElementNS(ns,'line');for(const [a,v] of Object.entries({x1,y1,x2,y2}))line.setAttribute(a,String(v));line.setAttribute('stroke','#cbb58a');line.setAttribute('stroke-width','.65');svg.append(line)
  }
  b.append(svg);
  for(let i=0;i<24;i++){const layer=Math.floor(i/8),inset=8+14*layer,[x,y]=points[i%8],v=p.b[i];const c=cell(i,v,'',`Punt ${i+1}${v?', ocupat':''}`);c.style.left=(inset+x*(100-2*inset))+'%';c.style.top=(inset+y*(100-2*inset))+'%';b.append(c)}
  return b;
 }
 if(p.kind==='c4'){
  const lastColumn=typeof opts.last==='number'?opts.last:-1;const lastIndex=lastColumn>=0?p.b.findIndex((v,i)=>i%7===lastColumn&&v!==0):-1;
  for(let i=0;i<42;i++){const v=p.b[i],c=cell(opts.editing?i:i%7,v,'',`Columna ${i%7+1}${v?', fitxa '+v:''}`);if(i===lastIndex)c.classList.add('last');b.append(c)}return b;
 }
 if(p.kind==='stratego'){
  const names=['Bandera','Espia','Explorador','Miner','Sergent','Tinent','Capità','Major','Coronel','General','Mariscal','Bomba'];
  const water=new Set([42,43,46,47,52,53,56,57]);
  for(let i=0;i<100;i++){
   const v=p.b[i],known=opts.publicRanks?Boolean(p.revealed?.includes(i)):opts.editing||v>0||p.revealed?.includes(i)||p.winner!==null||p.draw;
   const rank=Math.abs(v)-1,show=v!==0&&(!opts.formation||v>0);
   const symbol=rank===0?'B':rank===11?'X':String(rank);
   const c=cell(i,show?v:0,show?(known?symbol:'?'):'',`Casella ${i+1}${show?(known?', '+names[rank]:', fitxa rival oculta'):''}`);
   if(water.has(i)){c.classList.add('water');c.disabled=true}
   b.append(c)
  }return b;
 }
 const n=p.kind==='chess'?8:9;b.style.setProperty('--n',String(n));
 for(let i=0;i<n*n;i++){
  const v=p.b[i];let text='',label=`Casella ${String.fromCharCode(97+i%n)}${n-Math.floor(i/n)}`;
  if(p.kind==='chess')text=chess[Math.abs(v)]??'';
  if(p.kind==='shogi'){text=shogi[Math.abs(v)]??'';if(v)label+=' · '+shogiNames[Math.abs(v)]}
  const c=cell(i,v,text,label);
  if((Math.floor(i/n)+i%n)%2)c.classList.add('dark');
  b.append(c)
 }return b;
}
export function hand(p:Position,source:number|null,action:(source:number)=>void):HTMLElement{
 const h=el('div','hand');if(p.kind!=='shogi')return h;
 h.append(el('span','muted','Peces a la mà'));
 for(let rank=1;rank<8;rank++){const amount=p.hands?.[p.side]?.[rank]??0;if(amount)h.append(button(shogi[rank]+' × '+amount,()=>action(-rank),source===-rank?'active':''))}
 return h;
}
