import {choose} from './ai.js';
import type {Position,Difficulty} from './types.js';
self.addEventListener('message',(event:MessageEvent<{id:number;position:Position;difficulty:Difficulty}>)=>{
 const {id,position,difficulty}=event.data;
 try{self.postMessage({id,move:choose(position,difficulty)})}
 catch(e){self.postMessage({id,error:String(e)})}
});
