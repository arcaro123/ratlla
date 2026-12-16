import {reviewDecision} from './training.js';
import {choose} from './ai.js';
import type {Position,Difficulty,Move} from './types.js';
self.addEventListener('message',(event:MessageEvent<{id:number;position:Position;difficulty:Difficulty;review?:{before:Position;played:Move};reviewOnly?:boolean}>)=>{
 const {id,position,difficulty,review,reviewOnly}=event.data;
 try{self.postMessage({id,move:reviewOnly?undefined:choose(position,difficulty),review:review?reviewDecision(review.before,review.played):null})}
 catch(e){self.postMessage({id,error:String(e)})}
});
