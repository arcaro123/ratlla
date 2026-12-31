import {bot,type QState,type QDifficulty} from './quoridor.js';
self.addEventListener('message',(event:MessageEvent<{state:QState;level:QDifficulty}>)=>{
 const {state,level}=event.data;
 try{self.postMessage({action:bot(state,level)})}
 catch{self.postMessage({error:true})}
});
