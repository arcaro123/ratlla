/* Painted scenery and original ancient machinery for the jungle expansion.
   The images are separate from rules, pieces and creature counts. */
(function(root){
'use strict';
const map=['forest','sunArch','arch','grove','arch','plaza','grove','forest','plaza','plaza','monolith','plaza','plaza','forest','cliffs','forest','library','plaza','cliffs','plaza','cliffs','grove','cave','cave'];
const hidden=['forest','river','waterfall','cliffs'];
const palette=['#8fe8a3','#8ed8eb','#ffc66b','#bfaaf5'];
const P=(d,f,s='none',w=1)=>'<path d="'+d+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="round"/>';
const E=(x,y,rx,ry,f,s='none',w=1)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'"/>';
const C=(x,y,r,f,s='none',w=1)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+w+'"/>';
const group=(x,y,a)=>'<g transform="translate('+x+' '+y+')">'+a+'</g>';
const svg=(body,defs='')=>'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 160" aria-hidden="true"><defs>'+
'<linearGradient id="stone" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#f0ddaa"/><stop offset=".38" stop-color="#b6a879"/><stop offset=".7" stop-color="#796c48"/><stop offset="1" stop-color="#4d513c"/></linearGradient>'+
'<linearGradient id="metal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ced0ad"/><stop offset=".2" stop-color="#778875"/><stop offset=".42" stop-color="#d0c695"/><stop offset=".62" stop-color="#617566"/><stop offset="1" stop-color="#283d38"/></linearGradient>'+
'<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f3d9a0"/><stop offset=".45" stop-color="#c1a168"/><stop offset="1" stop-color="#6e603e"/></linearGradient>'+
'<radialGradient id="dark"><stop stop-color="#536553"/><stop offset=".7" stop-color="#263d33"/><stop offset="1" stop-color="#142d27"/></radialGradient>'+
'<radialGradient id="shadow"><stop stop-color="#0b241c" stop-opacity=".85"/><stop offset="1" stop-color="#0b241c" stop-opacity="0"/></radialGradient>'+
'<radialGradient id="aura"><stop stop-color="#f5ffb4" stop-opacity=".7"/><stop offset=".35" stop-color="#a8e8bc" stop-opacity=".45"/><stop offset="1" stop-color="#5abcb1" stop-opacity="0"/></radialGradient>'+
'<filter id="glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="3"/></filter>'+defs+'</defs>'+body+'</svg>';
function plate(x,y,r=1){return '<g transform="translate('+x+' '+y+') scale('+r+')">'+E(0,8,50,13,'url(#shadow)')+P('M-42 -9Q0 -32 42 -9V5Q0 28 -42 5Z','url(#stone)','#4c5844',1.8)+E(0,-9,42,19,'url(#stone)','#e1d3a6',1.4)+E(0,-9,32,14,'#5e6f56','#6b6549',1.4)+E(0,-10,28,12,'url(#dark)','#b9ac7e',1)+P('M-42 -6Q0 15 42 -6','none','#f0d9a5',1.2)+P('M-32 5l1 7m13 -2l1 6m14 -4v6m14 -7v6m13 -9v7','none','#505c46',1.5)+'</g>'}
function runes(x,y,r,c){let a='';for(let i=0;i<12;i++){const t=i*Math.PI/6,xx=x+Math.cos(t)*r,yy=y+Math.sin(t)*r*.44;a+=C(xx.toFixed(2),yy.toFixed(2),i%3===0?2:1.3,c)}return a}
function crystal(x,y,c,broken=false){
 const defs='<linearGradient id="gem" x1="0" y1="0" x2=".9" y2=".8"><stop stop-color="#eaffd7"/><stop offset=".3" stop-color="'+c+'"/><stop offset="1" stop-color="#254f46"/></linearGradient>';
 let a=plate(x,y,.76);
 if(!broken){a+=E(x,y-25,35,43,'url(#aura)')+group(x,y-9,P('M-16 -5L-20 -37 -5 -63 5 -67 21 -34 17 -8 2 0Z','url(#gem)','#c7edce',1.4)+P('M-5 -63L5 -67 2 -33 -16 -5 -20 -37Z','#e7ffcf99')+P('M5 -67L21 -34 17 -8 2 -33Z','#314f6c88')+P('M2 -33L17 -8 2 0 -16 -5Z','#5cc39c88')+P('M-15 -36L-5 -58M-11 -30L-11 -17M7 -62L14 -37','none','#f8ffde',1.8)+P('M-28 1L-30 -17 -20 -28 -14 -12 -15 3Z',c,'#d7e5b3',1)+P('M22 1L21 -18 31 -26 36 -8 31 4Z',c,'#d7e5b3',1))+E(x,y-12,20,5,'#c4f8ac80')+runes(x,y-7,29,c)}
 else{a+=group(x,y-8,P('M-22 2L-25 -18 -14 -26 -4 -9 3 2Z','#828f81','#c6c7ad',1.4)+P('M5 3L6 -16 16 -34 24 -13 26 1Z','#61776e','#a6b0a1',1.4)+P('M-11 -17L-8 -10 -16 -5M16 -29L14 -17 22 -13','none','#343e39',2)+P('M-2 0L4 -9 10 -1Z','#95aa9a'))}
 return svg(a,defs)
}
function machine(id){
 const col=id<=12?'#9aeac4':id<=15?'#c5a6fa':id<=18?'#f7ad65':'#96eaff';
 let a=plate(100,111,1.04)+E(100,91,40,27,'url(#aura)')+runes(100,102,31,col);
 if(id<=12){ // Configurator: mechanical ring, central stone spindle and four directional keys.
  a+=E(100,91,33,16,'url(#gold)','#e8d7a4',1.4)+E(100,91,26,12,'url(#dark)','#9aa389',1.8)+E(100,91,17,7,'#5f8974','#ceebc8',1)+P('M83 91H117M100 83V99','none',col,1.8);
  a+=P('M93 89V62L100 56 107 62V89Z','url(#metal)','#b8c5a4')+P('M93 62L100 56 107 62 100 69Z','url(#gold)','#d5d9b2')+C(100,59,3,col);
  for(let i=0;i<4;i++){const ang=i*Math.PI/2,xx=100+Math.cos(ang)*31,yy=91+Math.sin(ang)*14;a+=group(xx,yy,P('M-5 -3H5V3H-5Z','url(#metal)','#c8cfad')+P('M-2 0L0 -2 2 0 0 2Z',col))}
 }else if(id<=15){ // Impulsor: twin field emitters and a luminous central core.
  for(const x of [70,130]){
   a+=group(x,96,E(0,3,13,6,'url(#shadow)')+P('M-9 0V-29L0 -36 9 -29V0Z','url(#metal)','#b3ac90',1.2)+P('M-9 -29L0 -36 9 -29 0 -24Z','url(#gold)')+E(0,-26,10,8,'url(#dark)','#cb9fda',1.7)+C(0,-26,4,col)+P('M-5 -18L-5 -4M5 -18V-4','none','#9e8d70',1.5));
  }
  a+=E(100,74,25,18,'#c4a4ff33')+P('M80 71Q100 44 120 71Q100 96 80 71Z','none',col,2.4)+P('M88 71Q100 54 112 71Q100 87 88 71Z','none','#e5d7ff',1.5)+C(100,71,6,'#ebd7ff')+P('M81 91L90 99H110L119 91','none',col,2);
 }else if(id===17||id===18){ // Desintegrator: amber reactor with reinforced casing.
  a+=P('M72 102V78L83 65H117L128 78V102L100 114Z','url(#metal)','#b9b08a',1.5)+P('M72 78L83 65H117L128 78L100 89Z','url(#gold)','#d4c591')+P('M87 80V52L100 44 113 52V80Z','url(#metal)','#bfc1a3',1.4)+E(100,52,13,7,'#403e2b','#d1b17e',1.4)+E(100,52,8,4,col)+P('M89 59H111M89 66H111M89 73H111','none','#c68149',2)+P('M85 92L100 99 115 92','none','#ffc26c',2.4)+P('M76 85l9 5m30 0l9 -5','none','#f0d5a5',1.6)+E(100,55,26,20,'#ffc17532');
 }else{ // Electrifier: a visibly distinct pair of blue pylons.
  for(const x of [74,126])a+=group(x,99,P('M-8 1V-45L0 -51 8 -45V1Z','url(#metal)','#cbd4c8',1.4)+P('M-8 -45L0 -51 8 -45 0 -40Z','url(#gold)')+C(0,-52,10,'#7be0ff44')+C(0,-52,6,'#b5f5ff','#e1ffff',1.2)+P('M-5 -30L5 -30M-5 -20L5 -20M-5 -10L5 -10','none','#a9d8e0',1.7));
  const bolt='M74 47L86 58 93 42 100 64 109 46 116 58 126 47';
  a+=P(bolt,'none','#71e2ff',7).replace('/>',' filter="url(#glow)"/>')+P(bolt,'none','#defbff',2.3)+E(100,101,20,8,'#71d8ed75')+P('M88 100H112M100 93V107','none','#c6fbff',1.6);
 }
 return svg(a)
}
function camp(){
 const defs='<linearGradient id="roof" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#f8eaca"/><stop offset=".38" stop-color="#d8d1b3"/><stop offset=".72" stop-color="#909982"/><stop offset="1" stop-color="#53665a"/></linearGradient><linearGradient id="wall" x1="0" y1="0" x2="1" y2=".6"><stop stop-color="#adbaa0"/><stop offset=".48" stop-color="#d3cfaa"/><stop offset="1" stop-color="#566c60"/></linearGradient><linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#d4fff0"/><stop offset=".2" stop-color="#8fdfcb"/><stop offset=".65" stop-color="#357e79"/><stop offset="1" stop-color="#143f42"/></linearGradient><linearGradient id="door" x1="0" y1="0" x2=".7" y2="1"><stop stop-color="#566e63"/><stop offset="1" stop-color="#183932"/></linearGradient>';
 let a=E(100,126,56,11,'url(#shadow)')+plate(100,117,1.02);
 // Octagonal shelter, solid base, separate panelled front and shaded flank.
 a+=P('M49 105L49 78 66 66 132 66 151 78 151 105 136 120 65 120Z','#35483c','#293b31',1.8);
 a+=P('M49 78L66 86V110L49 100Z','#7c8f76','#3d5646',1.2)+P('M66 86H134V115H66Z','url(#wall)','#536653',1.3)+P('M134 86L151 78V100L134 115Z','#5c7869','#384e44',1.3);
 a+=P('M48 78L58 65 76 48 124 48 143 65 152 78 134 88H66Z','url(#roof)','#445a4d',1.5);
 a+=P('M58 65L76 48H124L143 65 128 72H72Z','#c6cfb0','#737f6a',1.1)+P('M48 78L58 65 72 72 66 88Z','#a0ac90','#657661',1)+P('M143 65L152 78 134 88 128 72Z','#6e8373','#536a5b',1.1)+P('M72 72H128L134 88H66Z','url(#roof)','#687766',1.1);
 // Roof cladding and fasteners.
 for(const d of ['M78 50L73 65','M90 49L87 64','M110 49L113 64','M122 50L127 65','M79 73L76 86','M91 73L90 86','M109 73L110 86','M121 73L124 86'])a+=P(d,'none','#687c6e',.8);
 a+=P('M68 87H132','none','#ffdc91',2.4)+P('M50 78L65 86M135 86L150 78','none','#d8bc78',1.7);
 // Panoramic windows with reflections and copper-gold bezels.
 for(const x of [70,112]){
 a+=group(x,92,P('M0 0H19V18H0Z','#3c5a4d','#bda875',2)+P('M2 2H17V16H2Z','url(#glass)','#193e3c',.8)+P('M3 3L10 3 3 12ZM8 16L17 5V11L13 16Z','#d4fff04b')+P('M10 2V16','none','#506d5e',1)+P('M2 14H17','none','#b8f5d2',.7));
 }
 a+=P('M91 116V91L95 87H105L109 91V116Z','url(#gold)','#485748',1.2)+P('M93 115V92L97 89H103L107 92V115Z','url(#door)','#203c35',1)+P('M100 92V115','none','#b0c6a9',.8)+P('M96 98L104 98 100 104Z','#9bf4d5','#d1ffea',.7);
 a+=P('M51 83L63 88V101L51 95Z','url(#glass)','#c7b784',1.6)+P('M137 88L149 83V95L137 101Z','url(#glass)','#b9ac79',1.3);
 // Entry stairs, illuminated panels and two bollards.
 for(let i=0;i<4;i++){const y=116+i*3,x=86-i*2;a+=P('M'+x+' '+y+'H'+(200-x)+'L'+(202-x)+' '+(y+2)+'H'+(x-2)+'Z','url(#stone)','#455d4c',.7)+P('M96 '+(y+1)+'H104','none','#8ee9ce',1.1)}
 for(const x of [81,119])a+=group(x,112,P('M-3 6V-7L0 -10 3 -7V6Z','url(#metal)','#4c5c48',.8)+P('M-2 -6H2V-1H-2Z','#ffe4a0','#fff2c3',.6));
 // Rooftop ventilation, antenna and expedition pennant.
 a+=E(100,49,20,7,'url(#metal)','#dfd1a1',1.2)+P('M80 49V45Q100 36 120 45V49Q100 58 80 49Z','url(#metal)','#5b6b57',1)+E(100,44,20,7,'url(#gold)','#ded2a0',1)+E(100,44,14,4,'#366657','#a7ecd0',1.4)+E(100,44,7,2.4,'#9fddbc');
 a+=P('M100 43V15','none','#c9b57a',2)+C(100,14,2,'#f3d9a1','#7e7654',.6)+P('M101 17Q110 13 119 18L126 16 122 22 126 26Q113 23 101 27Z','#e7d8aa','#8f8967',.7)+P('M110 18L114 23H106Z','#4a8874')+P('M132 64V42','none','#9db09d',1.5)+C(132,41,2,'#b3f4db','#637f6c',.8)+P('M139 68V54','none','#a9b5a0',1.1)+C(139,53,1.6,'#ffd898');
 // Small surface details, moss around the foundation and walkway.
 for(const [x,y] of [[53,103],[57,106],[62,111],[138,109],[143,105],[147,100],[65,119],[133,119]]){a+=E(x,y,4.6,2.2,'#426447')+E(x-1,y-1,2.6,1.3,'#8eaa65')}
 for(const [x,y] of [[71,83],[83,83],[117,83],[129,83],[60,73],[140,73],[70,113],[130,113]])a+=C(x,y,.8,'#e1d7b6','#657964',.4);
 return svg(a,defs)
}
function workshop(){let a=plate(100,111,.9)+P('M66 103V65L100 47 135 65V103L100 119Z','url(#stone)','#c8c0a1',1.2)+P('M66 65L100 47 135 65 100 82Z','url(#metal)','#e0d2a2',1.4)+P('M79 104V77L97 85V113Z','#243b34','#a7b29b')+P('M109 87L124 80V100L109 106Z','#8db6a0','#d3e2be',1.2)+P('M75 68L100 56 125 68M100 56V74','none','#d5dfbb',2)+P('M66 93L79 99M100 96L135 80','none','#7a856f',1.2)+P('M135 105L147 98 157 104 144 114Z','url(#gold)','#99966f')+P('M135 105V115L144 121 144 114Z','#7e7450')+P('M144 114L157 104V115L144 121Z','#5c604b');return svg(a)}
function portalEffect(id){
 const col=['#c9ef9c','#9ad9ef','#b3e4a0','#c7b9f4'][id-1]||'#b9efb2';
 // A faint arc and particles, keeping the original painted arch visible.
 return svg(E(100,80,30,40,'url(#aura)')+P('M81 102V77Q81 53 100 53Q119 53 119 77V102','none',col,2.4)+P('M87 99V79Q87 64 100 64Q113 64 113 79V99','none','#e5ffe5',.9)+P('M89 88Q100 72 112 87M94 93Q108 84 103 75','none',col,1.1)+C(90,75,1.5,'#fff6d0')+C(109,86,1.8,col)+C(98,66,1.4,col));
}
const overlays={};
function overlay(id){if(id in overlays)return overlays[id];let a='';if(id===0)a=camp();else if(id>=1&&id<=4)a=portalEffect(id);else if(id<=8)a=crystal(100,111,palette[id-5]);else if(id===16)a=workshop();else if(id===20||id===21)a=crystal(100,111,'#9baba0',true);else if(id<=19)a=machine(id);
 return overlays[id]=a?'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(a):''
}
function scene(id,open,variant=0){const textures=root.JungleScenery||{},k=open?map[id]:hidden[Math.abs(variant)%hidden.length];return {src:textures[k]||'',overlay:open?overlay(id):'',kind:k}}
function gear(name){
 let a='';switch(name){
 case 'Farmaciola':a=P('M52 119V59L75 41H125L148 59V119Z','url(#stone)','#c8c9a5',3)+P('M52 59L75 41H125L148 59 100 78Z','url(#metal)','#f0e2b6',2)+P('M82 42V32H118V42','none','#b8cbb1',5)+P('M91 81H109V94H122V111H109V124H91V111H78V94H91Z','#b85d52','#ffd7b1',1.5);break;
 case 'Tallador':a=P('M75 119L126 39 139 47 100 113Z','url(#metal)','#dce5bc',2)+P('M57 64L117 112 109 126 48 78Z','url(#gold)','#e5d3aa',2)+C(98,94,10,'url(#metal)','#e5dbb2',2)+C(98,94,4,'#314b40');break;
 case 'Repel·lent':a=P('M79 125V59L89 46H111L121 59V125Z','url(#metal)','#c7d8b7',2)+E(100,60,21,8,'url(#gold)','#d1dcae')+P('M90 46V30H118L128 39H110V46Z','url(#gold)','#c8c6a0',2)+P('M85 79H115V108H85Z','#426e59','#b6ddb7')+P('M91 95L100 85 109 95 100 104Z','#e4df93');break;
 case 'Bateria':a=P('M73 119V50L86 39H114L127 50V119Z','url(#metal)','#c4d6af',2)+P('M88 39V30H112V39Z','url(#gold)','#e2d3a0')+P('M82 61H118V106H82Z','#274e45','#c7e0b0')+P('M104 66L89 87H101L96 101 113 80H101Z','#c9efa2','#f1f8ca');break;
 case 'Propulsor':a=P('M78 103L82 51Q100 20 118 51L122 103 100 117Z','url(#metal)','#e1d9a9',2)+P('M84 88L64 105 82 110ZM116 88L136 105 118 110Z','url(#gold)','#b1c2a2',1.5)+C(100,67,13,'#6da9a0','#dce7bf',2)+P('M91 117L100 141 109 117Z','#f4be75','#ffe6ab',1.2);break;
 case 'Escut':a=P('M100 31L141 50V89Q140 113 100 132Q60 113 59 89V50Z','url(#metal)','#d5dcb4',2.5)+P('M100 43L131 58V88Q130 107 100 120Q70 107 69 88V58Z','#42695c','#a0c8aa',2)+P('M100 57L113 80 100 103 87 80Z','#b8edc3','#f1ffdd',2);break;
 case 'Escàner':a=P('M64 122V65L78 43H122L136 65V122Z','url(#metal)','#e0dcb5',2)+P('M74 65H126V108H74Z','#234d41','#bad6ac',2)+C(100,86,17,'none','#a6e2ba',1.7)+C(100,86,8,'none','#c1efbc')+P('M100 86L115 74M82 86H118M100 69V103','none','#b5e5bb',1.4)+C(110,79,3,'#e1f3a5');break;
 }return svg(E(100,133,45,11,'url(#shadow)')+a)
}
function web(){let a='';for(let i=0;i<9;i++){let t=i*2*Math.PI/9,x=100+Math.cos(t)*91,y=80+Math.sin(t)*72;a+=P('M100 80L'+x.toFixed(1)+' '+y.toFixed(1),'none','#e6efcc',1.7)}
 for(let j=1;j<=4;j++){let d='';for(let i=0;i<9;i++){const t=i*2*Math.PI/9,n=(i+1)*2*Math.PI/9,r=j/4,x=100+Math.cos(t)*91*r,y=80+Math.sin(t)*72*r,xx=100+Math.cos(n)*91*r,yy=80+Math.sin(n)*72*r;const m=(t+n)/2,cx=100+Math.cos(m)*91*r*.69,cy=80+Math.sin(m)*72*r*.69;d+=(i?'':'M'+x.toFixed(1)+' '+y.toFixed(1))+'Q'+cx.toFixed(1)+' '+cy.toFixed(1)+' '+xx.toFixed(1)+' '+yy.toFixed(1)}a+=P(d,'none','#dbeac9',1.4)}
 return svg(a)
}
function rand(seed){return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)}
async function background(doc){
 const assets=root.JungleScenery||{};if(!assets.forest||!doc?.createElement)return '';
 const canvas=doc.createElement('canvas');if(!canvas.getContext)return '';canvas.width=1120;canvas.height=1120;const g=canvas.getContext('2d');if(!g)return '';
 const r=rand(7719),W=canvas.width,H=canvas.height;
 const ground=g.createRadialGradient(330,260,70,570,600,800);ground.addColorStop(0,'#506b43');ground.addColorStop(.52,'#304d34');ground.addColorStop(1,'#122c25');g.fillStyle=ground;g.fillRect(0,0,W,H);
 // Hand-painted forest canopy texture from the same artwork as the tiles.
 const load=src=>new Promise((res,rej)=>{const i=new Image();i.onload=()=>res(i);i.onerror=rej;i.src=src});
 const source=await Promise.all([assets.forest,assets.river,assets.waterfall,assets.cliffs].filter(Boolean).map(load));
 const stamps=source.map((im,i)=>{const c=doc.createElement('canvas');c.width=192;c.height=192;const x=c.getContext('2d');x.drawImage(im,im.width*.09,im.height*.02,im.width*.82,im.height*.57,0,0,192,192);x.globalCompositeOperation='destination-in';const fade=x.createRadialGradient(96,96,39,96,96,91);fade.addColorStop(0,'#fff');fade.addColorStop(.53,'#fff');fade.addColorStop(1,'#fff0');x.fillStyle=fade;x.fillRect(0,0,192,192);return c});
 for(let i=0;i<12000;i++){const x=r()*W,y=r()*H,k=1+r()*4;g.fillStyle=i%3?'#a1a46b16':'#081e1830';g.beginPath();g.ellipse(x,y,k,k*.45,r()*Math.PI,0,Math.PI*2);g.fill()}
 for(let i=0;i<280;i++){const x=r()*W,y=r()*H,k=55+r()*135;g.save();g.translate(x,y);g.rotate(r()*Math.PI*2);g.globalAlpha=.16+r()*.19;g.filter='brightness(.62) saturate(.72)';g.drawImage(stamps[i%stamps.length],-k/2,-k/2,k,k);g.restore()}
 for(let i=0;i<36;i++){const x=r()*W,y=r()*H;g.strokeStyle='#a5a97020';g.lineWidth=1+r()*4;g.beginPath();g.moveTo(x,y);g.bezierCurveTo(x+65,y-32,x-45,y+45,x+100,y+70);g.stroke()}
 const vignette=g.createRadialGradient(560,560,180,560,560,760);vignette.addColorStop(0,'#122b1c00');vignette.addColorStop(.7,'#142e2235');vignette.addColorStop(1,'#071c16dd');g.fillStyle=vignette;g.fillRect(0,0,W,H);
 return canvas.toDataURL('image/webp',.88);
}
root.JungleVisual={scene,overlay,gear,web,background};
})(typeof window==='undefined'?globalThis:window);
