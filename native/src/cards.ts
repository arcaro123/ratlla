/** Pure rules for RATLLA's card games. Randomness is injectable for tests. */
export type CardGame='poker'|'siset'|'blackjack';
export type Outcome='win'|'loss'|'draw';
export type Card={rank:number;suit:number};
export const FRENCH=['piques','cors','trèvols','diamants'] as const;
export const SPANISH=['oros','copes','espases','bastos'] as const;
export const POKER_NAMES=['Carta alta','Parella','Doble parella','Trio','Escala','Color','Full','Pòquer','Escala de color'] as const;
export function deck(spanish=false):Card[]{
 return Array.from({length:spanish?48:52},(_,i)=>({rank:(i%(spanish?12:13))+(spanish?1:2),suit:Math.floor(i/(spanish?12:13))}));
}
export function shuffled<T>(source:readonly T[],random=Math.random):T[]{
 const copy=[...source];for(let i=copy.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[copy[i],copy[j]]=[copy[j],copy[i]]}return copy;
}
const take=(cards:Card[])=>{const c=cards.pop();if(!c)throw new Error('Baralla exhaurida');return c};
const same=(a:Card,b:Card)=>a.rank===b.rank&&a.suit===b.suit;

function straightHigh(ranks:number[]){
 const unique=[...new Set(ranks)].sort((a,b)=>b-a);
 if(unique.length!==5)return 0;
 if(unique[0]-unique[4]===4)return unique[0];
 return unique.join(',')==='14,5,4,3,2'?5:0;
}
export function pokerRank(hand:readonly Card[]):number[]{
 if(hand.length!==5)throw new Error('El pòquer tancat requereix cinc cartes');
 const ranks=hand.map(c=>c.rank).sort((a,b)=>b-a),flush=hand.every(c=>c.suit===hand[0].suit),straight=straightHigh(ranks);
 const groups=[...new Set(ranks)].map(r=>[r,ranks.filter(x=>x===r).length]).sort((a,b)=>b[1]-a[1]||b[0]-a[0]);
 const ordered=groups.map(([r])=>r);
 if(flush&&straight)return [8,straight];
 if(groups[0][1]===4)return [7,...ordered];
 if(groups[0][1]===3&&groups[1][1]===2)return [6,...ordered];
 if(flush)return [5,...ranks];
 if(straight)return [4,straight];
 if(groups[0][1]===3)return [3,...ordered];
 if(groups[0][1]===2)return [groups[1][1]===2?2:1,...ordered];
 return [0,...ranks];
}
export function compareRanks(a:readonly number[],b:readonly number[]){
 for(let i=0;i<Math.max(a.length,b.length);i++){const delta=(a[i]??0)-(b[i]??0);if(delta)return Math.sign(delta)}return 0;
}
/** Rivals decide only from their own hand. Keep pairs and stronger hands; draw to four-card runs/colors. */
export function pokerBotDiscard(hand:readonly Card[]):number[]{
 const kind=pokerRank(hand)[0];
 if(kind>=4)return [];
 if(kind>0)return hand.flatMap((c,i)=>hand.filter(x=>x.rank===c.rank).length===1?[i]:[]);
 for(let i=0;i<5;i++){
  const h=hand.filter((_,j)=>i!==j);const four=h.map(c=>c.rank);
  if(h.every(c=>c.suit===h[0].suit)||Array.from({length:10},(_,k)=>k+5).some(high=>{
   const w=high===5?[14,2,3,4,5]:[high-4,high-3,high-2,high-1,high];
   return new Set(four).size===4&&four.every(r=>w.includes(r));
  }))return [i];
 }
 return hand.map((c,i)=>({r:c.rank,i})).sort((a,b)=>a.r-b.r).slice(0,3).map(x=>x.i);
}
export function newPoker(cards=shuffled(deck())){
 const stock=[...cards];
 const player:Card[]=[],bot:Card[]=[];
 for(let i=0;i<5;i++){player.push(take(stock));bot.push(take(stock))}
 return {player,bot,stock};
}
export function drawPoker(round:ReturnType<typeof newPoker>,selected:readonly number[]){
 if(selected.length>3||new Set(selected).size!==selected.length||selected.some(i=>!Number.isInteger(i)||i<0||i>4))return null;
 const stock=[...round.stock],botDiscard=pokerBotDiscard(round.bot);
 const player=round.player.map((c,i)=>selected.includes(i)?take(stock):c);
 const bot=round.bot.map((c,i)=>botDiscard.includes(i)?take(stock):c);
 const playerRank=pokerRank(player),botRank=pokerRank(bot),cmp=compareRanks(playerRank,botRank);
 return {player,bot,stock,botChanges:botDiscard.length,playerRank,botRank,outcome:(cmp===0?'draw':cmp>0?'win':'loss') as Outcome};
}

export function blackjackValue(hand:readonly Card[]){
 let total=0,aces=0;
 for(const c of hand){if(c.rank===14){total+=11;aces++}else total+=Math.min(c.rank,10)}
 while(total>21&&aces>0){total-=10;aces--}
 return {total,soft:aces>0,natural:hand.length===2&&total===21};
}
export interface Blackjack{player:Card[];dealer:Card[];stock:Card[];result:Outcome|null}
function settleBlackjack(p:Card[],d:Card[]):Outcome{
 const a=blackjackValue(p),b=blackjackValue(d);
 if(a.natural||b.natural)return a.natural===b.natural?'draw':a.natural?'win':'loss';
 if(a.total>21)return 'loss';
 if(b.total>21||a.total>b.total)return 'win';
 return a.total===b.total?'draw':'loss';
}
export function newBlackjack(cards=shuffled(deck())):Blackjack{
 const stock=[...cards],player=[take(stock)],dealer=[take(stock)];player.push(take(stock));dealer.push(take(stock));
 return {player,dealer,stock,result:blackjackValue(player).natural||blackjackValue(dealer).natural?settleBlackjack(player,dealer):null};
}
export function blackjackMove(round:Blackjack,action:'hit'|'stand'):Blackjack{
 if(round.result)return round;
 const player=[...round.player],dealer=[...round.dealer],stock=[...round.stock];
 if(action==='hit'){
  player.push(take(stock));const {total}=blackjackValue(player);
  if(total<21)return {player,dealer,stock,result:null};
  if(total>21)return {player,dealer,stock,result:'loss'};
 }
 while(blackjackValue(dealer).total<17)dealer.push(take(stock));
 return {player,dealer,stock,result:settleBlackjack(player,dealer)};
}

export interface Siset{hands:Card[][];runs:([number,number]|null)[];turn:number;winner:number|null;last:{who:number;card:Card|null}|null}
export function newSiset(count:2|3|4,cards=shuffled(deck(true))):Siset{
 if(cards.length!==48)throw new Error('Cal la baralla espanyola completa de 48 cartes');
 const hands:Card[][]=Array.from({length:count},()=>[]);
 cards.forEach((c,i)=>hands[i%count].push(c));hands.forEach(h=>h.sort((a,b)=>a.suit-b.suit||a.rank-b.rank));
 return {hands,runs:[null,null,null,null],turn:hands.findIndex(h=>h.some(c=>c.rank===6&&c.suit===0)),winner:null,last:null};
}
export function sisetLegal(s:Siset,c:Card):boolean{
 if(s.winner!==null||!s.hands[s.turn]?.some(x=>same(x,c)))return false;
 if(!s.runs[0])return c.suit===0&&c.rank===6;
 const run=s.runs[c.suit];
 return run?c.rank===run[0]-1||c.rank===run[1]+1:c.rank===6;
}
export function sisetMove(s:Siset,c:Card|null):Siset|null{
 if(s.winner!==null||!s.hands[s.turn])return null;
 if(!c){
  if(s.hands[s.turn].some(x=>sisetLegal(s,x)))return null;
  return {...s,turn:(s.turn+1)%s.hands.length,last:{who:s.turn,card:null}};
 }
 if(!sisetLegal(s,c))return null;
 const hand=s.hands[s.turn].filter(x=>!same(x,c)),hands=s.hands.map((h,i)=>i===s.turn?hand:h);
 const run=s.runs[c.suit];
 const runs=s.runs.map((r,i)=>i!==c.suit?r:run?[Math.min(run[0],c.rank),Math.max(run[1],c.rank)] as [number,number]:[6,6] as [number,number]);
 return {hands,runs,turn:hand.length?(s.turn+1)%hands.length:s.turn,winner:hand.length?null:s.turn,last:{who:s.turn,card:c}};
}
export function sisetBot(s:Siset):Card|null{
 const hand=s.hands[s.turn],legal=hand.filter(c=>sisetLegal(s,c));
 function preference(c:Card){
  const next=hand.filter(x=>x.suit===c.suit&&((c.rank<=6&&x.rank<c.rank)||(c.rank>=6&&x.rank>c.rank))).length;
  return next*4+Math.abs(6-c.rank);
 }
 return legal.sort((a,b)=>preference(b)-preference(a))[0]??null;
}
