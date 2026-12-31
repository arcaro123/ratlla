import './style.css';
import './cards.css';
import {CARD_GAMES,cardXP,renderCardGame} from './cards-ui.js';
import type {CardGame} from './cards.js';
import {renderQuoridor,stopQuoridor} from './quoridor-ui.js';
import {rankFor,rankXP,RANKS} from './ranks.js';
import {renderMines,stopMines} from './mines-ui.js';
import {renderDino,stopDino} from './dino-ui.js';
import {Game} from './engine.js';
import {GO_MAX_MOVES,GO_KOMI,goSummary} from './rules.js';
import {renderEditor} from './editor-ui.js';
import {renderOnline,stopOnline} from './online-ui.js';
import {renderTournament,stopTournament} from './tournament-ui.js';
import {board,hand} from './board.js';
import {el,button,asset} from './dom.js';
import {load,save,legacyProfile,importClassic,settle} from './storage.js';
import {renderSlots,renderStatistics} from './profile-ui.js';
import {reward,assist,canAssist,cost,unlocked,refreshAchievements} from './economy.js';
import {applyCosmetics,renderShop,renderAchievements} from './shop-ui.js';
import {COACH_PRICE,unlockCoach,trainingDifficulty,observe,loadReviews,saveReviews,type Review} from './training.js';
import {loadCoach,saveCoach,emptySkill,stage,focus,grade,winningMoves,captureMoves,canReview,explainTurningMove,type Exercise} from './coach.js';
import {KINDS,LABELS,sameMove,type Side,type BoardKind,type Difficulty,type Move,type GameRecord,type Position} from './types.js';

const root=document.querySelector<HTMLElement>('#app')!;
const profile=load();applyCosmetics(profile);
const coach=loadCoach();let coachKind:BoardKind='c4',challenge:Exercise|null=null,challengeDone=false,challengeHelp=false,challengeStep=0;let challengeChoices:Move[]=[];
let turningFrom='Acadèmia',turningView:'attempt'|'original'|'suggested'='attempt',turningReply=false;
const levels:Record<Difficulty,string>={easy:'Fàcil',medium:'Normal',hard:'Difícil',impossible:'Impossible'};
let humanSide:Side=0;
let screen='Biblioteca',kind:BoardKind='c4',difficulty:Difficulty='medium',mode:GameRecord['mode']='local';
let game:Game|null=null,source:number|null=null,hint:Move|undefined,notice='',busy=false,request=0,recorded=false;
let training=false,trainingPending:{before:Position;played:Move}|undefined,lastReview:Review|null=null;const reviews=loadReviews();
function resetTraining(){training=false;trainingPending=undefined;lastReview=null}
let replay:GameRecord|null=null,replayStep=0;
let formation:Game|null=null,formationSource:number|null=null;
let worker:Worker|null=null,academyWorker:Worker|null=null;
const lessons=new Map<string,Exercise|null>();let academyBusy=false;
function cancelAcademy(){academyWorker?.terminate();academyWorker=null;academyBusy=false}
function openExercise(k:BoardKind,goal:Exercise['goal'],personal?:GameRecord[]){
 if(academyBusy)return;const key=k+':'+goal,origin=screen;
 if(!personal&&lessons.has(key)){const e=lessons.get(key);if(e)startChallenge(e);else{notice='No hi ha cap repte verificat disponible.';render()}return}
 academyBusy=true;notice=personal?'Buscant una jugada decisiva…':'Analitzant el repte…';render();
 try{const w=new Worker(new URL('./academy.worker.ts',import.meta.url),{type:'module'});academyWorker=w;
 const finish=(e:Exercise|null,error=false)=>{
  if(academyWorker!==w)return;
  cancelAcademy();if(screen!==origin||origin==='Acadèmia'&&coachKind!==k)return;
  if(!personal&&!error)lessons.set(key,e);
  if(e){turningFrom=origin;startChallenge(e);return}
  notice=error?'No s’ha pogut completar l’anàlisi. Torna-ho a provar.':personal?'No he trobat cap alternativa tàctica verificable en les partides revisades.':'No hi ha cap repte verificat disponible.';
  render();
 };
 w.onmessage=(event:MessageEvent<{exercise?:Exercise|null;error?:string}>)=>finish(event.data.exercise??null,Boolean(event.data.error));
 w.onerror=()=>finish(null,true);w.postMessage({kind:k,goal,records:personal});
 }catch{cancelAcademy();notice='No s’ha pogut iniciar l’anàlisi.';render()}
}
let saveWarning=false;
function persist(){saveWarning=!save(profile)}
function cancel(){request++;worker?.terminate();worker=null;busy=false}
function navigate(page:string){cancelAcademy();stopQuoridor();stopTournament();stopOnline();stopMines();stopDino();cancel();screen=page;notice='';render();
 if(page==='Cartes'||page.startsWith('Cartes:')){const title=root.querySelector<HTMLElement>('main h1');if(title){title.tabIndex=-1;title.focus({preventScroll:true})}window.scrollTo(0,0)}
}
function human(g:Game){return training?0:g.record.humanSide??0}
function start(k:BoardKind,m:GameRecord['mode'],d:Difficulty){
 cancel();resetTraining();challenge=null;kind=k;mode=k==='stratego'?'bot':m;difficulty=d;game=new Game(k,mode,d);if(mode==='bot')game.record.humanSide=k==='stratego'?0:humanSide;source=null;hint=undefined;notice='';recorded=false;screen='Partida';render();maybeBot();
}
function status(g:Game){
 if(g.position.draw)return 'Taules';
 if(g.position.kind==='go'){
  const side=(g.position.winner??g.position.side)===0?'les negres':'les blanques';
  return (g.position.winner===null?'Torn de ':'Victòria de ')+side;
 }
 if(g.position.winner!==null)return 'Victòria del jugador '+(g.position.winner+1);
 return 'Torn del jugador '+(g.position.side+1);
}
function active(){return screen==='Partida'&&game!==null}
function requestAI(isHint=false){
 if(!active()||!game||busy||game.record.finished&&!(training&&trainingPending&&!isHint))return;
 if(isHint&&(hint!==undefined||!canAssist(profile,game.record,'hints')))return;
 const current=game, id=++request, pending=isHint?undefined:trainingPending, reviewOnly=current.record.finished;busy=true;notice=isHint?'Analitzant la posició…':'El rival està pensant…';render();
 try{worker=new Worker(new URL('./ai.worker.ts',import.meta.url),{type:'module'});
 const fail=()=>{if(id!==request)return;cancel();notice='No s’ha pogut completar l’anàlisi. Torna-ho a intentar.';render()};
 worker.onerror=fail;
 worker.onmessage=(e:MessageEvent<{id:number;move?:Move;error?:string;review?:Review|null}>)=>{
  if(id!==request||e.data.id!==id||game!==current||!active())return;
  const m=e.data.move;cancel();
  if(pending&&training){trainingPending=undefined;if(e.data.review){lastReview=e.data.review;reviews.push(lastReview);if(reviews.length>30)reviews.shift();saveReviews(reviews);coach[lastReview.kind]=observe(coach[lastReview.kind]??emptySkill(),lastReview);saveCoach(coach)}if(reviewOnly){render();return}}
  if(e.data.error||m===undefined||!current.legal().some(x=>sameMove(x,m))){notice='No hi ha cap suggeriment vàlid.';render();return}
  if(isHint){if(!assist(profile,current.record,'hints')){notice='Punts insuficients.';render();return}if(current.record.mode!=='practice'){profile.saved=structuredClone(current.record);persist()}hint=m;notice=m===null?'Suggeriment: passa el torn.':'Suggeriment marcat al tauler.';render()}
  else apply(m);
 };
 worker.postMessage({id,position:current.position,difficulty:isHint?'hard':training?trainingDifficulty(coach[current.record.kind]??emptySkill()):current.record.difficulty,review:pending,reviewOnly});
 }catch{cancel();notice='No s’ha pogut iniciar el motor d’IA.';render()}
}
function maybeBot(){if(game&&active()&&(training&&trainingPending||(training||game.record.mode==='bot')&&game.position.side!==human(game)&&!game.record.finished))requestAI()}
function apply(m:Move){
 if(!game||busy)return;
 if(challenge){
  if(challengeDone||!game.legal().some(x=>sameMove(x,m)))return;
  if(challenge.turningPoint){
   if(!game.play(m))return;
   challengeDone=true;turningView='attempt';turningReply=false;
   source=null;hint=undefined;notice='';render();return;
  }
  const correct=challengeChoices.some(x=>sameMove(x,m));
  if(correct&&challengeStep===0&&['win2','capture2'].includes(challenge.goal)){
   game.play(m);const reply=game.legal()[0];
   if(reply===undefined||!game.play(reply)){notice='No s’ha pogut reproduir la defensa.';challengeDone=true;render();return}
   challengeChoices=challenge.goal==='win2'?winningMoves(game.position):captureMoves(game.position);
   challengeStep=1;source=null;hint=undefined;notice='El rival ha respost. Completa ara la segona jugada.';render();return;
  }
  coach[challenge.kind]=grade(coach[challenge.kind]??emptySkill(),challenge.goal,correct&&!challengeHelp);saveCoach(coach);
  challengeDone=true;
  if(correct)game.play(m);
  source=null;hint=undefined;notice=correct?'Correcte! Repte resolt.':'Aquesta jugada no compleix l’objectiu. Pots tornar-ho a intentar.';render();return;
 }
 const before=training&&game.position.side===0?structuredClone(game.position):null;
 if(!game.play(m))return;
 if(before)trainingPending={before,played:structuredClone(m)};
 source=null;hint=undefined;notice='';
 if(game.record.mode!=='practice'){
  if(game.record.finished&&!recorded){if(settle(profile,game.record)){const earned=reward(profile,game.record,game.position);notice=earned?'+'+earned+' punts':status(game);profile.records.push(structuredClone(game.record));profile.records=profile.records.slice(-100)}else notice='Partida ja registrada. Sense recompensa addicional.';profile.saved=null;recorded=true}
  else if(!game.record.finished)profile.saved=structuredClone(game.record);
  persist();
 }
 render();maybeBot();
}
function chooseCell(i:number){
 if(!game||busy||game.record.finished||((training||game.record.mode==='bot')&&game.position.side!==human(game)))return;
 const legal=game.legal(),p=game.position;
 if(p.kind==='c4'||p.kind==='go'){apply(i);return}
 const options=legal.filter((m):m is Array<number|null>=>Array.isArray(m));
 const choices=options.filter(m=>m[0]===source&&m[1]===i);
 if(choices.length===1){apply(choices[0]);return}
 if(choices.length>1){
  const overlay=el('div','modal'),panel=el('section','panel');panel.setAttribute('role','dialog');panel.setAttribute('aria-label','Tria promoció');
  panel.append(el('h2','','Tria promoció'));
  const names:Record<number,string>=p.kind==='chess'?{5:'Reina',4:'Torre',3:'Alfil',2:'Cavall'}:{0:'Sense promoció',9:'Peó promocionat',10:'Llança promocionada',11:'Cavall promocionat',12:'Plata promocionada',13:'Cavall drac',14:'Torre drac'};
  for(const m of choices)panel.append(button(names[m[2]??0]??'Promocionar',()=>{overlay.remove();apply(m)}));
  panel.append(button('Cancel·la',()=>overlay.remove()));overlay.append(panel);root.append(overlay);panel.querySelector('button')?.focus();return
 }
 source=options.some(m=>m[0]===i)?i:null;render();
}
function heading(parent:HTMLElement,title:string,subtitle:string){const h=el('header','header');h.append(el('div','eyebrow','RATLLA · Versió web nativa'),el('h1','',title),el('p','muted',subtitle));parent.append(h)}
function card(title:string,subtitle:string,cover:string,action:(()=>void)|string,glyph:string,aria?:string,rankKey?:string,xp?:number){
  const c=typeof action==='string'?el('a','game-card'):button('',action,'game-card');
  if(c instanceof HTMLAnchorElement&&typeof action==='string')c.href=action;
  if(aria)c.setAttribute('aria-label',aria);
  const visual=el('div','game-symbol'),im=el('img','game-cover');
  im.src=asset('home/'+cover);im.alt='';im.loading='lazy';im.decoding='async';
  im.onerror=()=>{visual.replaceChildren(document.createTextNode(glyph))};
  visual.append(im);const label=el('div','card-label');label.append(el('strong','',title),el('small','',subtitle));if(rankKey||xp!==undefined){const {rank,next,xp:total}=rankFor(xp??rankXP(profile,rankKey!));const tag=el('span','rank-label',rank.name+' · '+total+' XP');tag.style.color=rank.color;tag.title=next?'Següent rang: '+next.name+' ('+next.min+' XP)':'Rang màxim';label.append(tag)}else if(title!=='RATLLA clàssic')label.append(el('span','rank-label muted','Rang no disponible'));c.append(visual,label);return c
 }
function cardGallery(){
 const grid=el('div','library-grid card-library');
 for(const g of CARD_GAMES)grid.append(card(g.name,g.subtitle,g.cover,()=>navigate('Cartes:'+g.id),g.glyph,g.name,undefined,cardXP(g.id)));
 return grid;
}
function cardsScreen(parent:HTMLElement){
 if(screen==='Cartes'){
  heading(parent,'Cartes','Tria un joc de cartes i practica sense apostes.');
  parent.append(cardGallery());
  const notes=el('section','panel');notes.append(el('h2','','Els teus rangs de cartes'),el('p','muted','Cada joc té XP i rang propis: 12 XP per victòria i 3 per empat. Els resultats es desen en aquest navegador. No afecten els punts de la botiga.'));
  parent.append(notes);return;
 }
 const g=CARD_GAMES.find(g=>'Cartes:'+g.id===screen);if(!g){navigate('Cartes');return}
 heading(parent,g.name,g.subtitle);
 renderCardGame(parent,g.id,()=>navigate('Cartes'));
}
function library(parent:HTMLElement){
 heading(parent,'Biblioteca','Jocs de taula, cartes i estratègia');
 const cards=el('div','library-grid board-library');
 const glyph:Record<BoardKind,string>={morris:'● ─ ●',c4:'● ● ● ●',chess:'♞',go:'◉',shogi:'王',stratego:'⚑'};
 for(const k of KINDS)cards.append(card(LABELS[k],'Jugar o practicar',k+'_card.'+(k==='stratego'?'svg':'jpg'),()=>{kind=k;if(k==='stratego')mode='bot';navigate('Preparació')},glyph[k],undefined,k));
 cards.append(card('Quoridor','Estratègia de murs','quoridor_card.svg',()=>navigate('Quoridor'),'▦','Quoridor','quoridor'));
 parent.append(cards);
 const arcade=el('section','library-section'),arcadeCards=el('div','library-grid');
 arcadeCards.append(card('Buscamines','Rescat','mines_card.jpg',()=>navigate('Buscamines'),'◆','Buscamines · Rescat','mines'),card('Dino Run','Expedició','dino_card.jpg',()=>navigate('Dino Run'),'♞','Dino Run · Expedició','dino'));
 arcade.append(el('h2','','Arcade'),arcadeCards);parent.append(arcade);
 const cardSection=el('section','library-section');cardSection.append(el('h2','','Cartes'),cardGallery());parent.append(cardSection);
 const other=el('section','library-section'),links=el('div','library-grid');
 links.append(card('RATLLA clàssic','Versió anterior','logo_celestial.png','https://arcaro123.github.io/ratlla/classic/','♛'));
 other.append(el('h2','','Altres jocs i serveis'),links);parent.append(other);const ranks=el('section','panel');ranks.append(el('h2','','Rangs individuals'),el('p','muted',RANKS.map(r=>r.name+' '+r.min+' XP').join(' · ')),el('p','muted','Els rangs de tauler es calculen amb victòries, empats i derrotes contra la IA segons dificultat. Dino Run i Buscamines utilitzen els rècords i reptes completats. Els rangs són locals al navegador, no classificacions en línia.'));parent.append(ranks)
}
function setup(parent:HTMLElement){
 heading(parent,LABELS[kind],'Configura la partida');const panel=el('section','panel');
 if(kind==='go')panel.append(el('p','muted','Go 9 × 9 · La partida acaba amb dos passos seguits o al límit de '+GO_MAX_MOVES+' torns, comptant els passos. Komi de '+String(GO_KOMI).replace('.',',')+' punts per a les blanques.'));
 panel.append(el('h2','','Modalitat'));const row=el('div','row');for(const [m,name] of [['local','Dos jugadors'],['bot','Contra la IA'],['practice','Pràctica lliure']] as const)row.append(button(name,()=>{mode=m;if(m==='bot'&&!unlocked(profile,difficulty))difficulty='hard';render()},mode===m?'active':'',kind==='stratego'&&m!=='bot'));panel.append(row);
 if(mode==='bot'&&kind!=='stratego'){const colors=el('div','row');colors.append(el('strong','','Color i ordre'),button('Jugador 1 · Primer',()=>{humanSide=0;render()},humanSide===0?'active':''),button('Jugador 2 · Segon',()=>{humanSide=1;render()},humanSide===1?'active':''));panel.append(colors)}
 panel.append(el('h2','','Dificultat'));const l=el('div','row');for(const d of Object.keys(levels) as Difficulty[])l.append(button(levels[d]+(mode==='bot'&&!unlocked(profile,d)?' · 2000 punts':''),()=>{difficulty=d;render()},difficulty===d?'active':'',mode==='bot'&&!unlocked(profile,d)));panel.append(l,button('Començar partida',()=>{if((kind==='stratego'||mode==='bot')&&!unlocked(profile,difficulty)){difficulty='hard';render();return}if(kind==='stratego'){formation=new Game(kind,'bot',difficulty);formationSource=null;navigate('Formació')}else start(kind,mode,difficulty)},'primary'));parent.append(panel)
}
function setupFormation(parent:HTMLElement){
 if(!formation){setup(parent);return}
 const g=formation;heading(parent,'Prepara la formació','Intercanvia dues fitxes pròpies o genera una formació nova.');
 const p=el('section','panel');
 p.append(board(g.position,{source:formationSource,legal:[],locked:false,formation:true,onCell:i=>{
  if(g.position.b[i]<=0)return;
  if(formationSource===null){formationSource=i;render();return}
  [g.position.b[i],g.position.b[formationSource]]=[g.position.b[formationSource],g.position.b[i]];
  formationSource=null;render()
 }}));
 const row=el('div','row');
 row.append(button('Formació nova',()=>{formation=new Game('stratego','bot',difficulty);formationSource=null;render()}),button('Començar',()=>{
  const p=structuredClone(g.position);p.history={[JSON.stringify([p.side,p.b])]:1};
  cancel();resetTraining();challenge=null;game=new Game('stratego','bot',difficulty,p);source=null;hint=undefined;notice='';recorded=false;formation=null;navigate('Partida')
 },'primary'),button('Enrere',()=>navigate('Preparació')));
 p.append(row);parent.append(p)
}
function goInfo(p:Position){
 const info=el('section','go-info');
 if(p.winner===null){
  info.append(el('p','muted','Torns: '+p.count+' / '+GO_MAX_MOVES));
  if(p.passes===1)info.append(el('p','notice','El torn anterior s’ha passat. Un altre pas acaba la partida.'));
  else if(p.count>=GO_MAX_MOVES-10)info.append(el('p','notice','Queden '+(GO_MAX_MOVES-p.count)+' torns abans del recompte. Els passos també compten.'));
  return info;
 }
 const final=goSummary(p);
 const points=(n:number)=>n.toLocaleString('ca-ES');
 const why=final.reason==='passes'?'Dos passos consecutius.':final.reason==='limit'?'Límit de '+GO_MAX_MOVES+' torns.':'Partida acabada.';
 info.append(el('h3','','Recompte final'),el('p','muted','Motiu: '+why),
  el('p','','Negres: '+points(final.black)+' punts'),
  el('p','','Blanques: '+points(final.whiteTotal)+' punts ('+points(final.white)+' + '+points(final.komi)+' de komi)'));
 return info;
}
function match(parent:HTMLElement){
 if(!game){library(parent);return}
 const g=game, turn=challenge?.turningPoint;heading(parent,turn?'Moment decisiu':LABELS[g.record.kind],turn?LABELS[g.record.kind]+' · '+challenge!.source:status(g));const layout=el('div','match'),surface=el('section','panel'),tools=el('aside','panel');
 const locked=busy||Boolean(challenge&&challengeDone)||g.record.finished||((training||g.record.mode==='bot')&&g.position.side!==human(g));
 let shown=g,feedback:ReturnType<typeof explainTurningMove>|undefined;
 if(turn&&challenge&&challengeDone){
  const tested=turningView==='original'?turn.played:turningView==='suggested'?challengeChoices[0]:g.record.moves[0];
  feedback=explainTurningMove(challenge,tested);
  if(turningView!=='attempt'||turningReply){
   shown=new Game(g.record.kind,'practice','medium',challenge.position);
   shown.play(tested);
   if(turningReply&&feedback.reply!==undefined)shown.play(feedback.reply);
  }
 }
 surface.append(board(shown.position,{source,legal:locked?[]:g.legal(),onCell:chooseCell,locked,hint,last:shown.record.moves.at(-1)}));
 if(g.position.kind==='shogi'&&!locked)surface.append(hand(g.position,source,i=>{source=i;render()}));
 if(turn&&challenge){
  tools.append(el('h2','',challenge.title));
  const color=challenge.kind==='go'?(challenge.position.side===0?'Negres':'Blanques'):challenge.kind==='chess'?(challenge.position.side===0?'Blanques':'Negres'):'Jugador '+(challenge.position.side+1);
  tools.append(el('p','muted','Et toca: '+color+'. Pràctica sense punts ni canvis a la partida original.'));
  if(!feedback){
   tools.append(el('p','','Prova una jugada al tauler.'),button('Mostra una pista',()=>{hint=challengeChoices[0];render()}),button('Prova la proposta',()=>apply(challengeChoices[0])));
   if(g.position.kind==='go')tools.append(button('Passar torn',()=>apply(null)));
  }else{
   tools.append(el('h3','',turningView==='original'?'Jugada original':turningView==='suggested'?'Alternativa de l’entrenador':feedback.correct?'Alternativa efectiva':'La teva prova'));
   const explanation=el('p',feedback.correct?'status':'notice',feedback.text);explanation.setAttribute('role','status');tools.append(explanation);
   const comparison=el('div','row');
   for(const [label,view] of [['Jugada original','original'],['La teva prova','attempt'],['Alternativa','suggested']] as const){
    const select=button(label,()=>{turningView=view;turningReply=false;render()},turningView===view?'active':'');
    select.setAttribute('aria-pressed',String(turningView===view));comparison.append(select);
   }
   tools.append(comparison);
   if(feedback.reply!==undefined)tools.append(button(turningReply?'Amaga la resposta':'Mostra la resposta del rival',()=>{turningReply=!turningReply;render()}));
   tools.append(button('Torna-ho a provar',()=>startChallenge(challenge!),'primary'));
  }
  tools.append(button('Torna a '+(turningFrom==='Acadèmia'?'l’acadèmia':'l’historial'),()=>navigate(turningFrom)));
  layout.append(surface,tools);parent.append(layout);return;
 }
 tools.append(el('h2','','Partida'),g.position.kind==='go'?goInfo(g.position):el('p','muted','Jugades: '+g.record.moves.length),el('p','muted',g.record.mode==='bot'?'IA · '+levels[g.record.difficulty]:g.record.mode==='practice'?'Pràctica sense progrés':'Dos jugadors'));
 const live=el('p','notice',notice||status(g));live.setAttribute('aria-live','polite');tools.append(live);
 if(g.record.finished&&g.record.mode==='bot'&&g.position.winner===human(g)&&profile.equipped.fx!=='none'&&profile.motion){const fx=el('div','victory-fx');const symbol:Record<string,string>={confetti:'◆',stars:'★',bubbles:'○',snow:'❄',sparks:'✦',petals:'❋',coins:'●',aurora:'≈',celestial:'✧',gold_rain:'✺'};for(let i=0;i<8;i++){const span=el('span','',symbol[profile.equipped.fx]??'✦');span.style.animationDelay=(i*.12)+'s';fx.append(span)}tools.append(fx)}
 if(g.position.kind==='go')tools.append(button('Passar torn',()=>apply(null),'',locked));
 if(challenge){
  tools.prepend(el('h2','',challenge.title),el('p','muted',challenge.source));
  tools.append(button('Pista',()=>{challengeHelp=true;hint=challengeChoices[0];notice='Observa la casella marcada.';render()},'',locked),button('Resoldre',()=>{if(!challenge)return;challengeHelp=true;if(challengeChoices.length)apply(challengeChoices[0])},'',locked),button('Tornar a intentar',()=>{if(challenge)startChallenge(challenge)}),button('Acadèmia',()=>navigate('Acadèmia')));
  layout.append(surface,tools);parent.append(layout);return
 }
 if(training){
  tools.prepend(el('h2','','Entrenador personal'),el('p','status','Nivell adaptatiu '+stage(coach[g.record.kind]??emptySkill())+' / 5'));
  if(lastReview)tools.append(el('p','notice',lastReview.message),el('p','muted',lastReview.proof==='tactical'?'Comprovació tàctica':'Estimació del motor'));
  if(!busy&&(trainingPending||g.position.side===1&&!g.record.finished))tools.append(button('Reintentar entrenador',()=>requestAI()));
  tools.append(button('Finalitzar entrenament',()=>{resetTraining();navigate('Acadèmia')}));
  layout.append(surface,tools);parent.append(layout);return
 }
 tools.append(button('Demanar pista · '+(profile.items.hints&&g.record.mode!=='practice'?'1 ús':cost(g.record,'hints')+' punts'),()=>requestAI(true),'',locked||hint!==undefined||!canAssist(profile,g.record,'hints')));
 if(g.record.mode==='bot'&&g.position.side!==human(g)&&!busy&&!g.record.finished)tools.append(button('Reintentar IA',()=>requestAI()));
 if(!g.record.finished&&['local','bot'].includes(g.record.mode))tools.append(button('Desar partida',()=>navigate('Desaments')));
 if(!recorded)tools.append(button('Desfer jugada · '+(profile.items.undos&&g.record.mode!=='practice'?'1 ús':cost(g.record,'undos')+' punts'),()=>{if(!canAssist(profile,g.record,'undos'))return;cancel();if(!g.undo())return;assist(profile,g.record,'undos');if((training||g.record.mode==='bot')&&g.position.side!==human(g))g.undo();source=null;hint=undefined;notice='';if(g.record.mode!=='practice'){profile.saved=structuredClone(g.record);persist()}render();maybeBot()},'',!g.record.moves.length||!canAssist(profile,g.record,'undos')));
 tools.append(button('Reiniciar',()=>{if(g.record.mode==='practice'){practicePosition(g.record.initial);return}if(g.record.kind==='stratego'){formation=new Game('stratego','bot',g.record.difficulty);formationSource=null;navigate('Formació')}else{humanSide=g.record.humanSide??0;start(g.record.kind,g.record.mode,g.record.difficulty)}}),button('Tornar a la biblioteca',()=>navigate('Biblioteca')));
 layout.append(surface,tools);parent.append(layout);
}
function practicePosition(p:Position){cancel();resetTraining();challenge=null;game=new Game(p.kind,'practice','medium',p);source=null;hint=undefined;recorded=false;navigate('Partida')}
function startChallenge(e:Exercise){
 cancel();resetTraining();challenge=e;challengeDone=false;challengeHelp=false;challengeStep=0;challengeChoices=e.solutions.slice();turningView='attempt';turningReply=false;game=new Game(e.kind,'practice','medium',e.position);source=null;hint=undefined;recorded=false;navigate('Partida')
 if(e.turningPoint)window.scrollTo(0,0);
}
const guides:Record<BoardKind,string>={morris:'Completa una línia de tres. Després de col·locar les fitxes, mou-les per crear amenaces.',c4:'Alinea quatre fitxes en horitzontal, vertical o diagonal. Vigila les columnes que permeten una victòria rival.',chess:'Protegeix el rei, desenvolupa peces i busca escac i mat.',go:'Connecta grups i protegeix les llibertats. Dos passis finalitzen la partida.',shogi:'Les peces capturades poden tornar al tauler. Vigila les promocions i protegeix el rei.',stratego:'Protegeix la bandera i dedueix els rangs rivals a partir de la informació revelada.'};
function startTraining(k:BoardKind){
 if(!profile.coachUnlocked||k==='stratego')return;
 cancel();resetTraining();training=true;challenge=null;game=new Game(k,'practice',trainingDifficulty(coach[k]??emptySkill()));source=null;hint=undefined;recorded=false;navigate('Partida')
}
function academy(parent:HTMLElement){
 heading(parent,'Acadèmia i entrenador','Entrena les teves habilitats per separat en cada joc.');
 const p=el('section','panel'),row=el('div','row');
 for(const k of KINDS)row.append(button(LABELS[k],()=>{cancelAcademy();coachKind=k;notice='';render()},coachKind===k?'active':''));
 p.append(row,el('h2','',LABELS[coachKind]),el('p','',guides[coachKind]));
 const skill=coach[coachKind]??emptySkill(),weak=focus(skill);
 if(!profile.coachUnlocked)p.append(el('p','muted','Entrenador personal: 5.000 punts · partida adaptativa i revisió de decisions.'),button('Desbloquejar entrenador · 5000 punts',()=>{if(unlockCoach(profile)){persist();render()}},'primary',profile.points<COACH_PRICE));
 else{p.append(button('Jugar contra l’entrenador',()=>startTraining(coachKind),'primary',coachKind==='stratego'));
 const recent=reviews.filter(r=>r.kind===coachKind).slice(-5).reverse();for(const r of recent){const item=el('section','panel');item.append(el('p','',r.message),el('p','muted',r.proof==='tactical'?'Comprovació tàctica':'Estimació del motor'),button('Veure alternativa',()=>{practicePosition(r.before);hint=r.suggestion;render()}));p.append(item)}
 }
 p.append(el('p','status','Nivell adaptatiu '+stage(skill)+' / 5'),el('p','muted','Exercicis: '+skill.moves+' · Encerts sense ajuda: '+skill.best),el('p','muted','Atac: '+skill.attackGood+'/'+skill.attacks+' · Defensa: '+skill.defenseGood+'/'+skill.defenses),el('p','','Prioritat: '+(weak==='balanced'?'Equilibrada':weak==='attack'?'Atac':'Defensa')));
 const actions=el('div','row');
 for(const goal of (coachKind==='go'?['capture','capture2']:['win','defend','win2']) as Exercise['goal'][]){
  const name=({win:'Atac',defend:'Defensa',win2:'Victòria en dues jugades',capture:'Captura',capture2:'Captura en dues jugades'})[goal];
  const supported=coachKind==='c4'||coachKind==='morris'||coachKind==='go'||(coachKind==='chess'||coachKind==='shogi')&&goal==='win';
  actions.append(button(name,()=>openExercise(coachKind,goal),'',academyBusy||!supported||lessons.get(coachKind+':'+goal)===null))
 }
 p.append(actions);
 if(canReview(coachKind)){
  const personal=el('section','panel'),records=profile.records.filter(r=>r.kind===coachKind&&r.mode==='bot');
  personal.append(el('h3','','Moments decisius'),el('p','muted',records.length?'Recupera un torn de les partides recents contra la IA. Prova què hauries pogut fer i compara-ho amb la jugada original.':'Acaba una partida contra la IA per poder revisar una jugada pròpia.'),button('Practica un moment decisiu',()=>openExercise(coachKind,'win',records),'primary',academyBusy||!records.length));p.append(personal);
 }else p.append(el('p','muted','La revisió tàctica no està disponible per a Stratego: les fitxes rivals són ocultes.'));
 if(notice)p.append(el('p','notice',notice));parent.append(p)
}
function history(parent:HTMLElement){
 heading(parent,'Historial','Partides finalitzades a la versió nativa');
 if(notice){const status=el('p','notice',notice);status.setAttribute('role','status');parent.append(status)}
 if(!profile.records.length){parent.append(el('p','muted','Encara no hi ha partides finalitzades.'));return}
 const list=el('div','card-list');for(const r of [...profile.records].reverse()){
  const p=el('section','panel');p.append(el('h2','',LABELS[r.kind]??'Partida'),el('p','muted',r.date.slice(0,10)+' · '+r.moves.length+' jugades'),button('Veure repetició',()=>{replay=r;replayStep=0;navigate('Repetició')}));
  if(r.mode==='bot'&&canReview(r.kind))p.append(button('Practica un moment decisiu',()=>openExercise(r.kind,'win',[r]),'',academyBusy));
  list.append(p)
 }parent.append(list)
}
function playback(parent:HTMLElement){
 if(!replay){history(parent);return}heading(parent,'Repetició',LABELS[replay.kind]);
 try{const g=Game.restore({...replay,moves:replay.moves.slice(0,replayStep)});const p=el('section','panel');p.append(board(g.position,{source:null,legal:[],locked:true,onCell:()=>{}}));const row=el('div','row');
 row.append(button('Anterior',()=>{replayStep--;render()},'',replayStep===0),el('span','',replayStep+' / '+replay.moves.length),button('Següent',()=>{replayStep++;render()},'',replayStep===replay.moves.length),button('Historial',()=>navigate('Historial')));p.append(row);if(g.position.kind==='go')p.append(goInfo(g.position));parent.append(p)}
 catch{parent.append(el('p','notice','La repetició no és vàlida.'))}
}
function previousStatistics(parent:HTMLElement){
 heading(parent,'Estadístiques','Resultats de la versió nativa');
 const panel=el('section','panel');for(const k of KINDS){let n=0,w=0,l=0,d=0;for(const r of profile.records.filter(x=>x.kind===k)){try{const g=Game.restore(r);if(!g.record.finished)continue;n++;if(g.position.draw)d++;else if(g.position.winner===0)w++;else l++}catch{/* Ignore incompatible records. */}}panel.append(el('p','',LABELS[k]+' · '+n+' partides · J1: '+w+' · J2: '+l+' · Taules: '+d))}parent.append(panel)
}
function statistics(parent:HTMLElement){heading(parent,'Estadístiques','Resultats acumulats del perfil');renderStatistics(parent,profile)}
function resumeRecord(r:GameRecord){try{if(r.mode==='bot'&&!unlocked(profile,r.difficulty))return;cancel();resetTraining();challenge=null;game=Game.restore(r);kind=game.record.kind;mode=game.record.mode;difficulty=game.record.difficulty;humanSide=game.record.humanSide??0;recorded=game.record.finished;source=null;hint=undefined;profile.saved=structuredClone(game.record);persist();navigate('Partida');maybeBot()}catch{notice='No s’ha pogut recuperar la partida.';render()}}
function settings(parent:HTMLElement){
 heading(parent,'Configuració','Desament i preferències');
 const p=el('section','panel');p.append(el('p','muted','El desament natiu és independent del clàssic. No s’ha modificat el progrés anterior.'));
 const old=legacyProfile();
 if(profile.legacyImported)p.append(el('p','status','Progrés clàssic importat. El desament original no s’ha modificat.'));
 else if(old){p.append(el('p','','Punts clàssics detectats: '+old.economy.points),button('Importar progrés clàssic',()=>{if(!confirm('Afegir el progrés clàssic una sola vegada? El desament original es conservarà.'))return;if(importClassic(profile,old)){applyCosmetics(profile);persist();render()}},'primary'))}
 else p.append(el('p','muted','No s’ha detectat un desament clàssic compatible en aquest navegador.'));
 const prefs=el('div','row');prefs.append(button('So: '+(profile.sound?'actiu':'inactiu'),()=>{profile.sound=!profile.sound;persist();render()}),button('Animacions: '+(profile.motion?'actives':'inactives'),()=>{profile.motion=!profile.motion;persist();render()}));p.append(prefs);
 p.append(button('Exportar desament natiu',()=>{const a=el('a');const url=URL.createObjectURL(new Blob([JSON.stringify(profile,null,2)],{type:'application/json'}));a.href=url;a.download='ratlla-native.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}));parent.append(p)
}
function render(){
 root.replaceChildren();const layout=el('div','layout'),sidebar=el('aside','sidebar'),nav=el('nav','nav'),parent=el('main','content');
 const brand=el('div','brand');const logo=el('img');logo.src=asset('home/logo_celestial.png');logo.alt='';brand.append(logo,el('span','','RATLLA'));sidebar.append(brand);for(const page of ['Biblioteca','Cartes','Multijugador','Tornejos','Acadèmia','Editor','Historial','Desaments','Estadístiques','Botiga','Assoliments','Configuració'])nav.append(button(page,()=>navigate(page),screen===page||page==='Cartes'&&screen.startsWith('Cartes:')?'active':''));
 if(game&&screen!=='Partida')nav.append(button('Partida actual',()=>{navigate('Partida');maybeBot()}));
 if(profile.saved&&(!game||game.record.mode==='practice'))nav.append(button('Reprendre partida',()=>resumeRecord(profile.saved!)));
 sidebar.append(el('div','point-balance','♛ '+profile.points+' punts'),nav,el('div','footer','RATLLA · versió web'));
 if(screen==='Cartes'||screen.startsWith('Cartes:'))cardsScreen(parent);
 else switch(screen){case 'Preparació':setup(parent);break;case 'Formació':setupFormation(parent);break;case 'Partida':match(parent);break;case 'Quoridor':heading(parent,'Quoridor','Arriba abans que el rival a la fila oposada');renderQuoridor(parent,()=>navigate('Biblioteca'),(win,d)=>{const key='quoridor:'+d;const r=profile.results[key]??(profile.results[key]=[0,0,0]);r[win?0:1]++;const earned=win?({easy:10,medium:30,hard:100})[d]:0;profile.points+=earned;persist();const b=root.querySelector('.point-balance');if(b)b.textContent='♛ '+profile.points+' punts';return earned});break;case 'Dino Run':heading(parent,'Dino Run','Expedició · arcade');renderDino(parent,()=>navigate('Biblioteca'),(points,run)=>{profile.points+=points;const a=profile.arcade;a.runs++;a.coins+=run.coins;a.time=Math.max(a.time,Math.floor(run.seconds));a.best=Math.max(a.best,run.score);if(run.complete&&run.mode==='sprint')a.sprint++;if(run.complete&&run.mode==='expedition')a.expedition++;refreshAchievements(profile);persist();const b=root.querySelector('.point-balance');if(b)b.textContent='♛ '+profile.points+' punts'});break;case 'Buscamines':heading(parent,'Buscamines','Rescat · sis modalitats');renderMines(parent,()=>navigate('Biblioteca'),(points,level)=>{profile.points+=points;profile.arcade.mines[level]=(profile.arcade.mines[level]??0)+1;refreshAchievements(profile);persist();const b=root.querySelector('.point-balance');if(b)b.textContent='♛ '+profile.points+' punts'});break;case 'Multijugador':heading(parent,'Multijugador','Sales privades i espectadors');renderOnline(parent,()=>navigate('Biblioteca'),()=>navigate('Tornejos'));break;case 'Tornejos':heading(parent,'Tornejos privats','Lligues i eliminatòries de 2 a 8 participants');renderTournament(parent,()=>navigate('Multijugador'),()=>navigate('Biblioteca'));break;case 'Editor':heading(parent,'Editor de taulers','Crea, valida i comparteix posicions de pràctica.');renderEditor(parent,practicePosition,()=>navigate('Acadèmia'));break;case 'Acadèmia':academy(parent);break;case 'Desaments':heading(parent,'Partides desades','Deu espais per continuar les partides de tauler');renderSlots(parent,profile,game?.record??null,resumeRecord,persist);break;case 'Historial':history(parent);break;case 'Repetició':playback(parent);break;case 'Estadístiques':statistics(parent);break;case 'Botiga':heading(parent,'Botiga','Personalitza RATLLA amb punts de joc');renderShop(parent,profile,()=>{persist();const b=root.querySelector('.point-balance');if(b)b.textContent='♛ '+profile.points+' punts'});break;case 'Assoliments':heading(parent,'Assoliments','El teu progrés');renderAchievements(parent,profile);persist();break;case 'Configuració':settings(parent);break;default:library(parent)}
 if(saveWarning)parent.prepend(el('p','notice','El navegador no ha pogut desar els canvis.'));
 layout.append(sidebar,parent);root.append(layout)
}
const params=new URLSearchParams(location.search);
if(params.has('torneig'))screen='Tornejos';else if(params.has('sala'))screen='Multijugador';else if(params.has('cartes')){
 const id=params.get('cartes') as CardGame|null;
 screen=CARD_GAMES.some(g=>g.id===id)?'Cartes:'+id:'Cartes';
}
render();
