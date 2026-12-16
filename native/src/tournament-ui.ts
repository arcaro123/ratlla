import {el,button} from './dom.js';
import {ONLINE_KINDS,LABELS,type BoardKind} from './types.js';
import {call,NetError,requestId,readSession,saveSession} from './online.js';
import {readTournament,saveTournament,validTournamentCode,validateConfig,eligible,champions,matchSession,type Tournament,type TournamentConfig} from './tournaments.js';
let stop:(()=>void)|null=null;
export function stopTournament(){stop?.();stop=null}
export function renderTournament(parent:HTMLElement,openMatch:()=>void,back:()=>void){
 stopTournament();const ctl=new AbortController();let alive=true,busy=false,timer:number|undefined,state:Tournament|null=null,session=readTournament(),error='',health='Comprovant servidor…',retryKey='',retryId='',lastKey='';
 let config:TournamentConfig={format:'league',count:4,games:['c4'],clockMinutes:0,botCount:0};
 const panel=el('section','panel'),body=el('div','online-body'),notice=el('p','notice'),actions=el('div','row');
 notice.setAttribute('aria-live','polite');panel.append(notice,body,actions);parent.append(panel);
 const name=el('input');name.placeholder='Àlies de participant';name.maxLength=20;name.setAttribute('aria-label','Àlies de participant');
 const code=el('input');code.placeholder='Codi de torneig';code.maxLength=8;code.value=(new URLSearchParams(location.search).get('torneig')??'').toUpperCase().slice(0,8);code.setAttribute('aria-label','Codi de torneig');
 function status(){notice.textContent=error||(busy?'Connectant…':health)}
 async function send(action:string,extra:Record<string,unknown>={},silent=false){
  if(!alive||busy)return;busy=true;if(!silent)error='';status();
  try{
   const r=await call(action,{...(session??{}),...extra},ctl.signal);if(!alive)return;
   busy=false;error='';health='Servidor connectat';
   if(action==='health'){if(r.protocol!==1||!r.features?.includes('competitions_v1'))throw Error('El servidor no anuncia el protocol de tornejos.')}
   if(r.left){session=null;state=null;lastKey='';saveTournament(null)}
   if(r.tournament){if(r.token){session={tournament:r.tournament.code,tournamentToken:r.token};saveTournament(session)}
    const key=JSON.stringify(r.tournament);if(key!==lastKey){state=r.tournament;lastKey=key;render()}}
   if(r.match){const next=matchSession(r.match);saveSession(next);openMatch();return}
   if(!silent)render();
  }catch(e){if(!alive)return;busy=false;error=e instanceof Error?e.message:'Error de connexió';
   if(action==='tournament_state'&&e instanceof NetError&&[403,404].includes(e.status)){session=null;state=null;lastKey='';saveTournament(null);render()}
  }finally{busy=false;if(alive){status();if(!silent)render()}}
 }
 function enter(action:'tournament_create'|'tournament_join'){
  const c=code.value.trim().toUpperCase();const invalid=action==='tournament_create'?validateConfig(config):validTournamentCode(c)?null:'Cal un codi de vuit caràcters.';
  if(invalid){error=invalid;status();return}
  const data=action==='tournament_create'?{...config,tournament:'',name:name.value.trim()}:{tournament:c,name:name.value.trim()};
  const key=JSON.stringify([action,data]);if(key!==retryKey){retryKey=key;retryId=requestId()}
  void send(action,{...data,requestId:retryId})
 }
 function choices<T extends string|number>(label:string,values:readonly T[],current:T,onChange:(v:T)=>void,format:(v:T)=>string=String){
  const row=el('div','row');row.append(el('strong','',label));for(const v of values)row.append(button(format(v),()=>{onChange(v);render()},v===current?'active':''));return row
 }
 function render(){
  if(!alive)return;body.replaceChildren();actions.replaceChildren();status();actions.append(button('Biblioteca',back));
  if(!state){
   if(session){body.append(el('h2','','Torneig '+session.tournament),el('p','muted','Recupera la competició guardada.'));actions.append(button('Recuperar torneig',()=>void send('tournament_state'),'primary',busy),button('Oblidar sessió',()=>{session=null;saveTournament(null);render()},'',busy));return}
   body.append(el('h2','','Crear torneig'),name,choices('Format',['league','knockout'] as const,config.format,v=>{config.format=v;if(v==='knockout'&&![2,4,8].includes(config.count))config.count=4;config.botCount=Math.min(config.botCount,config.count-1)},v=>v==='league'?'Lliga':'Eliminatòria'),
    choices('Participants',config.format==='league'?[2,3,4,5,6,7,8]:[2,4,8],config.count,v=>{config.count=v;config.botCount=Math.min(config.botCount,v-1)}),
    choices('Bots',Array.from({length:config.count},(_,i)=>i),config.botCount,v=>{config.botCount=v}),
    choices('Rellotge',[0,5,10,20],config.clockMinutes,v=>{config.clockMinutes=v},v=>v?v+' min':'Sense límit'));
   const games=el('div','row');for(const k of ONLINE_KINDS){const selected=config.games.includes(k);games.append(button(LABELS[k],()=>{config.games=selected?config.games.filter(g=>g!==k):[...config.games,k];render()},selected?'active':''))}
   body.append(el('h3','','Jocs de la competició'),games,button('Crear competició',()=>enter('tournament_create'),'primary',busy),el('h2','','Entrar en una competició'),code,button('Entrar amb codi',()=>enter('tournament_join'),'',busy));return
  }
  const t=state;
  body.append(el('h2','',(t.format==='league'?'Lliga':'Eliminatòria')+' · '+t.code),el('p','muted',t.games.map(k=>LABELS[k]).join(' · ')+' · '+(t.clockMinutes?t.clockMinutes+' min per jugador':'Sense rellotge')));
  const invite=new URL(location.href);invite.search='';invite.hash='';invite.searchParams.set('torneig',t.code);const field=el('input');field.value=invite.href;field.readOnly=true;field.setAttribute('aria-label','Invitació de torneig');
  body.append(field,button('Copiar invitació',()=>{void navigator.clipboard.writeText(invite.href).then(()=>{error='Invitació copiada.';status()}).catch(()=>{field.select();error='Selecciona i copia l’enllaç.';status()})}));
  if(t.status==='lobby'){
   body.append(el('h3','','Participants '+t.players.length+'/'+t.count));const list=el('div','tournament-list');
   for(let i=0;i<t.count;i++){const p=t.players[i];list.append(el('p','',p?p.name+(i===t.seat?' (tu)':'')+(p.bot?' · IA':'')+(p.ready?' · Preparat':' · Pendent'):'Plaça lliure'))}body.append(list);
   actions.append(button(t.players[t.seat]?.ready?'No estic preparat':'Estic preparat',()=>void send('tournament_ready',{ready:!t.players[t.seat]?.ready}),'',busy));
   if(t.seat===0)actions.append(button('Iniciar torneig',()=>void send('tournament_start'),'primary',busy||t.players.length!==t.count||!t.players.every(p=>p.ready)));
  }else{
   if(t.status==='finished')body.append(el('h3','notice','Campió: '+champions(t).join(' / ')));
   if(t.format==='league'){
    const table=el('table','tournament-table'),head=el('thead'),hr=el('tr');for(const x of ['Participant','PJ','V','E','D','Pts'])hr.append(el('th','',x));head.append(hr);table.append(head);
    const rows=el('tbody');for(const r of t.ranking){const tr=el('tr');for(const x of [r.name+(r.id===t.seat?' (tu)':''),r.played,r.wins,r.draws,r.losses,r.points])tr.append(el('td','',String(x)));rows.append(tr)}table.append(rows);body.append(table)
   }
   const list=el('div','tournament-list');
   for(const round of [...new Set(t.matches.map(m=>m.round))]){
    list.append(el('h3','',t.format==='league'?'Partides':'Ronda '+round));
    for(const m of t.matches.filter(m=>m.round===round)){
     const p=el('section','panel');p.append(el('strong','',(t.players[m.a]?.name??'Jugador')+' — '+(t.players[m.b]?.name??'Jugador')),el('p','muted',LABELS[m.kind]+' · '+(m.result?m.result.draw?'Taules':'Guanya '+(t.players[m.result.winner!]?.name??'Jugador'):m.active?'En joc':'Pendent')+(m.attempt?' · Reintent '+m.attempt:'')));
     if(eligible(t,m))p.append(button(m.active?'Recuperar partida':'Jugar partida',()=>{
      if(readSession()&&!confirm('Obrir la partida del torneig substituirà la sessió de sala desada. Continuar?'))return;
      void send('tournament_match',{match:m.id})
     },'primary',busy));list.append(p)
    }
   }body.append(list)
  }
  if(t.status!=='playing')actions.append(button('Sortir del torneig',()=>{if(confirm('Vols sortir de la competició?'))void send('tournament_leave')},'',busy))
 }
 stop=()=>{alive=false;ctl.abort();if(timer!==undefined)window.clearInterval(timer)};
 render();void send('health').then(()=>{if(alive&&session)void send('tournament_state')});
 timer=window.setInterval(()=>{if(alive&&!busy&&session)void send('tournament_state',{},true)},1800)
}
