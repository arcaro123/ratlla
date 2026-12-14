/* Original painted tabletop dioramas. Deterministic, self-contained SVG assets. */
(function(root){
'use strict';
const old=root.IslandArt;if(!old)return;
const P=(d,f,s='none',w=.7)=>'<path d="'+d+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="round"/>';
const E=(x,y,rx,ry,f,o=1)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+f+'" opacity="'+o+'"/>';
const F=n=>Math.round(n*10)/10;
const poly=(a,f,s='none',w=.6)=>P('M'+a.map(q=>q.map(F).join(' ')).join('L')+'Z',f,s,w);
const rect=(x,y,w,h,f,s='none')=>'<rect x="'+F(x)+'" y="'+F(y)+'" width="'+F(w)+'" height="'+F(h)+'" fill="'+f+'" stroke="'+s+'" stroke-width=".55"/>';
const groups=(x,y,k,a)=>'<g transform="translate('+F(x)+' '+F(y)+') scale('+k+')">'+a+'</g>';
function random(seed){let n=seed>>>0;return ()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/4294967296)}
function rock(x,y,k,r){
 const v=r()*.8+.6, a=[[-13,0],[-10,-9],[-2,-15],[9,-11],[15,-4],[12,3],[-1,6]];
 return groups(x,y,k,E(2,4,16,5,'#24392e',.28)+poly(a,'#8e9280','#5b655b')+poly([a[0],a[1],a[2],[1,-3],a[6]],'#c5c1a8')+poly([a[2],a[3],a[4],[1,-3]],'#a7aa92')+poly([[1,-3],a[4],a[5],a[6]],'#666f63')+P('M-9 -6L-2 -9 1 -3 8 -5M-1 5L1 -3','none','#777e6a',v));
}
function bush(x,y,k,r){let a=E(3,3,11,4,'#293d2d',.3);for(let i=0;i<9;i++){let xx=(r()-.5)*17,yy=(r()-.5)*8,rad=3+r()*3; a+=E(F(xx),F(yy),F(rad),F(rad*.75),['#365e36','#52783d','#6d9049','#8ba85b','#a5b56b'][i%5]);a+=E(F(xx-1),F(yy-1),F(rad*.38),F(rad*.25),'#bacb7f',.48)}return groups(x,y,k,a)}
function palm(x,y,k,r){
 let a=E(7,3,13,4,'#223b2d',.28)+P('M-2 2Q3 -15 -3 -32L0 -33Q9 -13 3 2Z','#9c7951','#5d5a3f',.7)+P('M0 -3Q4 -17 -1 -30','none','#d2ad71',1.2);
 for(let i=0;i<6;i++)a+=P('M'+F(0+i*.3)+' '+(-5-i*4)+'l4 -1','none','#725b3f',.65);
 let leaves='';for(let i=0;i<8;i++){let ang=i*45+8, len=15+r()*8;leaves+='<g transform="rotate('+ang+')">'+P('M0 0Q'+F(len*.42)+' -8 '+F(len)+' 3Q'+F(len*.5)+' -1 0 0Z',['#335b39','#4e793e','#628d47','#8da650'][i%4],'#3d633b',.4)+P('M0 0Q'+F(len*.56)+' 0 '+F(len)+' 3','none','#a9b866',.7);for(let j=5;j<len-2;j+=4)leaves+=P('M'+j+' 0l4 -3','none','#bac57c',.4);leaves+='</g>'}
 return groups(x,y,k,a+'<g transform="translate(-1 -32)">'+leaves+'</g>');
}
function cypress(x,y,k){return groups(x,y,k,E(4,1,7,3,'#253c2e',.3)+rect(-1,-5,3,7,'#806f4c')+P('M0 0Q-10 -4 -6 -20Q-5 -33 0 -43Q8 -30 8 -16Q12 -4 0 0Z','#315d3b','#34553a')+P('M0 -40Q-6 -26 -4 -14Q-6 -5 0 -3Q1 -20 0 -40Z','#688e4c')+P('M3 -28Q8 -13 5 -6','none','#284c35',1.2))}
function wall(x,y,w,h,depth=12){
 let a=poly([[x,y-h],[x+depth,y-h-depth*.55],[x+w+depth,y-h-depth*.55],[x+w,y-h]],'#d2c5a5','#777b68')+poly([[x+w,y-h],[x+w+depth,y-h-depth*.55],[x+w+depth,y-depth*.55],[x+w,y]],'#858b76','#666d5e')+rect(x,y-h,w,h,'#b4b39b','#777d6b');
 for(let j=1;j<h/6;j++){let yy=y-h+j*6;a+=P('M'+x+' '+yy+'h'+w,'none','#858b77',.6)+P('M'+(x+w)+' '+yy+'l'+depth+' '+(-depth*.55),'none','#666e60',.6);for(let xx=x+5+(j%2)*4;xx<x+w-2;xx+=10)a+=P('M'+xx+' '+yy+'v-6','none','#89907b',.5)}
 return a+P('M'+x+' '+(y-h)+'h'+w,'none','#e3d8b8',1.1)
}
function column(x,y,h){return E(x+4,y,7,2.4,'#334638',.24)+rect(x-1,y-2,12,3,'#979a82','#687564')+rect(x,y-h,9,h-2,'#c7c1a5','#747e6d')+rect(x+6,y-h,3,h-2,'#8d9480')+P('M'+(x+2)+' '+(y-h+2)+'v'+(h-5),'none','#eee0bf',1.4)+rect(x-2,y-h-3,13,4,'#d7c8a9','#818471')}
function temple(x,y,k,variant=0){let a=E(1,3,44,11,'#293d30',.28)+poly([[-39,1],[28,1],[45,-8],[-22,-8]],'#827f69','#646e5d')+poly([[-36,-2],[28,-2],[41,-10],[-24,-10]],'#c2b79a')+poly([[-32,-7],[25,-7],[37,-14],[-20,-14]],'#d2c4a4')+wall(-25,-13,49,32,14)+rect(-8,-37,17,24,'#35483f','#777e68')+rect(-6,-35,3,22,'#788675');
 for(let i=0;i<4;i++)a+=column(-30+i*18,-10,31);
 a+=poly([[-35,-43],[4,-65],[36,-43]],'#d9c8a5','#7c806d')+poly([[4,-65],[19,-73],[51,-51],[36,-43]],'#969b82','#747d6a')+poly([[-25,-45],[4,-60],[26,-45]],'#a5a58b')+rect(-35,-43,71,4,'#baa98b','#7b806b')+P('M-30 -4H29M-32 0H29','none','#e7d5ad',.8);
 if(variant)a+=P('M-27 -40q-6 10 1 17m3 -11l7 3M32 -36q-4 14 -1 22','none','#6f904b',2.2);
 return groups(x,y,k,a)}
function tower(x,y,k,lighthouse=false){let a=E(4,1,23,7,'#2c3b32',.3)+wall(-14,-3,26,lighthouse?44:57,11);
 if(lighthouse)a+=wall(-17,-47,32,9,11)+rect(-11,-65,22,18,'#d6c6a0','#6d8175')+rect(-8,-62,16,12,'#e8c673','#85784f')+P('M-3 -63v15M4 -63v15','none','#8d8167',1)+poly([[-18,-65],[4,-82],[23,-65]],'#a4694b','#675f4a')+poly([[4,-82],[16,-87],[34,-71],[23,-65]],'#755c45');
 else a+=wall(-17,-60,32,6,12)+rect(-13,-70,8,10,'#b9b8a1','#7d8372')+rect(7,-70,8,10,'#b9b8a1','#7d8372');
 a+=rect(-5,-33,8,11,'#324d48')+rect(-4,-13,9,10,'#485c4d');return groups(x,y,k,a)}
function arch(x,y,k){let a=E(3,3,37,8,'#2d4235',.25)+P('M-30 0V-33Q-30 -58 0 -58Q30 -58 30 -33V0H15V-32Q15 -43 0 -43Q-15 -43 -15 -32V0Z','#b7b69c','#657467',1)+P('M15 -32Q15 -43 0 -43Q-15 -43 -15 -32V0H-7V-30Q-7 -37 3 -37Q15 -37 15 -28Z','#718579')+poly([[30,0],[39,-5],[39,-37],[30,-33]],'#7d8c77','#687968')+P('M-29 -14H-15M15 -14H30M-29 -27H-15M15 -27H30M-23 -48L-13 -39M0 -57V-43M23 -48L13 -39','none','#7a8571',1.1)+P('M-26 -34Q-26 -53 -2 -54','none','#dfd8b6',1.3);return groups(x,y,k,a)}
function obelisk(x,y,k){return groups(x,y,k,E(5,2,23,6,'#233c31',.3)+poly([[-19,0],[14,0],[26,-7],[-7,-7]],'#a9a78d')+poly([[-12,-5],[-8,-53],[0,-68],[0,-5]],'#d2c9ab','#848b77')+poly([[0,-5],[0,-68],[10,-53],[14,-5]],'#919a88','#677c70')+P('M-7 -45L-4 -13M5 -48L9 -10','none','#a5ae97',1))}
function pool(x,y,k,r){let a=E(0,0,45,19,'#9b9b76')+E(0,-1,40,16,'#68a8a2')+E(-3,-1,33,12,'#327e8d')+E(-8,-3,22,8,'#549da3');for(let i=0;i<6;i++){let xx=-28+r()*55,yy=-9+r()*15;a+=P('M'+F(xx)+' '+F(yy)+'q6 -3 11 0','none','#c1e0cf',.8)}return groups(x,y,k,a)}
function terrain(id){
 if(!Number.isInteger(id)||id<0||id>23)return '';
 const r=random(9347+id*1973),key='paint'+id,desert=id===17||id===10||id===11,wet=[0,4,9,12,13,14,16,19,21,22].includes(id), soil=desert?'#bb9c62':wet?'#78976a':'#879951';
 const pts=[];for(let i=0;i<28;i++){let t=i*Math.PI/14,rad=.91+r()*.13;pts.push([90+Math.cos(t)*77*rad,77+Math.sin(t)*32*rad])}
 let coast='M'+pts.map(q=>q.map(F).join(' ')).join('L')+'Z',side='M'+pts.map(q=>[F(q[0]),F(q[1]+11)].join(' ')).join('L')+'Z';
 let a='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 134" aria-hidden="true"><defs><radialGradient id="'+key+'g" cx=".28" cy=".2" r=".95"><stop stop-color="'+(desert?'#e1c98d':'#b0be79')+'"/><stop offset=".55" stop-color="'+soil+'"/><stop offset="1" stop-color="'+(desert?'#93784c':'#526f48')+'"/></radialGradient><clipPath id="'+key+'c"><path d="'+coast+'"/></clipPath></defs>';
 a+=E(92,112,78,15,'#143742',.27)+P(side,'#726e54','#4b5748',1)+P(coast,'#cbb887','#9b9873',1.1);
 // The stone retaining edge is built from individually shaded irregular blocks.
 for(let i=0;i<pts.length;i++){const p=pts[i],q=pts[(i+1)%pts.length];if((p[1]+q[1])/2<73)continue;const y=9+r()*3;a+=poly([p,q,[q[0],q[1]+y],[p[0],p[1]+y]],['#96896b','#b0a080','#8c856d','#a69876'][i%4],'#5e6555',.7)+P('M'+F(p[0]+1)+' '+F(p[1]+2)+'L'+F(q[0]-1)+' '+F(q[1]+2),'none','#d2c49b',.8)}
 a+='<g clip-path="url(#'+key+'c)"><g transform="translate(90 77) scale(.91 .86) translate(-90 -77)">'+P(coast,'url(#'+key+'g)')+'</g>';
 for(let i=0;i<190;i++){let x=15+r()*150,y=47+r()*59,w=.4+r()*2.2;a+=E(F(x),F(y),F(w),F(w*.39),i%4===0?'#ead6a1':i%3===0?'#3e6342':i%2===0?'#879655':'#b2ad70',.36+r()*.23)}
 a+='</g>';
 // Back scenery drawn before the landmark; no rectangular backgrounds.
 const barren=[4,7,8,10,11,17,22].includes(id);
 if(!barren){a+=palm(33,70,.63,r)+cypress(142,71,.56)+bush(45,76,.7,r)}
 switch(id){
 case 0:a+=pool(86,83,.92,r)+poly([[55,78],[112,78],[128,105],[43,105]],'#ad9064','#776c50')+P('M56 84H116M51 92H121M47 100H126','none','#796b50',1.4)+P('M80 44V79L109 77Z','#eee5c8','#6f8372',1)+P('M80 44V82','none','#796b50',1.7);break;
 case 1:a+=rock(48,85,1.1,r)+arch(89,86,.88)+rock(132,88,.8,r);break;
 case 2:a+=tower(87,92,.98)+rock(52,88,.8,r)+rock(130,92,.7,r);break;
 case 3:for(let i=0;i<8;i++)a+=palm(36+i*15,65+(i%3)*9,.62+r()*.24,r);a+=P('M70 105Q112 90 91 69','none','#c4b786',7)+bush(49,98,.85,r);break;
 case 4:a+=pool(90,91,.88,r);for(let i=0;i<7;i++)a+=rock(47+i*13,77-Math.sin(i*Math.PI/6)*27,1.35,r);a+=P('M55 89Q55 48 90 41Q125 48 125 89Q90 98 55 89Z','#68786f','#50675e',1)+P('M66 89Q67 60 90 56Q114 61 114 89Z','#213f49')+P('M75 89Q89 81 105 89','none','#7fcbce',2)+rock(53,92,.85,r)+rock(130,92,.9,r);break;
 case 5:a+=temple(89,92,.85,1)+column(35,91,26)+column(140,90,27);break;
 case 6:a+=temple(89,90,.98,1)+palm(35,89,.7,r)+palm(144,93,.7,r);break;
 case 7:a+=rock(50,87,1.25,r)+obelisk(88,91,.8)+rock(128,91,1.15,r);break;
 case 8:a+=obelisk(90,90,1.04)+rock(57,92,.6,r)+rock(123,91,.5,r);break;
 case 9:a+=pool(90,82,1.25,r)+P('M37 78Q90 16 143 78V87Q90 39 37 87Z','#b9b59b','#6d8374',1.1)+P('M37 77Q90 20 143 77','none','#e2d6ad',2)+P('M49 66l0 13M65 49l0 15M90 39v14M115 49v15M132 65v13','none','#78877a',2)+rock(41,90,.6,r)+rock(139,91,.6,r);break;
 case 10:a+=poly([[31,99],[66,51],[81,30],[101,32],[120,56],[150,99]],'#876651','#5f5545')+poly([[31,99],[81,30],[87,78],[73,100]],'#b38b63')+poly([[81,30],[101,32],[150,99],[87,78]],'#715644')+P('M81 30L101 32 91 40 77 37Z','#4a4940')+P('M90 38Q74 55 89 71L110 102H90L76 76Q62 55 90 38Z','#dc7138','#f4ac52',1.6)+P('M86 46Q75 59 86 70L100 99','none','#f8ca6c',1.8)+E(93,20,10,7,'#c1bba2',.55)+E(101,12,13,7,'#d4c9b0',.38);break;
 case 11:a+=wall(56,94,58,40,16)+poly([[51,54],[84,29],[119,54]],'#c3a382','#846d54')+P('M72 94V73Q85 51 98 73V94Z','#4c4a3c')+P('M77 91Q69 82 85 67Q82 82 93 86Q92 95 84 96Z','#eead58')+rock(43,94,.6,r);break;
 case 12:a+=pool(90,84,1.13,r)+E(90,83,27,12,'#40878e')+P('M90 45Q73 67 90 82Q107 67 90 45Z','#b0d7cf','#5d9fa1',1)+P('M85 62q-4 10 3 14','none','#e3f0d7',1.6);break;
 case 13:a+=pool(90,91,1.2,r)+temple(90,87,.9,1)+rock(43,93,.55,r);break;
 case 14:a+=pool(88,85,1.2,r)+palm(34,80,.7,r)+P('M68 35q8 -7 16 0q8 -7 16 0M115 29q6 -5 12 0q6 -5 12 0','none','#e1e4cc',1.3);break;
 case 15:a+=wall(54,94,62,31,10)+P('M50 63Q52 23 85 23Q118 23 120 63Z','#98b4a9','#5f796f',1.2)+P('M85 24V63M60 39Q85 32 110 39','none','#617f78',1)+P('M85 41L112 10','none','#d3c5a0',4);break;
 case 16:a+=pool(90,94,.9,r)+rock(59,73,1.6,r)+rock(103,74,1.9,r)+P('M76 37H99Q91 57 97 70L111 95Q85 103 69 95L81 69Q86 56 76 37Z','#a0d4cd','#578e90',1)+P('M83 40Q93 58 86 75L79 92M94 41Q88 58 93 73L103 92','none','#e4eee0',2)+palm(39,85,.7,r);break;
 case 17:a+=poly([[42,96],[89,34],[135,96],[90,110]],'#b9a16d','#897a54')+poly([[42,96],[89,34],[90,110]],'#d5bc83')+poly([[89,34],[135,96],[90,110]],'#9c865a')+P('M51 86L90 99 128 86M60 74L90 85 119 74M69 62L90 71 110 62M78 50L90 56 101 50','none','#9c8b62',1);break;
 case 18:a+=temple(88,91,.95)+rect(72,68,31,15,'#807d62')+P('M77 69V82M84 69V82M94 69V82','none','#c9b58e',3);break;
 case 19:a+=P('M102 48Q40 64 79 78Q121 91 58 104L94 111Q147 92 103 78Q65 65 127 51Z','#609d9b','#9fc3b0',1)+P('M100 54Q61 66 86 77T80 105','none','#d0e3ce',1.3)+palm(36,86,.72,r)+rock(131,91,.7,r);break;
 case 20:a+=arch(90,91,1)+column(45,91,30)+column(135,91,30)+E(90,40,10,10,'#e3c47b');break;
 case 21:a+=tower(90,91,.95,true)+rock(50,93,.95,r)+rock(130,93,.85,r);break;
 case 22:a+=pool(98,92,.8,r)+rock(49,82,1.8,r)+rock(77,66,2.4,r)+rock(105,79,1.8,r)+rock(125,94,.95,r);break;
 case 23:a+=E(90,89,46,16,'#b2b39a')+E(90,88,35,12,'#7c927a')+E(90,88,18,8,'#b7bca0')+column(47,93,30)+column(127,93,30)+rock(69,94,.6,r)+rock(111,94,.6,r);break;
 }
 // Small foreground details integrate every landmark into the terrain.
 if(![0,10,12,17,19].includes(id)){a+=bush(34,99,.58,r)+bush(145,99,.55,r)}
 for(let i=0;i<4;i++)a+=rock(35+i*35,105-r()*5,.22+r()*.14,r);
 return a+'</svg>';
}
// Keep familiar icons and classical pawns, replace terrain only.
root.IslandArt={...old,terrain};
})(globalThis);