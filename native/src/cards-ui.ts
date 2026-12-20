import {el,button} from './dom.js';
import {rankFor} from './ranks.js';
import {
 FRENCH,SPANISH,POKER_NAMES,newPoker,drawPoker,pokerRank,newBlackjack,blackjackMove,blackjackValue,
 newSiset,sisetMove,sisetLegal,sisetBot,type Card,type CardGame,type Outcome
} from './cards.js';

export const CARD_GAMES=[
 {id:'poker',name:'Pòquer',subtitle:'Pòquer tancat · 5 cartes',cover:'poker_card.svg',glyph:'♠'},
 {id:'siset',name:'Siset',subtitle:'Tradicional · Baralla espanyola',cover:'siset_card.svg',glyph:'◉'},
 {id:'blackjack',name:'Blackjack',subtitle:'El repte del 21',cover:'blackjack_card.svg',glyph:'21'}
] as const;
const rules:Record<CardGame,string[]>={
 poker:['Rep cinc cartes i tria fins a tres cartes per canviar. El rival també pot fer un canvi. Després s’ensenyen les mans. No hi ha apostes.',
  'De més forta a més feble: escala de color, pòquer, full, color, escala, trio, doble parella, parella i carta alta.',
  'Quan les mans són del mateix tipus, primer compta el valor de la combinació i després les cartes de desempat. Els pals no desempatan. L’as pot anar davant del 2 en una escala.'],
 siset:['Es juga amb 48 cartes: as, 2–9, sota, cavall i rei de cada pal. Comença qui té el sis d’oros i l’ha de posar a la taula.',
  'Després, obre un pal amb el seu sis o afegeix la carta immediatament anterior o posterior a una fila oberta. Si no pots jugar, passa.',
  'Guanya qui es queda sense cartes. Les cartes jugables de la teva mà es destaquen quan és el teu torn.'],
 blackjack:['Intenta acostar-te més a 21 que el repartidor sense passar-te. Pots demanar una carta o plantar-te. Les figures valen 10 i l’as val 1 o 11.',
  'L’as i una carta de valor 10 amb les dues primeres cartes fan blackjack. Té preferència sobre un 21 fet amb més cartes.',
  'El repartidor demana fins a tenir com a mínim 17 i es planta amb 17 tou. Si tots dos teniu el mateix total vàlid, empateu. Es juga sense apostes ni divisions.']
};
const resultWords:Record<Outcome,string>={win:'Victòria!',draw:'Empat',loss:'Derrota'};
const symbols=['♠','♥','♣','♦'],esSymbols=['◉','⚱','⚔','♣'];
const frenchRanks:Record<number,string>={11:'J',12:'Q',13:'K',14:'A'};
const spanishRanks:Record<number,string>={1:'A',10:'S',11:'C',12:'R'};
const frenchNames:Record<number,string>={11:'Jota',12:'Reina',13:'Rei',14:'As'};
const spanishNames:Record<number,string>={1:'As',10:'Sota',11:'Cavall',12:'Rei'};
const cardName=(c:Card,es=false)=>((es?spanishNames:frenchNames)[c.rank]??String(c.rank))+' · '+(es?SPANISH:FRENCH)[c.suit];

type Totals={win:number;loss:number;draw:number};
const statKey='ratlla.cards.v1';
const initial=():Totals=>({win:0,loss:0,draw:0});
function readRecord(id:CardGame):Totals{
 try{
  const v=JSON.parse(localStorage.getItem(statKey)??'{}')?.[id]??{};
  const clean=(n:unknown)=>typeof n==='number'&&Number.isSafeInteger(n)&&n>=0?n:0;
  return {win:clean(v.win),loss:clean(v.loss),draw:clean(v.draw)};
 }catch{return initial()}
}
// Keep working if storage is unavailable or full.
const totals:Record<CardGame,Totals>={poker:readRecord('poker'),siset:readRecord('siset'),blackjack:readRecord('blackjack')};
export const cardXP=(id:CardGame)=>totals[id].win*12+totals[id].draw*3;
function record(id:CardGame,result:Outcome){
 totals[id][result]++;
 try{localStorage.setItem(statKey,JSON.stringify(totals))}catch{/* Session counters still work. */}
}
const rankLabel=(id:CardGame)=>{const r=rankFor(cardXP(id));return r.rank.name+' · '+r.xp+' XP'};

function makeCard(c:Card|null,es=false,fn?:()=>void,opt:{selected?:boolean;playable?:boolean;disabled?:boolean}={}){
 const label=c?cardName(c,es):'Carta tapada';
 const node=fn?button('',fn,'cc-card',opt.disabled):el('div','cc-card');
 if(c){
  if(es?c.suit<2:c.suit===1||c.suit===3)node.classList.add('cc-warm');
  const rank=(es?spanishRanks:frenchRanks)[c.rank]??String(c.rank);
  const mark=(es?esSymbols:symbols)[c.suit];
  node.append(el('span','cc-rank',rank),el('span','cc-mark',mark));
 }else{node.classList.add('cc-down');node.append(el('span','cc-mark','✦'))}
 node.setAttribute('aria-label',label);
 if(!fn)node.setAttribute('role','img');
 const parts=node.querySelectorAll('span');parts.forEach(p=>p.setAttribute('aria-hidden','true'));
 if(opt.selected!==undefined)node.setAttribute('aria-pressed',String(opt.selected));
 if(opt.playable)node.classList.add('cc-playable');
 return node;
}
function handBlock(title:string,cards:readonly (Card|null)[],description=''){
 const section=el('section','cc-hand-block');section.append(el('h3','',title));
 if(description)section.append(el('p','cc-hand-label',description));
 const row=el('div','cc-hand');cards.forEach(c=>row.append(makeCard(c)));section.append(row);return section;
}
function showResult(status:HTMLElement,outcome:Outcome,suffix=''){
 status.textContent=resultWords[outcome]+(suffix?' '+suffix:'');status.dataset.result=outcome;
}
function setStatus(status:HTMLElement,text:string){status.textContent=text;delete status.dataset.result}

export function renderCardGame(parent:HTMLElement,id:CardGame,back:()=>void){
 const top=el('section','panel cc-controls'),table=el('section','cc-table'),info=el('details','panel cc-guide');
 const counter=el('p','muted cc-record');
 function refreshRecord(){
  const {win,loss,draw}=totals[id];
  counter.textContent=rankLabel(id)+' · '+win+' vict. · '+loss+' derr.'+(id==='siset'?'':' · '+draw+' empats');
 }
 function finish(outcome:Outcome){record(id,outcome);refreshRecord()}
 top.append(button('← Tornar a Cartes',back),counter);refreshRecord();
 info.append(el('summary','','Com es juga'),...rules[id].map(t=>el('p','muted',t)));
 parent.append(top,table,info);
 const status=el('p','cc-status');status.setAttribute('role','status');
 const board=el('div','cc-board'),actions=el('div','row cc-actions');
 table.append(status,board,actions);
 if(id==='poker')poker();else if(id==='blackjack')blackjack();else siset();

 function poker(){
  let round:ReturnType<typeof newPoker>|null=null,end:ReturnType<typeof drawPoker>=null;
  const selected=new Set<number>();
  const deal=()=>{round=newPoker();end=null;selected.clear();draw()};
  function draw(focusIndex?:number){
   board.replaceChildren();actions.replaceChildren();
   if(!round){setStatus(status,'Canvia cartes i intenta fer una mà millor que la del rival.');board.append(el('p','cc-welcome','♠  ♥  ♣  ♦'));actions.append(button('Repartir cartes',deal,'primary'));return}
   const rival=handBlock('Rival',end?end.bot:[null,null,null,null,null],end?POKER_NAMES[end.botRank[0]]+' · '+end.botChanges+' cartes canviades':'Cinc cartes ocultes');
   const own=end
    ?handBlock('La teva mà',end.player,POKER_NAMES[end.playerRank[0]])
    :handBlock('La teva mà',[],POKER_NAMES[pokerRank(round.player)[0]]);
   if(end){showResult(status,end.outcome);actions.append(button('Repartir una altra mà',deal,'primary'))}
   else{
    setStatus(status,'Marca fins a 3 cartes per canviar · '+selected.size+'/3');
    const hand=own.querySelector('.cc-hand')!;
    round.player.forEach((c,i)=>{
     hand.append(makeCard(c,false,()=>{
      if(selected.has(i))selected.delete(i);else if(selected.size<3)selected.add(i);
      draw(i);
     },{selected:selected.has(i),disabled:selected.size===3&&!selected.has(i)}));
    });
    actions.append(button(selected.size?'Canviar '+selected.size+(selected.size===1?' carta':' cartes'):'Conservar la mà',()=>{
     if(!round||end)return;end=drawPoker(round,[...selected]);if(end){finish(end.outcome);draw();(actions.firstElementChild as HTMLElement)?.focus()}
    },'primary'));
   }
   board.append(rival,own);
   if(focusIndex!==undefined)(own.querySelectorAll('button')[focusIndex] as HTMLElement|undefined)?.focus();
  }
  draw();
 }

 function blackjack(){
  let round:ReturnType<typeof newBlackjack>|null=null;
  function deal(){round=newBlackjack();if(round.result)finish(round.result);draw();(actions.firstElementChild as HTMLElement)?.focus()}
  function move(a:'hit'|'stand'){
   if(!round||round.result)return;
   round=blackjackMove(round,a);if(round.result)finish(round.result);
   draw();(actions.firstElementChild as HTMLElement)?.focus();
  }
  function draw(){
   board.replaceChildren();actions.replaceChildren();
   if(!round){setStatus(status,'Guanya el repartidor sense passar de 21.');board.append(el('p','cc-welcome','21'));actions.append(button('Repartir cartes',deal,'primary'));return}
   const own=blackjackValue(round.player),dealer=blackjackValue(round.dealer),result=round.result;
   const display=(v:ReturnType<typeof blackjackValue>)=>v.natural?'Blackjack':v.total+(v.soft?' · tou':'');
   board.append(handBlock('Repartidor',result?round.dealer:[round.dealer[0],null],result?display(dealer):'Una carta oculta'),
    handBlock('La teva mà',round.player,display(own)));
   if(result){
    const why=own.total>21?'T’has passat de 21.':dealer.total>21?'El repartidor s’ha passat de 21.':own.natural||dealer.natural?'Un blackjack mana sobre un 21 amb més de dues cartes.':'Tu: '+own.total+' · Repartidor: '+dealer.total;
    showResult(status,result,why);actions.append(button('Repartir una altra mà',deal,'primary'));
   }else{setStatus(status,'Tens '+own.total+' punts. Demanes carta o et plantes?');actions.append(button('Demanar carta',()=>move('hit'),'primary'),button('Plantar-se',()=>move('stand')))}
  }
  draw();
 }

 function siset(){
  let round:ReturnType<typeof newSiset>|null=null,count:2|3|4=4,log:string[]=[],lastPlaced:Card|null=null,recentOpen=false;
  const latest:string[]=[];
  const who=(p:number)=>p===0?'Tu':'Rival '+p;
  function advance(){
   if(!round)return;
   while(round.winner===null&&round.turn!==0){
    const c=sisetBot(round),next=sisetMove(round,c);
    if(!next)throw new Error('El rival no pot fer aquesta jugada');
    round=next;remember();
   }
   if(round.winner!==null)finish(round.winner===0?'win':'loss');
  }
  function remember(){
   const last=round?.last;if(!last)return;
   latest[last.who]=last.card?cardName(last.card,true):'Ha passat';
   if(last.card)lastPlaced=last.card;
   log.push(who(last.who)+(last.card?' · '+cardName(last.card,true):' · Passa'));
   if(log.length>6)log.shift();
  }
  function begin(){round=newSiset(count);log=[];latest.length=0;lastPlaced=null;recentOpen=false;advance();draw()}
  function act(c:Card|null){
   if(!round||round.turn!==0||round.winner!==null)return;
   const next=sisetMove(round,c);if(!next)return;
   round=next;remember();advance();draw();status.tabIndex=-1;status.focus({preventScroll:true});
  }
  function draw(){
   recentOpen=board.querySelector<HTMLDetailsElement>('.cc-log')?.open??recentOpen;
   board.replaceChildren();actions.replaceChildren();
   if(!round){
    setStatus(status,'Sigues el primer a quedar-te sense cartes.');
    board.append(el('p','cc-welcome','◉  ⚱  ⚔  ♣'));
    const label=el('label','cc-setting','Participants'),select=el('select');
    for(const n of [2,3,4] as const){const option=el('option','',n+' · tu i '+(n-1)+(n===2?' rival':' rivals'));option.value=String(n);select.append(option)}
    select.value=String(count);select.addEventListener('change',()=>{count=Number(select.value) as 2|3|4});label.append(select);
    actions.append(label,button('Començar partida',begin,'primary'));return;
   }
   const opponents=el('ul','cc-opponents');round.hands.slice(1).forEach((h,i)=>{
    const item=el('li','');item.append(el('span','',who(i+1)+' · '+h.length+(h.length===1?' carta':' cartes')));
    if(latest[i+1])item.append(el('small','cc-opponent-last',latest[i+1]));
    opponents.append(item);
   });
   board.append(opponents);
   const last=log.at(-1);
   if(last)board.append(el('p','cc-siset-last','Última jugada: '+last));
   const piles=el('div','cc-piles');
   round.runs.forEach((run,suit)=>{
    const row=el('div','cc-pile');row.setAttribute('aria-label',SPANISH[suit]);
    const heading=el('strong','cc-suit-name',esSymbols[suit]+' '+SPANISH[suit]);
    row.append(heading);
    for(let n=1;n<=12;n++){
     const present=!!run&&n>=run[0]&&n<=run[1],slot=el('span','cc-slot',spanishRanks[n]??String(n));
     if(n===6)slot.classList.add('cc-six');
     if(present){
      slot.classList.add('cc-filled');
      const justPlaced=lastPlaced?.rank===n&&lastPlaced.suit===suit;
      if(justPlaced)slot.classList.add('cc-last-card');
      slot.setAttribute('aria-label',cardName({rank:n,suit},true)+(justPlaced?' · darrera carta col·locada':''));
     }
     else slot.setAttribute('aria-hidden','true');
     row.append(slot);
    }
    piles.append(row);
   });
   board.append(piles);
   const hand=el('section','cc-hand-block');hand.append(el('h3','','La teva mà · '+round.hands[0].length));
   const cards=el('div','cc-hand cc-siset-hand');let legal=0;
   for(const c of round.hands[0]){
    const allowed=sisetLegal(round,c);if(allowed)legal++;
    cards.append(makeCard(c,true,()=>act(c),{playable:allowed,disabled:!allowed}));
   }
   hand.append(cards);board.append(hand);
   const recent=el('details','cc-log');recent.open=recentOpen;recent.append(el('summary','','Últimes jugades'));
   const list=el('ol');[...log].reverse().forEach(t=>list.append(el('li','',t)));recent.append(list);board.append(recent);
   if(round.winner!==null){showResult(status,round.winner===0?'win':'loss',round.winner===0?'T’has quedat sense cartes.':who(round.winner)+' s’ha quedat sense cartes.');actions.append(button('Nova partida',()=>{round=null;draw()},'primary'))}
   else{
    setStatus(status,!round.runs[0]?'Comença jugant el sis d’oros.':legal?'És el teu torn. Tria una carta destacada.':'No tens cap carta jugable. Passa el torn.');
    actions.append(button('Passar torn',()=>act(null),'primary',legal>0));
   }
  }
  draw();
 }
}
