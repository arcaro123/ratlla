/* Original vector illustrations, no external resources. */
(function(root){
'use strict';
const palettes=[
['#d8be82','#527d76','#2d554a','#b79a61'],['#e1cfa0','#7eaaa9','#537c72','#c4b989'],['#d1c6a9','#879a94','#475e58','#a29b84'],['#b8cc91','#669176','#365c43','#8ca05a'],['#95c9d0','#517d91','#30495e','#8dabb0'],['#d8b8b8','#776e8a','#454b69','#c9adae'],['#b5ce92','#6f986b','#38573b','#b2b17c'],['#e0cba3','#879985','#596b5c','#b9ac8b'],['#dbe6dd','#90b7c8','#5a7e93','#d2d6c6'],['#dde2bf','#8fb6b5','#537c85','#c2b992'],['#eeb47b','#aa6853','#69483e','#c69162'],['#e8c19a','#b68460','#6b5043','#b7a185'],['#b8e3d8','#5aa8b2','#376e81','#97d4c7'],['#c4e3db','#689fab','#426f83','#9dc6bf'],['#f2d69f','#7dadae','#466f70','#c8b880'],['#c3d6c8','#829a9f','#4b626e','#b6c8bd'],['#bfdbad','#6ca397','#386b62','#9ab37f'],['#eed5a2','#c0a376','#826d51','#ddbe86'],['#d8cbb2','#8a9585','#536859','#aa9a7a'],['#c5d5d0','#7c9d9e','#496e75','#91aaa4'],['#f2d4a0','#bfa477','#747553','#d8bc82'],['#d4dfcb','#82a6a7','#456c77','#b4c6b7'],['#cbd7d1','#8aa9ac','#526b75','#a6b6ac'],['#e3ceae','#8a9b79','#526e57','#c2b58d']];
const poly=(points,fill,stroke='#344f46',w=1)=>'<polygon points="'+points+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" stroke-linejoin="round"/>';
const path=(d,fill,stroke='none',w=1)=>'<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"/>';
const rect=(x,y,w,h,fill,stroke='none',r=1)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'" stroke="'+stroke+'"/>';
const circle=(x,y,r,fill,stroke='none')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" stroke="'+stroke+'"/>';
// Hand-painted board-game style: restrained shadows, natural silhouettes and stone textures.
function tree(x,y,k=1){
 let a='<g transform="translate('+x+' '+y+') scale('+k+')"><ellipse cx="9" cy="24" rx="14" ry="3" fill="#243f35" opacity=".27"/>';
 a+=path('M0 24Q4 14 0 0L4 -1Q8 11 5 24Z','#8a7353','#524e37',.7)+path('M2 5Q5 16 2 22','none','#c0a27a',1.2)+path('M1 9L5 8M2 14L6 13M1 19L5 18','none','#625e43',.8);
 for(const [angle,len,shade] of [[-84,22,'#345e40'],[-48,24,'#477b48'],[-15,22,'#6a9752'],[23,24,'#477a43'],[65,22,'#325d42'],[116,19,'#537f49'],[166,20,'#709950']]){
  a+='<g transform="translate(2 2) rotate('+angle+')">'+path('M0 0Q'+(len*.45)+' -9 '+len+' 3Q'+(len*.57)+' -1 0 0Z',shade,'#395e3c',.4)+path('M0 0Q'+(len*.55)+' 2 '+len+' 3','none','#a0af69',.7);
  for(let i=4;i<len-3;i+=4)a+=path('M'+i+' 1l4 -3','none','#bed08b',.5);
  a+='</g>'
 }
 return a+circle(2,2,2.4,'#897a44')+'</g>';
}
function pine(x,y,k=1){return '<g transform="translate('+x+' '+y+') scale('+k+')"><ellipse cx="4" cy="23" rx="12" ry="3" fill="#2f4639" opacity=".3"/>'+rect(-2,8,4,16,'#7c6347')+poly('0,-19 -11,2 -7,1 -15,12 -9,11 -18,21 17,21 8,11 13,12 7,1 11,2','#315e4c')+poly('0,-17 -9,2 0,-1 -12,12 0,7 -14,20 0,16','#719465','none')+path('M2 -9L8 4M3 4L12 14M2 13L10 19','none','#244b3b',1)+'</g>'}
function pillar(x,y,h=37){return rect(x,y,10,h,'#b8b3a0','#635f52')+rect(x+7,y,3,h,'#858a7a')+rect(x-2,y-2,14,5,'#dcd0b6','#777365')+rect(x-2,y+h-4,14,5,'#888879','#635f52')+path('M'+(x+3)+' '+(y+5)+'v'+(h-10),'none','#e1d6b7',1.5)+path('M'+x+' '+(y+h*.45)+'h10','none','#777b6b',.6)}
function temple(x=41,y=27,w=78){
 let a='<g transform="translate('+x+' '+y+') scale('+w/78+')">'+poly('0,60 78,60 88,68 -10,68','#777e68')+poly('6,50 72,50 82,60 -4,60','#c7b79a')+poly('66,18 78,22 78,51 66,54','#5f6e5e')+rect(12,18,54,34,'#9b9f88','#565e53');
 for(let i=0;i<4;i++){const y=24+i*7;a+=path('M13 '+y+'H66M'+(20+i%2*9)+' '+(y-5)+'v5M'+(45+i%2*8)+' '+(y-5)+'v5','none','#666e60',.65)}
 a+=rect(31,28,17,26,'#2d4d47')+rect(33,30,3,23,'#536c58')+pillar(14,18,35)+pillar(54,18,35)+poly('0,18 39,-5 78,18','#cdbb98','#6f7866')+poly('39,-5 78,18 87,22 48,-1','#9d997e')+poly('12,15 39,1 65,15','#8c9a7f')+circle(39,10,5,'#e1c785')+path('M0 57H78M-4 64H82','none','#e4d7ae',1.2)+path('M5 22q3 10 0 19m2-10l5 4M70 27q-4 15 3 21','none','#698447',2.2);
 return a+'</g>'
}
function arch(x=47,y=33){return '<g transform="translate('+x+' '+y+')">'+path('M0 61V21Q0 0 27 0Q54 0 54 21V61H41V24Q41 13 27 13Q13 13 13 24V61Z','#b7b7a2','#586c61',1.5)+path('M41 24Q41 13 27 13Q13 13 13 24V61H18V25Q18 19 27 18Q35 18 36 25V61H41Z','#687d70')+path('M3 19L13 24M17 3L22 15M36 3L32 14M51 18L41 24M0 39H13M41 39H54M0 53H13M41 53H54','none','#6d796a',1.3)+path('M4 13Q15 1 27 3M5 27V36M46 27V36','none','#ded6b7',1.4)+'</g>'}
function tower(x,y,h=72){let a='<g transform="translate('+x+' '+y+')">'+poly('35,0 46,-5 46,'+(h-4)+' 35,'+h,'#64776b')+rect(0,0,35,h,'#a9b0a2','#5c726b')+poly('0,0 35,0 46,-5 29,-9 6,-9','#d1d1b7');for(let i=8;i<h-4;i+=10)a+=path('M2 '+i+'H33M'+(i%20===8?11:23)+' '+(i-8)+'v8','none','#7b8a7f',.75);return a+rect(10,12,11,15,'#395a5b','none',5)+rect(13,h-19,10,19,'#405e5b','none',4)+path('M3 4V'+(h-4),'none','#e2dfc5',1.5)+'</g>'}
function rocks(x,y){return poly((x-19)+','+(y+8)+' '+(x-12)+','+(y-12)+' '+(x+4)+','+(y-18)+' '+(x+17)+','+(y-2)+' '+(x+15)+','+(y+9),'#84978f')+poly((x-12)+','+(y-12)+' '+(x+4)+','+(y-18)+' '+(x+1)+','+(y+1)+' '+(x-19)+','+(y+8),'#b2bcb0')+poly((x+4)+','+(y-18)+' '+(x+17)+','+(y-2)+' '+(x+15)+','+(y+9)+' '+(x+1)+','+(y+1),'#667e73')+path('M'+(x-10)+' '+(y-8)+'l8 3 -3 8','none','#778c7d',1)}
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
 let a='<ellipse cx="30" cy="53" rx="22" ry="3" fill="#213b3d" opacity=".18"/>';
 switch(kind){
 case 'Terra':a+=poly('8,37 15,21 30,9 46,18 54,36 45,50 27,55 10,48','#8b7955','#625a43',1)+poly('15,21 30,9 38,24 26,38 8,37','#c9b481')+poly('38,24 46,18 54,36 45,50 26,38','#776b50')+poly('15,21 30,9 46,18 38,24','#dbc795')+path('M16 24l9 5 -4 10 9 10M38 24l-3 10 10 3','none','#514c39',1.2)+path('M11 45l8 -2M33 51l9 -3','none','#c9b68a',1.2);break;
 case 'Aire':a+=path('M10 48Q24 35 46 8Q56 24 40 38Q25 47 10 48Z','#f0ead5','#899f9c',1)+path('M10 53Q25 37 46 8M22 40L16 32M28 34L22 23M34 28L29 17M28 34L40 34M34 27L48 25','none','#8dacae',1.2)+path('M3 23Q12 17 20 21M36 48Q48 42 57 45','none','#679fb6',2);break;
 case 'Foc':a+=path('M30 4Q45 18 37 25Q50 20 53 37Q56 55 30 55Q7 55 9 38Q10 26 23 16Q20 26 27 31Q35 20 30 4Z','#c46b42','#9b5039',1)+path('M30 15Q37 28 33 33Q44 26 46 39Q47 51 30 53Q15 52 16 40Q16 32 23 28Q23 38 29 38Z','#f0a350')+path('M30 32Q39 42 35 49Q30 54 24 48Q20 42 30 32Z','#ffe0a0')+circle(9,18,1.7,'#e49c5a')+circle(48,12,1.5,'#d68c4e');break;
 case 'Aigua':a+=path('M30 5Q11 30 10 40Q9 55 30 56Q51 56 50 40Q49 30 30 5Z','#4a91b1','#366e88',1.2)+path('M30 9Q14 31 14 40Q14 50 27 52Q20 46 23 34Z','#83c5d5')+path('M31 13Q49 35 46 44Q44 51 32 53Q39 47 39 39Z','#39799b')+path('M22 27Q16 40 20 45','none','#e0f6ef',3)+path('M29 52Q42 47 43 41','none','#aee0e2',1.5);break;
 case 'Sacs':{
 function sack(x,y,w,h){return '<g transform="translate('+x+' '+y+') scale('+w/34+' '+h/18+')">'+path('M3 3Q16 -1 31 3L34 7Q35 14 29 17Q14 20 2 15Q-2 9 3 3Z','#b39b6e','#796746',1)+path('M3 4Q16 0 30 4Q16 9 3 7Z','#dac697')+path('M2 13Q16 18 31 13M4 6L2 12M29 5L32 11','none','#8c774f',.8)+'</g>'}
 a+=sack(4,34,32,18)+sack(26,35,30,18)+sack(16,21,32,18)+sack(7,11,29,17);break}
 case 'Helicòpter':a+=path('M6 31Q10 21 24 21Q37 20 42 31L56 25L58 29L44 39L39 43H18Q6 42 6 31Z','#809797','#37595f',1.2)+path('M11 30Q13 24 23 24L28 34H10Z','#c5e1e2','#66878d',.7)+path('M26 24L32 25Q37 27 39 34H31Z','#b0d1d4')+path('M12 38H40L37 42H18Z','#47686c')+path('M25 21V12M4 11H48M16 43V49H42M38 43V49M55 22V33','none','#3d5153',2.2)+path('M13 46H46','none','#c8cfbe',1.1);break;
 }return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 60" aria-hidden="true">'+a+'</svg>';
}
function portrait(role,color){
 const hats=['M8 23L13 12 31 12 37 23 42 25H3Z','M7 24Q5 8 23 8Q39 8 39 24Z','M9 22Q9 9 23 9Q38 9 38 22L33 27 13 27Z','M8 20Q10 10 23 10Q36 10 39 20L30 22H8Z','M8 26Q8 9 23 9Q38 9 38 26V39H8Z','M6 22L15 10H32L40 22 43 25H3Z'];
 return '<svg viewBox="0 0 46 50" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'+rect(0,0,46,50,'#28454d','none',6)+path('M4 50V45Q8 36 23 36Q39 36 42 45V50Z',color)+path('M17 33V40L23 45 29 40V33Z','#bd8b69')+path('M12 21Q10 11 23 11Q36 11 34 21V28Q32 37 23 38Q14 37 12 28Z','#dfb28a','#8e6e5d')+path(hats[role]||hats[0],color,'#354e4f',1.5)+circle(18,26,1.3,'#334747')+circle(28,26,1.3,'#334747')+path('M20 32Q23 34 26 32','none','#946a56',1.2)+(role===4?rect(10,22,26,7,'#a7dce0','#355b65',3):role===2?path('M10 20H36','none','#d9e3dd',3):'')+'</svg>';
}
// Sculpted wooden pawn, kept independent of scene scale and readable by color.
function pawn(color){
 return '<svg viewBox="0 0 42 57" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><ellipse cx="22" cy="52" rx="18" ry="4" fill="#06151b" opacity=".56"/><path d="M7 43 Q8 38 14 36 L16 26 Q8 22 9 14 Q10 3 21 3 Q32 3 33 14 Q34 22 26 26 L28 36 Q34 38 35 43 L35 49 Q21 56 7 49Z" fill="'+color+'" stroke="#192e32" stroke-width="1.8"/><path d="M21 4 Q32 5 32 15 Q32 22 25 26 L28 37 Q35 40 35 48 Q29 52 21 52 L21 43 Q29 41 21 38 L21 26 Q27 21 27 14 Q27 6 21 4Z" fill="#1b2533" opacity=".24"/><path d="M7 43 Q21 49 35 43 V49 Q21 56 7 49Z" fill="#192b32" opacity=".25"/><path d="M13 16 Q12 8 20 7 M16 29 L13 38 Q10 41 12 43" fill="none" stroke="#fff4d8" stroke-opacity=".65" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="18" cy="11" rx="4" ry="2.5" fill="#fff" opacity=".35"/><path d="M9 46Q21 51 33 46" fill="none" stroke="#fff4d8" stroke-opacity=".27" stroke-width="1"/></svg>';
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
 a+='<ellipse cx="80" cy="93" rx="74" ry="19" fill="#122d3b" opacity=".27"/><ellipse cx="80" cy="91" rx="73" ry="18" fill="none" stroke="#92d1cf" stroke-opacity=".36" stroke-width="2"/>';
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
 for(let i=0;i<12;i++){const q=pts[(i*3)%pts.length],x=80+(q[0]-80)*.89,y=65+(q[1]-65)*.85;a+=path('M'+x.toFixed(1)+' '+y.toFixed(1)+'q-3 -5 -5 -6m5 6q3 -6 5 -8m-5 8v-6','none',i%2?'#8ca263':'#54764d',.9)}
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