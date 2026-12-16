import {board,hand} from './board.js';
import {el,button} from './dom.js';
import {Game,legalMoves} from './engine.js';
import {ONLINE_KINDS,LABELS,sameMove,type BoardKind,type Position,type Move} from './types.js';
import {call,NetError,readSession,saveSession,requestId,validCode,validSpectator,replayRoom,publicStratego,strategoWire,formationWire,type Session,type RoomState,type Reply} from './online.js';
let stop:(()=>void)|null=null;
export function stopOnline(){stop?.();stop=null}
export function renderOnline(parent:HTMLElement,back:()=>void,backTournament:()=>void=back){
 stopOnline();const ctl=new AbortController();let alive=true,timer:number|undefined,busy=false;
 let session=readSession(),state:RoomState|null=null,spectator='',error='',health='Comprovant servidor…',source:number|null=null,formation:Position|null=null,formationKey='',lastKey='',retryId='',retryKey='';
 const query=new URLSearchParams(location.search),invited=query.get('joc') as BoardKind;
 let kind:BoardKind=ONLINE_KINDS.includes(invited)?invited:'c4';
 const panel=el('section','panel'),body=el('div','online-body'),status=el('p','notice'),actions=el('div','row');
 status.setAttribute('aria-live','polite');panel.append(status,body,actions);parent.append(panel);
 const name=el('input');name.placeholder='Àlies de jugador';name.maxLength=20;name.setAttribute('aria-label','Àlies de jugador');
 const code=el('input');code.placeholder='Codi de sala';code.maxLength=6;code.value=(query.get('sala')??'').toUpperCase().slice(0,6);code.setAttribute('aria-label','Codi de sala');
 const watch=el('input');watch.placeholder='Codi espectador';watch.maxLength=12;watch.setAttribute('aria-label','Codi espectador');
 function describe(e:unknown){return e instanceof Error?e.message:'Error de connexió'}
 function showStatus(){status.textContent=error|| (busy?'Connectant…':health)}
 function receive(r:Reply){if(!r.state)return;const s=r.state;
  if(!ONLINE_KINDS.includes(s.kind))throw Error('Joc desconegut.');
  if(r.token&&s.code)session={kind:s.kind,code:s.code,token:r.token};
  if(session&&!spectator){session.kind=s.kind;saveSession(session)}
  const key=JSON.stringify(s);if(key!==lastKey){const reset=!state||s.epoch!==state.epoch||s.kind!==state.kind||s.revision!==state.revision||s.side!==state.side;
   if(reset)source=null;state=s;lastKey=key;render()
  }
 }
 async function send(action:string,extra:Record<string,unknown>={},silent=false){
  if(busy||!alive)return;
  busy=true;if(!silent)error='';showStatus();
  try{const base=session?{...session,epoch:state?.epoch}:{kind};
   const r=await call(action,{...base,...extra},ctl.signal);if(!alive)return;busy=false;
   if(action==='health'){health=r.ok&&r.protocol===1?'Servidor connectat':'Protocol no disponible';if(!r.ok||r.protocol!==1)throw Error('Protocol no disponible')}
   else if(action==='leave'){session=null;saveSession(null);state=null;lastKey='';formation=null;source=null}
   else receive(r);
   error='';health='Servidor connectat';if(!silent||action==='leave')render()
  }catch(e){if(!alive)return;error=describe(e);busy=false;
   if(action==='state'&&e instanceof NetError&&[403,404].includes(e.status)){session=null;saveSession(null);state=null;lastKey='';render()}
   if(action==='spectator_state'&&(!state||e instanceof NetError&&e.status===404)){spectator='';state=null;lastKey='';render()}
  }finally{busy=false;if(alive){showStatus();if(!silent)render()}}
 }
 async function enter(action:'create'|'join'){
  const c=code.value.trim().toUpperCase();if(action==='join'&&!validCode(c)){error='Introdueix sis caràcters hexadecimals.';showStatus();return}
  const key=JSON.stringify([action,kind,action==='join'?c:'',name.value.trim()]);
  if(key!==retryKey){retryKey=key;retryId=requestId()}
  await send(action,{kind,code:action==='join'?c:'',name:name.value.trim(),lobby:true,requestId:retryId});
 }
 function boardMove(p:Position,i:number,legal:Move[]){
  if(busy||!state||!session)return;
  const submit=(m:Move)=>{source=null;void send('move',{move:p.kind==='stratego'?strategoWire(m,state!.side!):m,revision:state!.revision})};
  if(p.kind==='c4'||p.kind==='go'){if(legal.some(m=>sameMove(m,i)))submit(i);return}
  const choices=legal.filter((m):m is Array<number|null>=>Array.isArray(m)&&m[0]===source&&m[1]===i);
  if(choices.length===1){submit(choices[0]);return}
  if(choices.length>1){const menu=el('div','row');menu.append(el('strong','','Tria promoció'));for(const m of choices)menu.append(button(m[2]?'Promoció '+m[2]:'Sense promoció',()=>{menu.remove();submit(m)}));body.append(menu);return}
  source=legal.some(m=>Array.isArray(m)&&m[0]===i)?i:null;render()
 }
 function render(){
  if(!alive)return;body.replaceChildren();actions.replaceChildren();showStatus();
  actions.append(button('Biblioteca',back));
  if(!state){
   if(spectator){body.append(el('p','','Recuperant la vista d’espectador…'));actions.append(button('Tornar',()=>{spectator='';render()}));return}
   if(session){body.append(el('h2','','Sala '+session.code),el('p','muted','Recupera la sessió guardada.'));actions.append(button('Recuperar sala',()=>void send('state'),'primary',busy),button('Oblidar sessió',()=>{session=null;saveSession(null);render()},'',busy));return}
   const row=el('div','row');for(const k of ONLINE_KINDS)row.append(button(LABELS[k],()=>{kind=k;render()},kind===k?'active':''));
   body.append(el('h2','','Sales privades'),row,name,button('Crear sala',()=>void enter('create'),'primary',busy),code,button('Entrar amb codi',()=>void enter('join'),'',busy),el('h3','','Espectador'),watch,button('Veure partida',()=>{const v=watch.value.trim().toUpperCase();if(!validSpectator(v)){error='Cal un codi d’espectador de dotze caràcters.';showStatus();return}spectator=v;void send('spectator_state',{spectatorCode:v})},'',busy));return
  }
  const s=state,my=s.side??0,viewing=Boolean(spectator),done=s.winner!==null||s.draw||s.closed;
  if(s.competition&&!viewing)actions.append(button('Tornar al torneig',()=>{if(done){saveSession(null);session=null}backTournament()},'primary'));
  body.append(el('h2','',LABELS[s.kind]+(viewing?' · Espectador':' · Sala '+s.code)),el('p','muted',(s.names??[]).map((n,i)=>n+(s.online?.[i]?' · connectat':' · desconnectat')).join(' / ')));
  if(viewing)actions.append(button('Deixar de veure',()=>{spectator='';state=null;lastKey='';render()}));
  else{
   actions.append(button(s.competition?'Abandonar partida':'Sortir de la sala',()=>{if(confirm(s.competition?'Abandonar implica perdre la partida del torneig. Continuar?':'Vols tancar la sala per als dos jugadors?'))void send('leave').then(()=>{if(s.competition&&!session)backTournament()})},'',busy));
   const invite=new URL(location.href);invite.search='';invite.hash='';invite.searchParams.set('joc',s.kind);invite.searchParams.set('sala',s.code??'');
   const field=el('input');field.value=invite.href;field.readOnly=true;field.setAttribute('aria-label','Enllaç d’invitació');body.append(field,button('Copiar invitació',()=>{void navigator.clipboard.writeText(invite.href).then(()=>{error='Enllaç copiat.';showStatus()}).catch(()=>{field.select();error='Selecciona i copia l’enllaç.';showStatus()})}));
  }
  if(s.closed){body.append(el('p','notice','La sala està tancada.'));return}
  if(!s.joined||!s.started){
   body.append(el('p','',s.joined?'Tots dos jugadors han d’estar preparats.':'Comparteix el codi amb el rival.'));
   if(!viewing){actions.append(button(s.consent?.[my]?'No estic preparat':'Estic preparat',()=>void send('ready',{ready:!s.consent?.[my]}),'',busy||!!s.proposal),button('Començar',()=>void send('start'),'primary',busy||my!==0||!s.joined||!s.consent?.every(Boolean)||!s.online?.every(Boolean)||!!s.proposal));
    if(s.proposal){body.append(el('p','','Canvi proposat: '+LABELS[s.proposal]));if(my===1)actions.append(button('Acceptar',()=>void send('accept',{accept:true,proposal:s.proposal})),button('Rebutjar',()=>void send('accept',{accept:false,proposal:s.proposal})))}
    else if(my===0&&s.joined){const row=el('div','row');for(const k of ONLINE_KINDS.filter(k=>k!==s.kind))row.append(button(LABELS[k],()=>void send('propose',{kind:k}),'',busy));body.append(el('p','muted','Proposar canvi de joc'),row)}
   }return
  }
  if(s.kind==='stratego'&&!s.ready.every(Boolean)&&!done){
   if(viewing||s.ready[my]){body.append(el('p','','Esperant formacions confirmades.'));return}
   const key=s.code+':'+s.epoch+':'+my;if(!formation||formationKey!==key){formation=new Game('stratego','bot').position;formationKey=key;source=null}
   const f=formation;body.append(board(f,{source,legal:[],locked:busy,formation:true,onCell:i=>{if(f.b[i]<=0)return;if(source===null)source=i;else{[f.b[source],f.b[i]]=[f.b[i],f.b[source]];source=null}render()}}));
   actions.append(button('Formació nova',()=>{formation=new Game('stratego','bot').position;source=null;render()}),button('Confirmar formació',()=>void send('setup',{items:formationWire(f,my)}),'primary',busy));return
  }
  try{
   const p=s.kind==='stratego'?publicStratego(s):replayRoom(s);
   const locked=viewing||busy||done||s.turn!==my||s.online?.[1-my]===false||Boolean(s.clock&&s.clock.phase!=='play');
   const legal=locked?[]:legalMoves(p);
   body.append(el('p','notice',done?(s.draw?'Taules':'Guanya '+(s.names?.[s.winner??0]??'Jugador')):s.turn===my&&!viewing?'El teu torn':'Torn de '+(s.names?.[s.turn]??'Jugador')));
   body.append(board(p,{source,legal,locked,onCell:i=>boardMove(p,i,legal),publicRanks:s.kind==='stratego'}));
   if(p.kind==='shogi'&&!locked)body.append(hand(p,source,i=>{source=i;render()}));
   if(p.kind==='go'&&!locked)actions.append(button('Passar torn',()=>void send('move',{move:null,revision:s.revision})));
   if(s.clock)body.append(el('p','muted','Rellotge: '+s.clock.remaining.map(v=>Math.ceil(v/1000)+' s').join(' / ')));
   if(!viewing){if(done&&!s.competition)actions.append(button('Revenja',()=>void send('rematch'),'',busy||!!s.rematch?.[my]));
    actions.append(button(s.spectatorConsent?.[my]?'Retirar consentiment espectador':'Permetre espectadors',()=>void send('spectator_consent',{allow:!s.spectatorConsent?.[my]}),'',busy));
    if(s.spectatorCode)body.append(el('p','','Codi espectador: '+s.spectatorCode))
   }
  }catch(e){body.append(el('p','notice','Sincronització aturada: '+describe(e)))}
 }
 stop=()=>{alive=false;ctl.abort();if(timer!==undefined)window.clearInterval(timer)};
 render();void send('health').then(()=>{if(alive&&session)void send('state')});
 timer=window.setInterval(()=>{if(!alive||busy)return;if(spectator)void send('spectator_state',{spectatorCode:spectator},true);else if(session)void send('state',{},true)},1500)
}
