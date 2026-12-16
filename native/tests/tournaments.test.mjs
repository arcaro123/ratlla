import test from 'node:test';
import assert from 'node:assert/strict';
import {validateConfig,validTournamentCode,eligible,champions,matchSession} from '../.test-build/tournaments.js';
const config={format:'league',count:6,games:['chess','c4'],clockMinutes:10,botCount:3};
test('league and elimination formats obey server limits',()=>{
 assert.equal(validateConfig(config),null);
 assert.ok(validateConfig({...config,format:'knockout'}));
 assert.equal(validateConfig({...config,format:'knockout',count:8}),null);
 for(const patch of [{count:1},{count:9},{games:[]},{games:['go','go']},{games:['unknown']},{clockMinutes:3},{botCount:6},{botCount:-1}])assert.ok(validateConfig({...config,...patch}));
});
test('only assigned participant can enter a pending match without overlap',()=>{
 const m={id:1,a:0,b:1,result:null,active:false};
 const t={status:'playing',seat:0,matches:[m]};
 assert.equal(eligible(t,m),true);assert.equal(eligible({...t,seat:2},m),false);
 assert.equal(eligible({...t,status:'finished'},m),false);
 assert.equal(eligible(t,{...m,result:{draw:true}}),false);
 assert.equal(eligible({...t,matches:[m,{id:2,a:1,b:2,active:true,result:null}]},m),false);
});
test('champions use authoritative ids, including tied league leaders',()=>{
 const t={players:[{name:'A'},{name:'B'}],champion:[1,0]};assert.deepEqual(champions(t),['B','A']);assert.deepEqual(champions({...t,champion:0}),['A']);assert.deepEqual(champions({...t,champion:null}),[]);
});
test('validate tournament invitation and match credentials',()=>{
 assert.ok(validTournamentCode('ABCD1234'));assert.ok(!validTournamentCode('ABC123'));
 const s={code:'ABC123',kind:'stratego',token:'a'.repeat(48)};assert.deepEqual(matchSession(s),s);
 assert.throws(()=>matchSession({...s,token:'bad'}));assert.throws(()=>matchSession({...s,kind:'unknown'}));
});
