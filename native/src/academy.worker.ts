import {lesson,findTurningPoint,type Exercise} from './coach.js';
import type {BoardKind,GameRecord} from './types.js';
self.addEventListener('message',(event:MessageEvent<{kind:BoardKind;goal:Exercise['goal'];records?:GameRecord[]}>)=>{
 const {kind,goal,records}=event.data;
 try{self.postMessage({exercise:records?findTurningPoint(records,kind):lesson(kind,goal)})}
 catch(e){self.postMessage({error:String(e)})}
});
