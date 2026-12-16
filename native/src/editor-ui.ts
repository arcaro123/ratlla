import {board} from './board.js';
import {el,button} from './dom.js';
import {draft,normalize,place,encode,decode} from './editor.js';
import {ONLINE_KINDS,LABELS,type BoardKind,type Position,type Side} from './types.js';
let p=draft('c4'),piece=1;
const names:Record<BoardKind,string[]>={c4:['Fitxa'],morris:['Fitxa'],go:['Pedra'],chess:['Peó','Cavall','Alfil','Torre','Reina','Rei'],shogi:['Peó','Llança','Cavall','Plata','Or','Alfil','Torre','Rei','Peó promocionat','Llança promocionada','Cavall promocionat','Plata promocionada','Alfil promocionat','Torre promocionada'],quoridor:['Peó'],stratego:['Bandera','Espia','Explorador','Miner','Sergent','Tinent','Capità','Major','Coronel','General','Mariscal','Bomba']};
export function renderEditor(parent:HTMLElement,onPlay:(p:Position)=>void,back:()=>void){
 const layout=el('div','match'),surface=el('section','panel'),tools=el('section','panel'),row=el('div','row'),message=el('p','notice','Tria un joc i col·loca les peces.'),code=el('textarea');
 code.rows=3;code.placeholder='Codi de posició RN1-…';code.setAttribute('aria-label','Codi de posició');
 const picker=el('select');picker.setAttribute('aria-label','Peça a col·locar');
 function refresh(){
  row.replaceChildren();for(const k of ONLINE_KINDS)row.append(button(LABELS[k],()=>{p=draft(k);piece=1;refresh()},p.kind===k?'active':''));
  picker.replaceChildren();const options:[number,string][]=[[0,'Esborrar']];
  const signed=['chess','shogi','stratego'].includes(p.kind);
  for(const s of [1,-1])for(let i=0;i<names[p.kind].length;i++)options.push([signed?s*(i+1):s===1?1:2,(s===1?'Jugador 1':'Jugador 2')+' · '+names[p.kind][i]]);
  for(const [v,label] of options){const o=el('option','',label);o.value=String(v);picker.append(o)}picker.value=String(piece);
  surface.replaceChildren(board(p,{source:null,legal:[],locked:false,editing:true,onCell:i=>{place(p,i,piece);refreshBoard()}}));
  refreshExtras();
 }
 function refreshBoard(){surface.replaceChildren(board(p,{source:null,legal:[],locked:false,editing:true,onCell:i=>{place(p,i,piece);refreshBoard()}}));refreshExtras()}
 const extra=el('div','row');
 function refreshExtras(){
  extra.replaceChildren();
  for(const side of [0,1] as Side[])extra.append(button('Torn J'+(side+1),()=>{p.side=side;refreshExtras()},p.side===side?'active':''));
  if(p.kind==='morris')for(const side of [0,1] as Side[]){const reserve=el('input');reserve.type='number';reserve.min='0';reserve.max='7';reserve.value=String(p.unplaced?.[side]??0);reserve.setAttribute('aria-label','Reserva jugador '+(side+1));reserve.onchange=()=>{p.unplaced![side]=Number(reserve.value)};extra.append(el('span','','Reserva J'+(side+1)),reserve)}
  if(p.kind==='shogi')for(const side of [0,1] as Side[]){const hand=el('div','row');hand.append(el('strong','','Mà J'+(side+1)));for(let rank=1;rank<=7;rank++){const input=el('input');input.type='number';input.min='0';input.max='18';input.value=String(p.hands?.[side]?.[rank]??0);input.setAttribute('aria-label',names.shogi[rank-1]+' en mà J'+(side+1));input.title=names.shogi[rank-1];input.onchange=()=>{p.hands![side][rank]=Number(input.value)};hand.append(input)}extra.append(hand)}
 }
 function safe(fn:()=>void){try{fn()}catch(e){message.textContent=e instanceof Error?e.message:'Posició incorrecta.'}}
 picker.onchange=()=>{piece=Number(picker.value)};
 tools.append(el('h2','','Editar tauler'),picker,extra,button('Posició inicial',()=>{p=draft(p.kind);refresh()}),button('Buidar tauler',()=>{p=draft(p.kind,true);refresh()}),button('Validar',()=>safe(()=>{normalize(p);message.textContent='Posició vàlida.'})),button('Practicar posició',()=>safe(()=>onPlay(normalize(p))),'primary'),code,button('Exportar codi',()=>safe(()=>{code.value=encode(p);message.textContent='Codi preparat per copiar.'})),button('Importar codi',()=>safe(()=>{p=decode(code.value.trim());piece=1;refresh();message.textContent='Posició importada.'})),button('Tornar',back),message);
 parent.append(row,layout);layout.append(surface,tools);refresh();
}
