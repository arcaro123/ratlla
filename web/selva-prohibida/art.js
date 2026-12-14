/* Scalable original artwork. Forest-floor dioramas, stone machines and coloured relics. */
(function(root){
'use strict';
const P=(d,f,s='none',w=.7)=>'<path d="'+d+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="round"/>';
const E=(x,y,rx,ry,f,o=1)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+f+'" opacity="'+o+'"/>';
const C=(x,y,r,f,s='none')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+f+'" stroke="'+s+'"/>';
const G=(x,y,k,a)=>'<g transform="translate('+x+' '+y+') scale('+k+')">'+a+'</g>';
const f=n=>Math.round(n*10)/10;
const poly=(a,c,s='none')=>P('M'+a.map(q=>q.map(f).join(' ')).join('L')+'Z',c,s);
function rng(n){return ()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/4294967296)}
function foliage(x,y,k,r){
 let a=E(3,3,14,6,'#122c1a',.42);
 for(let i=0;i<11;i++){let ang=i*32.7+r()*8,len=8+r()*10;a+='<g transform="rotate('+f(ang)+')">'+P('M0 0Q'+f(len*.45)+' -7 '+f(len)+' -2Q'+f(len*.6)+' 5 0 0Z',['#244b2c','#416a36','#688c42','#8da74d','#315e39'][i%5],'#294e2a',.35)+P('M0 0Q'+f(len*.55)+' -2 '+f(len)+' -2','none','#b8c17a',.45)+'</g>'}
 return G(x,y,k,a);
}
function fern(x,y,k,r){
 let a=E(3,4,19,6,'#1c3623',.35);for(let i=0;i<6;i++){let ang=-155+i*32;a+='<g transform="rotate('+ang+')">'+P('M0 0Q13 -6 28 -2','none','#93a95b',1.1);for(let j=4;j<27;j+=3){let h=(28-j)*.24+2;a+=P('M'+j+' -2q0 '+(-h)+' 5 '+(-h)+'q-1 '+h+' -5 '+h+'Z',['#5d883e','#739f49','#a7b65b'][i%3])+P('M'+j+' -2q1 '+h+' 5 '+h+'q-1 '+(-h)+' -5 '+(-h)+'Z','#3c713a')}a+='</g>'}return G(x,y,k,a);
}
function tree(x,y,k,r){let a=E(9,4,23,8,'#193326',.46)+P('M-7 5Q-1 -13 -3 -46L6 -46Q4 -18 13 3L6 0 1 7 -3 1Z','#8a7351','#4f5037',1)+P('M0 -43Q3 -15 -3 1','none','#bd9c6a',1.6)+P('M-2 -25l7 -4m-7 14l8 -3','none','#6b5b40',1);
 for(let i=0;i<11;i++){let a1=i*2.39,xx=f(Math.cos(a1)*(8+r()*15)),yy=f(-43+Math.sin(a1)*10-r()*7);a+=foliage(xx,yy,.8+r()*.4,r)}return G(x,y,k,a)}
function rock(x,y,k){return G(x,y,k,E(2,4,15,4,'#203d2a',.4)+poly([[-14,1],[-9,-10],[2,-16],[13,-7],[15,3],[2,8]],'#89937b','#586a58')+poly([[-9,-10],[2,-16],[6,-4],[-14,1]],'#b2b69a')+poly([[6,-4],[13,-7],[15,3],[2,8]],'#5a7060')+P('M-9 -10L6 -4 2 8','none','#6c816b',.7))}
function block(x,y,w,h,d=10){let a=poly([[x,y-h],[x+d,y-h-d*.5],[x+w+d,y-h-d*.5],[x+w,y-h]],'#c5c6a4','#677c68')+poly([[x+w,y-h],[x+w+d,y-h-d*.5],[x+w+d,y-d*.5],[x+w,y]],'#657b6a','#4e6657')+poly([[x,y-h],[x+w,y-h],[x+w,y],[x,y]],'#9ba994','#627765');for(let j=6;j<h;j+=6){a+=P('M'+x+' '+(y-j)+'h'+w,'none','#697e6b',.6);for(let i=7+(j%12);i<w;i+=12)a+=P('M'+(x+i)+' '+(y-j)+'v6','none','#768976',.6)}return a}
function crystal(x,y,k,color){return G(x,y,k,E(0,3,19,6,'#173c38',.4)+block(-13,2,26,8,7)+poly([[-11,-7],[-10,-37],[0,-52],[12,-34],[12,-7],[0,-2]],color,'#b2e9da')+poly([[-10,-37],[0,-52],[0,-23],[-11,-7]],'#d6f7d8')+poly([[0,-52],[12,-34],[12,-7],[0,-23]],'#368976')+poly([[0,-23],[12,-7],[0,-2],[-11,-7]],'#4aa98e')+P('M-7 -32L0 -47M-5 -19L-5 -9','none','#edffe3',1.4))}
function portal(x,y,k,id){let a=E(2,3,40,9,'#172f26',.45)+block(-37,3,66,8,12)+block(-31,-5,13,38,10)+block(18,-5,13,38,10);
 a+=P('M-31 -43Q-31 -70 0 -70Q31 -70 31 -43L18 -43Q18 -55 0 -55Q-18 -55 -18 -43Z','#aebda3','#586f61',1.2)+P('M-28 -44Q-27 -66 0 -66Q26 -65 28 -45','none','#e1dfbe',2)+P('M-21 -48L-11 -56M0 -69V-55M21 -48L11 -56','none','#657d6d',1.4)+P('M-18 -7V-43Q-17 -55 0 -55Q17 -55 18 -43V-7Z','#193c38')+P('M-14 -7V-42Q-13 -50 0 -50Q13 -50 14 -42V-7Z','#37776b')+P('M-10 -25Q0 -38 11 -24Q-2 -12 -10 -25Z','none','#6ac3a1',1.6);
 for(let i=0;i<4;i++){a+=C(-24,-11-i*10,1.7,'#6dc8aa')+C(24,-11-i*10,1.7,'#6dc8aa')}
 return G(x,y,k,a)}
function config(x,y,k,id){let a=E(1,2,37,8,'#19382c',.4)+block(-31,0,56,10,12)+block(-21,-10,38,10,11)+E(0,-25,27,17,'#7b9079')+E(0,-28,24,14,'#b2c1a2')+E(0,-28,16,9,'#2c6e60')+E(0,-29,11,6,'#6fc3a2');
 for(let i=0;i<8;i++){let ang=i*Math.PI/4;a+=C(f(Math.cos(ang)*21),f(-28+Math.sin(ang)*12),2.3,'#d7e3b2','#617d65')}
 a+=P('M-3 -39V-16M-14 -28H14','none','#d5f8c7',1.5)+P('M-19 -5L-9 -10M12 -5L21 -10','none','#bcdbb5',1.5);if(id%2)a+=block(-6,-34,10,22,6)+C(2,-59,5,'#85dbb9');return G(x,y,k,a)}
function nest(x,y,k,r){let a=E(0,0,37,14,'#4e5239')+E(0,-1,30,10,'#20352b');for(let i=0;i<10;i++){let a1=i*Math.PI/5;a+=rock(f(Math.cos(a1)*31),f(Math.sin(a1)*11),.56)}for(let i=0;i<4;i++){let xx=-17+i*11;a+=E(xx,-6+(i%2)*4,6,9,'#d9d3a6')+E(xx-2,-10+(i%2)*4,2,3,'#f2ecd0',.85)}return G(x,y,k,a)}
function workshop(x,y,k){let a=E(2,3,38,9,'#203a30',.4)+block(-30,1,55,33,12)+poly([[-34,-33],[0,-53],[34,-33],[45,-39],[12,-59],[-22,-40]],'#758a7b','#4a6259')+P('M-34 -33L0 -53 34 -33Z','#a1b29a','#5b7265')+P('M-10 -2V-24H8V-2Z','#304d44')+block(18,3,17,12,8)+P('M-26 -21H-15V-11H-26Z','#6ed1b3')+P('M18 -17H27V-9H18Z','#6ed1b3');return G(x,y,k,a)}
function pond(x,y,k,r){let a=E(0,0,42,19,'#9b9d70')+E(0,-1,38,16,'#529d88')+E(-1,-1,32,12,'#2a766d');for(let i=0;i<9;i++)a+=P('M'+f(-27+r()*45)+' '+f(-8+r()*16)+'q5 -2 10 0','none','#a9dbc2',.7);return G(x,y,k,a)}
function terrain(id,open=true){
 const r=rng(731+id*173),key='j'+id+(open?'a':'b'),points=[];
 for(let i=0;i<24;i++){let a=i*Math.PI/12,m=.93+r()*.10;points.push([100+Math.cos(a)*92*m,97+Math.sin(a)*41*m])}
 const coast='M'+points.map(q=>q.map(f).join(' ')).join('L')+'Z',base='M'+points.map(q=>[f(q[0]),f(q[1]+13)].join(' ')).join('L')+'Z';
 let a='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 155"><defs><radialGradient id="'+key+'soil" cx=".28" cy=".2" r=".95"><stop stop-color="#b2b776"/><stop offset=".45" stop-color="#738d4d"/><stop offset="1" stop-color="#385c39"/></radialGradient><clipPath id="'+key+'clip"><path d="'+coast+'"/></clipPath></defs>';
 a+=E(100,140,90,11,'#081d17',.6)+P(base,'#5b6350','#293c30',1.5)+P(coast,'#9d9f72','#546a4f',1.2);
 for(let i=0;i<points.length;i++){let p=points[i],q=points[(i+1)%points.length];if((p[1]+q[1])/2>98)a+=poly([p,q,[q[0],q[1]+12],[p[0],p[1]+12]],['#818772','#a2a386','#6e7c68'][i%3],'#4f6252')}
 a+='<g clip-path="url(#'+key+'clip)"><g transform="translate(100 97) scale(.93 .9) translate(-100 -97)">'+P(coast,'url(#'+key+'soil)')+'</g>';
 for(let i=0;i<230;i++){let x=f(9+r()*182),y=f(57+r()*82),sz=f(.4+r()*2.2);a+=E(x,y,sz,f(sz*.43),['#c8bd80','#254c33','#a2b56c','#426b3e','#879e50'][i%5],.48)}
 a+=P('M47 125Q100 86 155 127','none','#b9ac75',9)+P('M47 125Q100 86 155 127','none','#9b9a65',4)+'</g>';
 a+=tree(37,87,.85,r)+tree(159,88,.87,r)+fern(48,100,.9,r)+rock(151,111,.8);
 if(!open){a+=tree(90,91,1.2,r)+tree(120,98,.97,r)+fern(95,124,1.1,r)+foliage(65,118,1.1,r)}
 else if(id===0){a+=workshop(100,110,.78)+P('M64 113L129 113 142 124 55 124Z','#b2b7a0','#677a67')+P('M94 118H108M101 113V124','none','#f0dfa4',2)}
 else if(id<=4)a+=portal(100,111,.98,id);
 else if(id<=8)a+=crystal(100,111,1.12,['#6dd5ac','#c6d6f3','#e5b971','#a1bfdc'][id-5]);
 else if(id<=12)a+=config(100,110,1,id);
 else if(id<=15)a+=nest(100,110,1,r);
 else if(id<=17)a+=workshop(100,111,.95);
 else if(id===20||id===23){a+=pond(100,113,.94,r);if(id===23)a+=rock(97,75,1.3)+P('M85 62H105Q99 82 106 93L112 108H80L91 92Q92 78 85 62Z','#9edcc7','#5c988b')+P('M94 67Q102 81 96 94L91 105','none','#e0f1cd',2)}
 else if(id===19){a+=pond(100,111,.85,r)+P('M62 112Q100 71 140 112V120Q100 87 62 120Z','#b4a57b','#6c7151',1.2)+P('M72 102L78 111M89 91L94 101M108 90L109 100M126 102L126 113','none','#74694d',2)}
 else if(id===21)a+=block(74,114,42,45,11)+rock(128,115,1)+P('M80 79H110M88 69V112','none','#e0ddba',1.1);
 else a+=fern(80,108,1.25,r)+fern(117,113,1.2,r)+rock(99,101,.85);
 for(let i=0;i<5;i++){a+=foliage(24+i*36,127+r()*5,.48+r()*.25,r)}
 return a+'</svg>';
}
function pawn(color){return '<svg viewBox="0 0 42 57" xmlns="http://www.w3.org/2000/svg">'+E(21,51,17,4,'#081c15',.5)+P('M7 43Q9 38 14 36L16 26Q8 22 9 14Q10 3 21 3Q32 3 33 14Q34 22 26 26L28 36Q35 40 35 49Q21 55 7 49Z',color,'#233c30',1.7)+P('M21 4Q32 5 32 15Q32 22 25 26L28 37Q35 40 35 48Q29 52 21 52L21 43Q29 41 21 38L21 26Q27 21 27 14Q27 6 21 4Z','#17382f') .replace('fill="#17382f"','fill="#17382f" opacity=".24"')+P('M13 16Q12 8 20 7M16 29L13 38','none','#fff6d8',2)+'</svg>'}
root.JungleArt={terrain,pawn};
})(globalThis);