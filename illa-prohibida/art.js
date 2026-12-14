/* Original vector illustrations, no external resources. */
(function(root){
'use strict';
const palettes=[
['#d8be82','#527d76','#2d554a','#b79a61'],['#e1cfa0','#7eaaa9','#537c72','#c4b989'],['#d1c6a9','#879a94','#475e58','#a29b84'],['#b8cc91','#669176','#365c43','#8ca05a'],['#95c9d0','#517d91','#30495e','#8dabb0'],['#d8b8b8','#776e8a','#454b69','#c9adae'],['#b5ce92','#6f986b','#38573b','#b2b17c'],['#e0cba3','#879985','#596b5c','#b9ac8b'],['#dbe6dd','#90b7c8','#5a7e93','#d2d6c6'],['#dde2bf','#8fb6b5','#537c85','#c2b992'],['#eeb47b','#aa6853','#69483e','#c69162'],['#e8c19a','#b68460','#6b5043','#b7a185'],['#b8e3d8','#5aa8b2','#376e81','#97d4c7'],['#c4e3db','#689fab','#426f83','#9dc6bf'],['#f2d69f','#7dadae','#466f70','#c8b880'],['#c3d6c8','#829a9f','#4b626e','#b6c8bd'],['#bfdbad','#6ca397','#386b62','#9ab37f'],['#eed5a2','#c0a376','#826d51','#ddbe86'],['#d8cbb2','#8a9585','#536859','#aa9a7a'],['#c5d5d0','#7c9d9e','#496e75','#91aaa4'],['#f2d4a0','#bfa477','#747553','#d8bc82'],['#d4dfcb','#82a6a7','#456c77','#b4c6b7'],['#cbd7d1','#8aa9ac','#526b75','#a6b6ac'],['#e3ceae','#8a9b79','#526e57','#c2b58d']];
const poly=(points,fill,stroke='#344f46',w=1)=>'<polygon points="'+points+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" stroke-linejoin="round"/>';
const path=(d,fill,stroke='none',w=1)=>'<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"/>';
const rect=(x,y,w,h,fill,stroke='none',r=1)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'" stroke="'+stroke+'"/>';
const circle=(x,y,r,fill,stroke='none')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" stroke="'+stroke+'"/>';
function tree(x,y,k=1){return '<g transform="translate('+x+' '+y+') scale('+k+')">'+path('M0 23 Q3 9 0 0 L4 0 Q7 11 5 24Z','#74573e')+path('M2 3 Q-19 -9 -24 7 Q-9 4 2 7 Q-11 0 -12 20 Q0 9 3 6 Q17 1 24 10 Q22 -9 3 3 Q15 -15 5 -19 Q-3 -10 2 3Z','#386f4b','#325745')+path('M2 4Q-7 -5 -18 3 M4 3Q13 -2 19 5 M4 4L-7 14','none','#81a263',1.4)+'</g>'}
function pine(x,y,k=1){return '<g transform="translate('+x+' '+y+') scale('+k+')">'+rect(-2,8,4,16,'#7c6347')+poly('0,-17 -12,6 -7,5 -17,19 17,19 7,5 12,6','#315e4c')+path('M0 -12L-7 6H0L-10 15','none','#78a16e',2)+'</g>'}
function pillar(x,y,h=37){return rect(x,y,10,h,'#b8b3a0','#635f52')+rect(x-2,y-2,14,5,'#dcd0b6','#777365')+rect(x-2,y+h-4,14,5,'#888879','#635f52')+path('M'+(x+3)+' '+(y+5)+'v'+(h-10),'none','#e1d6b7',1.5)}
function temple(x=41,y=27,w=78){return '<g transform="translate('+x+' '+y+') scale('+w/78+')">'+poly('0,60 78,60 88,68 -10,68','#777e68')+poly('6,50 72,50 82,60 -4,60','#c7b79a')+rect(12,18,54,34,'#788476','#565e53')+rect(31,28,17,26,'#2d4d47')+pillar(14,18,35)+pillar(54,18,35)+poly('0,18 39,-5 78,18','#cdbb98','#6f7866')+poly('12,15 39,1 65,15','#8c9a7f')+circle(39,10,5,'#e1c785')+'</g>'}
function arch(x=47,y=33){return '<g transform="translate('+x+' '+y+')">'+path('M0 61V21Q0 0 27 0Q54 0 54 21V61H41V24Q41 13 27 13Q13 13 13 24V61Z','#b7b7a2','#586c61',1.5)+path('M3 19L13 24M17 3L22 15M36 3L32 14M51 18L41 24M0 39H13M41 39H54','none','#6d796a',2)+'</g>'}
function tower(x,y,h=72){return '<g transform="translate('+x+' '+y+')">'+rect(0,0,35,h,'#a9b0a2','#5c726b')+poly('0,0 35,0 29,-9 6,-9','#d1d1b7')+rect(10,12,11,15,'#395a5b','none',5)+rect(13,h-19,10,19,'#405e5b','none',4)+path('M2 35H33M2 49H33M18 35V49','none','#6c857b',1.5)+'</g>'}
function rocks(x,y){return poly((x-19)+','+(y+8)+' '+(x-12)+','+(y-12)+' '+(x+4)+','+(y-18)+' '+(x+17)+','+(y-2)+' '+(x+15)+','+(y+9),'#84978f')+poly((x-12)+','+(y-12)+' '+(x+4)+','+(y-18)+' '+(x+1)+','+(y+1)+' '+(x-19)+','+(y+8),'#b2bcb0')}
function scenic(id){
 const p=palettes[id];if(!p)return '';
 const [sky,hill,shadow,land]=p, gid='s'+id;
 let a='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="'+gid+'" x2="0" y2="1"><stop stop-color="'+sky+'"/><stop offset="1" stop-color="'+hill+'"/></linearGradient></defs>'+rect(0,0,160,120,'url(#'+gid+')')+circle(124,20,13,'#fff1c1')+path('M0 66L19 48L42 61L72 25L104 56L135 38L160 56V100H0Z',hill)+path('M0 83L28 63L49 77L74 57L107 72L141 58L160 73V120H0Z',shadow)+path('M0 103Q35 72 76 86Q114 72 160 99V120H0Z',land);
 switch(id){
 case 0:a+=path('M0 90Q60 76 160 91V120H0Z','#478b99')+poly('49,83 105,83 129,120 29,120','#b29463','#7b664b')+path('M50 89H107M43 99H114M35 111H122','none','#776447',2)+[44,111].map(x=>rect(x,72,5,40,'#655943')).join('')+path('M70 55L70 79L98 79Z','#f1e4c4','#516c61')+tree(23,67,.7);break;
 case 1:a+=poly('0,115 23,66 55,42 89,60 112,104 160,120',land)+arch(62,23)+path('M13 38Q42 20 61 39M94 15Q118 7 147 22','none','#f8eaca',2);break;
 case 2:a+=tower(61,21,76)+rocks(31,92)+rocks(127,101)+pine(143,77,.7);break;
 case 3:a+=tree(21,62,1.3)+tree(120,54,1.5)+tree(65,36,1.1)+path('M50 120Q100 88 75 58','none','#c9bd85',8)+circle(80,61,6,'#dfce8e');break;
 case 4:a+=path('M9 112Q4 19 75 17Q148 7 155 112Z','#586b78','#3c5262',2)+path('M30 112Q27 40 77 37Q129 36 135 112Z','#203e53')+path('M42 110L52 83 63 108 80 66 91 109 111 82 126 112Z','#73b6c0','#b3e1df',1)+path('M0 113Q65 103 160 115V120H0Z','#397f94');break;
 case 5:a+=circle(80,32,20,'#ede1cf')+circle(89,26,19,'#948ca0')+temple(45,48,70)+pillar(14,48,45)+pillar(133,48,45);break;
 case 6:a+=temple(40,20,80)+tree(17,58,.95)+tree(140,67,1)+path('M52 87Q42 105 27 116M108 87Q117 107 141 116','none','#53774c',5);break;
 case 7:a+=rocks(41,86)+rocks(120,90)+poly('64,99 70,37 82,23 95,40 102,99','#aab4a0')+path('M82 34V87M70 49L91 49','none','#d8cf9d',3)+pine(18,70,.8);break;
 case 8:a+=poly('68,96 72,31 81,14 91,31 96,96','#d4e0db','#688493')+poly('81,14 91,31 96,96 81,87','#8da9af')+path('M21 45Q48 28 59 42M102 39Q127 25 153 38','none','#f2f1e2',3)+rect(61,94,42,7,'#a8babc');break;
 case 9:a+=path('M0 75H35L62 95 102 95 128 74H160V120H0Z','#3c7183')+path('M22 69Q80 13 138 69V79Q80 35 22 79Z','#c7c7ab','#6f8d86',2)+[33,57,81,105,129].map((x,i)=>rect(x,62-Math.sin(i*Math.PI/4)*21,4,16,'#8e9c8c')).join('');break;
 case 10:a+=poly('9,106 56,35 70,26 91,33 150,106','#795744','#624439')+poly('56,35 70,26 91,33 78,47','#4c4943')+path('M77 40Q61 66 90 85L114 120H86L64 88Q46 66 77 40Z','#eb9456','#f5bd71',2)+circle(71,13,9,'#dec1a1');break;
 case 11:a+=rect(43,50,73,54,'#a18c75','#665f52')+poly('37,51 80,20 122,51','#c6a486')+path('M61 103V76Q80 47 99 76V103Z','#594639','#70513d')+path('M70 97Q61 86 79 65Q75 84 90 87Q96 100 80 102Z','#f9b760')+pillar(45,52,47)+pillar(104,52,47);break;
 case 12:a+=circle(80,86,33,'#87c6c7','#c4ded0')+circle(80,83,23,'#4e9eaf','#e0e1c6')+path('M80 53Q62 71 80 82Q99 70 80 53Z','#d4eee1')+path('M18 104Q12 79 26 84M26 104Q45 74 40 64M135 105Q148 80 139 70','none','#d6b5a3',4);break;
 case 13:a+=temple(34,28,91)+path('M0 94Q35 86 80 94T160 94V120H0Z','#4d9aa8')+path('M4 104Q35 98 62 104T119 104T160 104','none','#a9d8d1',2);break;
 case 14:a+=path('M0 79Q61 60 160 87V120H0Z','#5496a0')+path('M0 103Q35 75 67 86Q34 100 25 120H0Z',land)+tree(19,65,.8)+[0,1,2].map(i=>path('M'+(57+i*28)+' '+(33+i%2*8)+'q7 -7 14 0q7 -7 14 0','none','#384c4e',2)).join('');break;
 case 15:a+=rect(43,63,74,40,'#a9b5a8','#687c78')+path('M40 64Q41 24 80 24Q119 24 120 64Z','#a7c7c3','#526e73',2)+path('M80 26V64M53 37Q65 34 80 38T107 37','none','#719b9d',2)+rect(71,75,18,28,'#496766')+path('M81 43L105 16','none','#dfcfaa',5);break;
 case 16:a+=path('M55 32H99L107 99H42Z','#8ea8a0')+path('M70 34Q77 55 65 71L57 103H100L88 69Q98 52 85 34Z','#c1e1dc')+path('M75 41Q85 61 73 83','none','#f1f5db',3)+tree(23,60,.95)+tree(137,58,.9)+path('M0 109Q76 92 160 108V120H0Z','#599d9c');break;
 case 17:a+=path('M0 88Q38 36 82 83T160 84V120H0Z','#cfac73')+path('M0 113Q58 72 108 106T160 99V120H0Z','#eed29a')+poly('62,91 89,34 115,91','#a99d76')+path('M75 68H104M69 80H109','none','#d0b988',2);break;
 case 18:a+=temple(31,26,95)+rect(59,60,44,32,'#6b796b')+[0,1,2].map(i=>rect(62+i*13,62,9,24,['#af9874','#d4c399','#aeb6a1'][i],'#53665b')).join('')+pine(142,78,.75);break;
 case 19:a+=path('M93 50Q26 65 75 80Q125 100 44 120H113Q152 96 104 79Q52 65 120 54Z','#609da9')+path('M14 46Q64 37 108 46M30 55Q79 48 150 56','none','#d9e4dc',4)+pine(19,68,.8)+pine(141,77,.75);break;
 case 20:a+=arch(53,34)+circle(80,33,14,'#f3d28b','#b6a36f')+path('M80 12V5M60 18L53 11M100 18L107 11','none','#f6e2b4',2)+pillar(20,54,42)+pillar(129,54,42);break;
 case 21:a+=tower(63,35,69)+rect(60,22,41,17,'#ebe5c7','#6b918c')+poly('57,22 81,8 104,22','#a9775e')+path('M101 26L160 11V45Z','#e7e5b1')+path('M0 112H160V120H0Z','#53949c');break;
 case 22:a+=poly('0,52 49,36 99,43 133,62 102,85 111,120H0','#a0ada5','#647d78')+path('M0 65L49 52 100 57 112 74 81 99 88 120','none','#d2d2b7',4)+path('M112 82L160 71V120H111Z','#4e889d')+pine(29,34,.75);break;
 case 23:a+=poly('14,99 80,49 146,99 80,118','#b5b39a')+path('M14 99L146 99M80 49V118M42 77L117 112M116 77L42 112','none','#748c7f',1.5)+pillar(30,38,47)+pillar(119,38,47)+circle(80,83,16,'#91a798','#536f62')+circle(80,83,8,'#d9c68d');break;
 }
 return a+'<path d="M0 119H160" stroke="#264b48" stroke-width="2"/></svg>';
}
function relic(kind){
 let a='';switch(kind){
 case 'Terra':a=poly('30,6 49,20 45,45 30,55 15,45 11,20','#719868','#426b50',1.5)+poly('30,6 30,55 15,45 11,20','#a8c68a')+poly('30,6 49,20 30,27 11,20','#dce9b4')+path('M30 27V55','none','#ebedc4',1.4);break;
 case 'Aire':a=path('M10 40Q52 52 49 18Q44 3 30 12Q18 23 37 29Q44 28 42 21','none','#88b7d0',8)+path('M8 48Q26 56 50 42M13 29Q25 23 35 30','none','#d5ecf1',3);break;
 case 'Foc':a=path('M31 4Q42 18 35 24Q51 19 53 36Q53 55 30 56Q7 56 9 38Q11 25 24 17Q21 27 27 30Q35 22 31 4Z','#d88d58','#9d503b',1.5)+path('M30 26Q42 39 36 48Q30 56 22 47Q19 37 30 26Z','#f7d38a');break;
 case 'Aigua':a=path('M30 5Q13 27 11 37Q8 55 30 56Q52 55 49 37Q47 27 30 5Z','#6eafcd','#3c7895',1.5)+path('M22 26Q12 43 23 48','none','#d9f4f3',4)+path('M30 47Q42 43 43 34','none','#9edcde',2);break;
 case 'Sacs':a=path('M19 11L41 11 38 20Q53 36 49 48Q43 56 17 55Q5 47 12 34L22 20Z','#c7ac74','#8d7449',2)+path('M21 20H39M15 39Q30 33 46 39','none','#8d7449',2)+path('M19 13L26 19M41 13L35 19','none','#e4d3a6',2);break;
 case 'Helicòpter':a=path('M11 30Q15 20 30 23Q44 24 46 34L56 30V38L41 42H18Q9 39 11 30Z','#6c9b9d','#385d67',1.5)+path('M22 25Q18 28 18 33H32L30 25Z','#d2e8e4')+path('M28 22V12M7 12H49M18 43V49H43M40 42V49','none','#415c62',3);break;
 }return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 60" aria-hidden="true">'+a+'</svg>';
}
function portrait(role,color){
 const hats=['M8 23L13 12 31 12 37 23 42 25H3Z','M7 24Q5 8 23 8Q39 8 39 24Z','M9 22Q9 9 23 9Q38 9 38 22L33 27 13 27Z','M8 20Q10 10 23 10Q36 10 39 20L30 22H8Z','M8 26Q8 9 23 9Q38 9 38 26V39H8Z','M6 22L15 10H32L40 22 43 25H3Z'];
 return '<svg viewBox="0 0 46 50" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'+rect(0,0,46,50,'#28454d','none',6)+path('M4 50V45Q8 36 23 36Q39 36 42 45V50Z',color)+path('M17 33V40L23 45 29 40V33Z','#bd8b69')+path('M12 21Q10 11 23 11Q36 11 34 21V28Q32 37 23 38Q14 37 12 28Z','#dfb28a','#8e6e5d')+path(hats[role]||hats[0],color,'#354e4f',1.5)+circle(18,26,1.3,'#334747')+circle(28,26,1.3,'#334747')+path('M20 32Q23 34 26 32','none','#946a56',1.2)+(role===4?rect(10,22,26,7,'#a7dce0','#355b65',3):role===2?path('M10 20H36','none','#d9e3dd',3):'')+'</svg>';
}
// Sculpted wooden pawn, kept independent of scene scale and readable by color.
function pawn(color){
 return '<svg viewBox="0 0 42 57" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><ellipse cx="22" cy="52" rx="18" ry="4" fill="#06151b" opacity=".56"/><path d="M7 43 Q8 38 14 36 L16 26 Q8 22 9 14 Q10 3 21 3 Q32 3 33 14 Q34 22 26 26 L28 36 Q34 38 35 43 L35 49 Q21 56 7 49Z" fill="'+color+'" stroke="#192e32" stroke-width="1.8"/><path d="M21 4 Q32 5 32 15 Q32 22 25 26 L28 37 Q35 40 35 48 Q29 52 21 52 L21 43 Q29 41 21 38 L21 26 Q27 21 27 14 Q27 6 21 4Z" fill="#1b2533" opacity=".24"/><path d="M7 43 Q21 49 35 43 V49 Q21 56 7 49Z" fill="#192b32" opacity=".25"/><path d="M13 16 Q12 8 20 7 M16 29 L13 38 Q10 41 12 43" fill="none" stroke="#fff4d8" stroke-opacity=".65" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="18" cy="11" rx="4" ry="2.5" fill="#fff" opacity=".35"/></svg>';
}
function terrain(id){
 const p=palettes[id];if(!p)return '';
 const [sky,hill,shadow,land]=p, key='isle'+id;
 let n=(id+1)*3571;const rand=()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296};
 const pts=[];for(let i=0;i<32;i++){const a=i*Math.PI/16,rad=.91+rand()*.16;pts.push([80+Math.cos(a)*72*rad,65+Math.sin(a)*31*rad])}
 const coast=pts.map((q,i)=>(i?'L':'M')+q.map(v=>v.toFixed(1)).join(' ')).join('')+'Z';
 const side=pts.map((q,i)=>(i?'L':'M')+q[0].toFixed(1)+' '+(q[1]+11).toFixed(1)).join('')+'Z';
 let a='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120" aria-hidden="true"><defs>'+
 '<linearGradient id="'+key+'rock" x1="0" y1="0" x2=".15" y2="1"><stop stop-color="#ab9e80"/><stop offset=".45" stop-color="#716d59"/><stop offset="1" stop-color="#3c4842"/></linearGradient>'+
 '<radialGradient id="'+key+'earth" cx=".28" cy=".2" r=".95"><stop stop-color="'+sky+'"/><stop offset=".43" stop-color="'+hill+'"/><stop offset="1" stop-color="'+shadow+'"/></radialGradient>'+
 '<linearGradient id="'+key+'sand" x2=".6" y2="1"><stop stop-color="#f0d7a1"/><stop offset=".55" stop-color="'+land+'"/><stop offset="1" stop-color="#8f8b65"/></linearGradient>'+
 '<clipPath id="'+key+'clip"><path d="'+coast+'"/></clipPath>'+
 '<clipPath id="'+key+'side"><path d="'+side+'"/></clipPath></defs>';
 a+='<ellipse cx="80" cy="93" rx="74" ry="19" fill="#122d3b" opacity=".27"/>';
 a+='<path d="'+side+'" fill="url(#'+key+'rock)" stroke="#343e38" stroke-width="1"/>';
 // Stone strata and irregular cracks on the raised cliff.
 a+='<g clip-path="url(#'+key+'side)">';
 for(let i=0;i<46;i++){let x=10+rand()*140,y=77+rand()*35,dy=2+rand()*7;a+=path('M'+x.toFixed(1)+' '+y.toFixed(1)+'l'+(rand()*9-4).toFixed(1)+' '+dy.toFixed(1)+' '+(rand()*9-4).toFixed(1)+' '+(1+rand()*4).toFixed(1),'none',i%3===0?'#aaa187':'#4b5148',.6+rand()*.7)}
 a+='</g><path d="'+coast+'" fill="url(#'+key+'sand)" stroke="#c5bd92" stroke-width="1.2"/>';
 a+='<g clip-path="url(#'+key+'clip)"><g transform="translate(80 65) scale(.91 .89) translate(-80 -65)"><path d="'+coast+'" fill="url(#'+key+'earth)" stroke="#777c54" stroke-width="1.4"/></g>';
 // Fine organic foliage and weathered ground texture, deterministic per location.
 for(let i=0;i<115;i++){
  const x=10+rand()*140,y=32+rand()*66,w=.4+rand()*2.2,hh=.25+rand()*1.1;
  const col=i%5===0?sky:i%3===0?land:i%3===1?shadow:'#526c4b';
  a+='<ellipse cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" rx="'+w.toFixed(1)+'" ry="'+hh.toFixed(1)+'" fill="'+col+'" opacity="'+(.25+rand()*.38).toFixed(2)+'"/>';
 }
 // Coastal foam and small light-colored pebbles.
 for(let i=0;i<19;i++){const q=pts[(i*7)%pts.length],x=80+(q[0]-80)*.93,y=65+(q[1]-65)*.93;a+=path('M'+(x-1.6).toFixed(1)+' '+y.toFixed(1)+'l3 -1','none','#f5e1b5',.65)}
 a+='</g>';
 // Preserve the individually drawn landmarks, without their rectangular sky.
 let source=scenic(id),marker=path('M0 103Q35 72 76 86Q114 72 160 99V120H0Z',land),pos=source.indexOf(marker);
 let details=pos<0?'':source.slice(pos+marker.length,source.lastIndexOf('<path d="M0 119H160"'));
 const clip=key+'details';
 a+='<defs><clipPath id="'+clip+'"><path d="M6 0H154V72L138 85 104 96 55 94 18 82 6 69Z"/></clipPath></defs>';
 a+='<ellipse cx="81" cy="81" rx="37" ry="9" fill="#263e35" opacity=".2"/><g clip-path="url(#'+clip+')" transform="translate(12 -3) scale(.85 .88)">'+details+'</g>';
 // Organic bushes and tree shadows in the foreground, without hiding landmarks.
 if(![0,4,10,11,12,13,14,16,19,21].includes(id)){
  for(let i=0;i<5;i++){let x=i%2?124+rand()*13:19+rand()*15,y=64+rand()*17,r=2+rand()*3;a+='<ellipse cx="'+(x+2).toFixed(1)+'" cy="'+(y+2).toFixed(1)+'" rx="'+(r+1).toFixed(1)+'" ry="2" fill="#293d31" opacity=".4"/>'+circle(x.toFixed(1),y.toFixed(1),r.toFixed(1),'#40644a')+circle((x-1).toFixed(1),(y-1).toFixed(1),(r*.55).toFixed(1),'#92a56a')}
 }
 return a+'</svg>';
}
root.IslandArt={scenic,terrain,relic,portrait,pawn};
})(globalThis);