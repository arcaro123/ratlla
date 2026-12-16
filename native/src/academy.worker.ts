import {lesson,missed,type Exercise} from './coach.js';
import type {BoardKind,GameRecord} from './types.js';
self.addEventListener('message',(event:MessageEvent<{kind:BoardKind;goal:Exercise['goal'];records?:GameRecord[]}>)=>{
 const {kind,goal,records}=event.data;
 try{const exercise=records?missed(records,kind,goal)??missed(records,kind,goal==='win'?'defend':'win'):lesson(kind,goal);self.postMessage({exercise})}
 catch(e){self.postMessage({error:String(e)})}
});
