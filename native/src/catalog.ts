import type {Difficulty} from './types.js';
export type CosmeticTab='backgrounds'|'boards'|'pieces'|'marks'|'fx';
export interface Cosmetic {tab:CosmeticTab;id:string;name:string;price:number;colors:string[];requirement?:{wins:number}|{level:Difficulty}}
export const CATALOG:Cosmetic[]=[
 {
  "tab": "boards",
  "id": "classic",
  "name": "Clàssic",
  "price": 0,
  "colors": [
   "#f0d9b5",
   "#4b3621",
   "#1e50aa",
   "#123278"
  ]
 },
 {
  "tab": "boards",
  "id": "forest",
  "name": "Bosc",
  "price": 250,
  "colors": [
   "#cee2bc",
   "#2c4a28",
   "#227850",
   "#145034"
  ]
 },
 {
  "tab": "boards",
  "id": "ocean",
  "name": "Oceà",
  "price": 400,
  "colors": [
   "#bee0ee",
   "#163e66",
   "#007da0",
   "#00546e"
  ]
 },
 {
  "tab": "boards",
  "id": "cherry",
  "name": "Cirera",
  "price": 600,
  "colors": [
   "#f6d0d6",
   "#6e1e32",
   "#aa2850",
   "#6e1434"
  ],
  "requirement": {
   "wins": 3
  }
 },
 {
  "tab": "boards",
  "id": "lavender",
  "name": "Lavanda",
  "price": 800,
  "colors": [
   "#ded4f2",
   "#3e2a6e",
   "#6446aa",
   "#3e2a78"
  ],
  "requirement": {
   "wins": 8
  }
 },
 {
  "tab": "boards",
  "id": "sand",
  "name": "Desert",
  "price": 1200,
  "colors": [
   "#ecc88c",
   "#784614",
   "#c8781e",
   "#8c500f"
  ],
  "requirement": {
   "level": "hard"
  }
 },
 {
  "tab": "boards",
  "id": "mint",
  "name": "Menta",
  "price": 300,
  "colors": [
   "#c8ecde",
   "#1e5646",
   "#148c6e",
   "#0a604c"
  ]
 },
 {
  "tab": "boards",
  "id": "peach",
  "name": "Préssec",
  "price": 350,
  "colors": [
   "#fadec8",
   "#823c28",
   "#e66e46",
   "#aa4628"
  ]
 },
 {
  "tab": "boards",
  "id": "ice",
  "name": "Gel",
  "price": 500,
  "colors": [
   "#e2f0f8",
   "#325a82",
   "#5096d2",
   "#2864a0"
  ],
  "requirement": {
   "wins": 2
  }
 },
 {
  "tab": "boards",
  "id": "slate",
  "name": "Pissarra",
  "price": 650,
  "colors": [
   "#d6dae2",
   "#323848",
   "#505a78",
   "#2d344e"
  ],
  "requirement": {
   "wins": 6
  }
 },
 {
  "tab": "boards",
  "id": "rose",
  "name": "Roses",
  "price": 700,
  "colors": [
   "#f4deec",
   "#78285a",
   "#be468c",
   "#822864"
  ],
  "requirement": {
   "wins": 10
  }
 },
 {
  "tab": "boards",
  "id": "sunset",
  "name": "Posta de sol",
  "price": 1000,
  "colors": [
   "#fcd8aa",
   "#8c321e",
   "#e15a32",
   "#a0371e"
  ],
  "requirement": {
   "level": "medium"
  }
 },
 {
  "tab": "boards",
  "id": "walnut",
  "name": "Noguera",
  "price": 480,
  "colors": [
   "#c59f6e",
   "#462d1f",
   "#744c31",
   "#3d271b"
  ]
 },
 {
  "tab": "boards",
  "id": "marble_stone",
  "name": "Marbre",
  "price": 760,
  "colors": [
   "#dddfdd",
   "#394148",
   "#707a81",
   "#3a4145"
  ]
 },
 {
  "tab": "boards",
  "id": "obsidian",
  "name": "Obsidiana",
  "price": 980,
  "colors": [
   "#aea694",
   "#1b1e25",
   "#393d44",
   "#171a1f"
  ]
 },
 {
  "tab": "boards",
  "id": "cyber",
  "name": "Cyberpunk",
  "price": 1100,
  "colors": [
   "#85c8d2",
   "#18314c",
   "#285169",
   "#0d2334"
  ]
 },
 {
  "tab": "boards",
  "id": "medieval",
  "name": "Medieval",
  "price": 840,
  "colors": [
   "#bcb5a0",
   "#48443d",
   "#676256",
   "#34312b"
  ]
 },
 {
  "tab": "boards",
  "id": "crystal_ice",
  "name": "Cristall de gel",
  "price": 680,
  "colors": [
   "#cae8f6",
   "#46789c",
   "#579dc0",
   "#25577e"
  ]
 },
 {
  "tab": "boards",
  "id": "jade_inlay",
  "name": "Jade incrustat",
  "price": 920,
  "colors": [
   "#8bac89",
   "#254131",
   "#35755e",
   "#17332b"
  ]
 },
 {
  "tab": "boards",
  "id": "steel_forged",
  "name": "Acer forjat",
  "price": 1080,
  "colors": [
   "#a1b3b7",
   "#2e3e46",
   "#667e88",
   "#22353d"
  ]
 },
 {
  "tab": "boards",
  "id": "bronze_inlay",
  "name": "Bronze imperial",
  "price": 1250,
  "colors": [
   "#bc975a",
   "#492e19",
   "#8f5c2b",
   "#442716"
  ]
 },
 {
  "tab": "boards",
  "id": "onyx_glass",
  "name": "Ònix i cristall",
  "price": 1420,
  "colors": [
   "#abb4b5",
   "#252b35",
   "#353c48",
   "#141921"
  ]
 },
 {
  "tab": "pieces",
  "id": "classic",
  "name": "Clàssiques",
  "price": 0,
  "colors": [
   "#f0f0f0",
   "#646464",
   "#282828",
   "#000000",
   "#d73232",
   "#8c1414",
   "#f5c828",
   "#aa820a"
  ]
 },
 {
  "tab": "pieces",
  "id": "wood",
  "name": "Fusta",
  "price": 200,
  "colors": [
   "#ecce96",
   "#966e3c",
   "#704624",
   "#3c2410",
   "#c4783c",
   "#6e3c19",
   "#f0d6a0",
   "#966e3c"
  ]
 },
 {
  "tab": "pieces",
  "id": "gem",
  "name": "Gemmes",
  "price": 400,
  "colors": [
   "#5ac8eb",
   "#1e6e96",
   "#e13c6e",
   "#82143c",
   "#e13c6e",
   "#82143c",
   "#5ac8eb",
   "#1e6e96"
  ]
 },
 {
  "tab": "pieces",
  "id": "gold",
  "name": "Or i plata",
  "price": 700,
  "colors": [
   "#f5cd50",
   "#a0780a",
   "#b9bec8",
   "#5a5f69",
   "#f5cd50",
   "#a0780a",
   "#b9bec8",
   "#5a5f69"
  ],
  "requirement": {
   "wins": 5
  }
 },
 {
  "tab": "pieces",
  "id": "neon",
  "name": "Neó",
  "price": 1000,
  "colors": [
   "#5affaa",
   "#008c50",
   "#c85aff",
   "#641496",
   "#c85aff",
   "#641496",
   "#5affaa",
   "#008c50"
  ],
  "requirement": {
   "wins": 12
  }
 },
 {
  "tab": "pieces",
  "id": "marble",
  "name": "Marbre",
  "price": 1500,
  "colors": [
   "#f5f5fa",
   "#9696a5",
   "#3e404c",
   "#191a20",
   "#5a6ed2",
   "#283782",
   "#f0f0f6",
   "#9696a5"
  ],
  "requirement": {
   "level": "impossible"
  }
 },
 {
  "tab": "pieces",
  "id": "candy",
  "name": "Caramel",
  "price": 300,
  "colors": [
   "#ffaac8",
   "#c85a82",
   "#78c8f0",
   "#3278aa",
   "#ff6e96",
   "#be325a",
   "#78c8f0",
   "#3278aa"
  ]
 },
 {
  "tab": "pieces",
  "id": "coral",
  "name": "Corall",
  "price": 450,
  "colors": [
   "#78dce6",
   "#146e82",
   "#f08c6e",
   "#963c28",
   "#f08c6e",
   "#963c28",
   "#78dce6",
   "#146e82"
  ]
 },
 {
  "tab": "pieces",
  "id": "emerald",
  "name": "Maragda",
  "price": 550,
  "colors": [
   "#82e6aa",
   "#1e8250",
   "#145a3c",
   "#052d1e",
   "#1e8c5a",
   "#0a5032",
   "#c8f5dc",
   "#50a06e"
  ],
  "requirement": {
   "wins": 4
  }
 },
 {
  "tab": "pieces",
  "id": "royal",
  "name": "Reial",
  "price": 650,
  "colors": [
   "#7896ff",
   "#283caa",
   "#fad25a",
   "#a0780a",
   "#fad25a",
   "#a0780a",
   "#7896ff",
   "#283caa"
  ]
 },
 {
  "tab": "pieces",
  "id": "ruby",
  "name": "Robí",
  "price": 800,
  "colors": [
   "#ffe1e6",
   "#aa5a6e",
   "#aa1432",
   "#5a0519",
   "#be193c",
   "#64081e",
   "#ffe1e6",
   "#aa5a6e"
  ],
  "requirement": {
   "wins": 7
  }
 },
 {
  "tab": "pieces",
  "id": "shadow",
  "name": "Ombra",
  "price": 1200,
  "colors": [
   "#c8cde6",
   "#5a5f82",
   "#1e1c2c",
   "#05050c",
   "#785ac8",
   "#3c2878",
   "#c8cde6",
   "#5a5f82"
  ],
  "requirement": {
   "level": "hard"
  }
 },
 {
  "tab": "pieces",
  "id": "faceted",
  "name": "Cristall tallat",
  "price": 520,
  "colors": [
   "#bee5f3",
   "#356c91",
   "#684b9e",
   "#2a1d49",
   "#684b9e",
   "#2a1d49",
   "#bee5f3",
   "#356c91"
  ]
 },
 {
  "tab": "pieces",
  "id": "bronze",
  "name": "Bronze forjat",
  "price": 780,
  "colors": [
   "#dfb777",
   "#744c27",
   "#55686c",
   "#1d3034",
   "#dfb777",
   "#744c27",
   "#55686c",
   "#1d3034"
  ]
 },
 {
  "tab": "pieces",
  "id": "ivory_carved",
  "name": "Ivori tallat",
  "price": 720,
  "colors": [
   "#e2d3ac",
   "#534b35",
   "#704527",
   "#192722",
   "#e2d3ac",
   "#534b35",
   "#704527",
   "#192722"
  ]
 },
 {
  "tab": "pieces",
  "id": "onyx_facet",
  "name": "Ònix facetat",
  "price": 980,
  "colors": [
   "#e9e7df",
   "#534b35",
   "#2f353e",
   "#192722",
   "#e9e7df",
   "#534b35",
   "#2f353e",
   "#192722"
  ]
 },
 {
  "tab": "pieces",
  "id": "steel_circuit",
  "name": "Acer amb circuits",
  "price": 1140,
  "colors": [
   "#bbced3",
   "#534b35",
   "#226d74",
   "#192722",
   "#bbced3",
   "#534b35",
   "#226d74",
   "#192722"
  ]
 },
 {
  "tab": "pieces",
  "id": "jade_lotus",
  "name": "Jade de lotus",
  "price": 1320,
  "colors": [
   "#bcdba0",
   "#534b35",
   "#40664b",
   "#192722",
   "#bcdba0",
   "#534b35",
   "#40664b",
   "#192722"
  ]
 },
 {
  "tab": "marks",
  "id": "orange",
  "name": "Taronja",
  "price": 0,
  "colors": [
   "#ffa000"
  ]
 },
 {
  "tab": "marks",
  "id": "cyan",
  "name": "Cian",
  "price": 100,
  "colors": [
   "#00c8e6"
  ]
 },
 {
  "tab": "marks",
  "id": "magenta",
  "name": "Magenta",
  "price": 150,
  "colors": [
   "#e63caa"
  ]
 },
 {
  "tab": "marks",
  "id": "lime",
  "name": "Llimona",
  "price": 200,
  "colors": [
   "#82dc1e"
  ]
 },
 {
  "tab": "marks",
  "id": "red",
  "name": "Vermell",
  "price": 100,
  "colors": [
   "#eb3c3c"
  ]
 },
 {
  "tab": "marks",
  "id": "blue",
  "name": "Blau",
  "price": 120,
  "colors": [
   "#326ef0"
  ]
 },
 {
  "tab": "marks",
  "id": "pink",
  "name": "Rosa",
  "price": 150,
  "colors": [
   "#ff78aa"
  ]
 },
 {
  "tab": "marks",
  "id": "purple",
  "name": "Lila",
  "price": 150,
  "colors": [
   "#9650dc"
  ]
 },
 {
  "tab": "marks",
  "id": "teal",
  "name": "Verd aigua",
  "price": 200,
  "colors": [
   "#00aa96"
  ]
 },
 {
  "tab": "marks",
  "id": "gold",
  "name": "Daurat",
  "price": 300,
  "colors": [
   "#f0be28"
  ]
 },
 {
  "tab": "marks",
  "id": "rune",
  "name": "Runa",
  "price": 360,
  "colors": [
   "#e2b459"
  ]
 },
 {
  "tab": "marks",
  "id": "compass",
  "name": "Brúixola",
  "price": 420,
  "colors": [
   "#f0cd7c"
  ]
 },
 {
  "tab": "marks",
  "id": "brackets",
  "name": "Visor",
  "price": 480,
  "colors": [
   "#7be7de"
  ]
 },
 {
  "tab": "marks",
  "id": "orbit",
  "name": "Òrbita",
  "price": 540,
  "colors": [
   "#d7bff6"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "auto",
  "name": "Original",
  "price": 0,
  "colors": []
 },
 {
  "tab": "backgrounds",
  "id": "alps",
  "name": "Muntanyes",
  "price": 180,
  "colors": [
   "#f0f6fa",
   "#bbd4e3",
   "#7095b5"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "forestlake",
  "name": "Bosc i llac",
  "price": 240,
  "colors": [
   "#edf7f0",
   "#b2d4bb",
   "#699271"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "citylights",
  "name": "Ciutat de nit",
  "price": 320,
  "colors": [
   "#edf1fa",
   "#9eb0d4",
   "#4c6494"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "desert",
  "name": "Desert",
  "price": 380,
  "colors": [
   "#fff4e5",
   "#edc68e",
   "#bf8c54"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "coast",
  "name": "Costa",
  "price": 420,
  "colors": [
   "#ecf8fc",
   "#b0d8e0",
   "#599cb0"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "sakura",
  "name": "Jardí japonès",
  "price": 520,
  "colors": [
   "#faf1f5",
   "#e6c4d3",
   "#b58498"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "casino",
  "name": "Neó nocturn",
  "price": 690,
  "colors": [
   "#f9effc",
   "#ceaedd",
   "#704a95"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "mist",
  "name": "Boira blava",
  "price": 120,
  "colors": [
   "#f1f7fa",
   "#bdd5e2",
   "#91b3c7"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "forest",
  "name": "Bosc zen",
  "price": 250,
  "colors": [
   "#f2f7e8",
   "#c0dabc",
   "#82a77f"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "sunset",
  "name": "Capvespre",
  "price": 350,
  "colors": [
   "#fff4e5",
   "#f4c7aa",
   "#cc8f78"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "paper",
  "name": "Paper japonès",
  "price": 450,
  "colors": [
   "#fcf7e9",
   "#e7dac1",
   "#ae9470"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "violet",
  "name": "Lila astral",
  "price": 600,
  "colors": [
   "#f6f0fc",
   "#cfc7eb",
   "#9f8cc5"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "marble",
  "name": "Marbre",
  "price": 800,
  "colors": [
   "#fafbfb",
   "#d2dadf",
   "#9baab8"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "mineral_luxe",
  "name": "Mineral oceànic",
  "price": 850,
  "colors": [
   "#18333a",
   "#1d373d",
   "#789c9a"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "obsidian_hall",
  "name": "Obsidiana polida",
  "price": 950,
  "colors": [
   "#1c2228",
   "#272e33",
   "#aab0b3"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "bronze_atelier",
  "name": "Bronze gravat",
  "price": 1050,
  "colors": [
   "#3d2d1d",
   "#5c452b",
   "#b99560"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "valley_prime",
  "name": "Vall salvatge",
  "price": 740,
  "colors": [
   "#2d3c37",
   "#3f5348",
   "#9bb29e"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "volcanic_land",
  "name": "Terra volcànica",
  "price": 920,
  "colors": [
   "#26282c",
   "#4f2e25",
   "#d38853"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "canyon_rocks",
  "name": "Canyó rocós",
  "price": 680,
  "colors": [
   "#413028",
   "#6a523c",
   "#b49770"
  ]
 },
 {
  "tab": "backgrounds",
  "id": "glacial_peak",
  "name": "Glacera",
  "price": 820,
  "colors": [
   "#283e4e",
   "#566c81",
   "#afd0e4"
  ]
 },
 {
  "tab": "fx",
  "id": "none",
  "name": "Cap",
  "price": 0,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "confetti",
  "name": "Confeti",
  "price": 150,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "stars",
  "name": "Estels",
  "price": 300,
  "colors": [],
  "requirement": {
   "wins": 5
  }
 },
 {
  "tab": "fx",
  "id": "bubbles",
  "name": "Bombolles",
  "price": 400,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "snow",
  "name": "Neu",
  "price": 250,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "sparks",
  "name": "Espurnes",
  "price": 350,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "petals",
  "name": "Pètals",
  "price": 400,
  "colors": [],
  "requirement": {
   "wins": 3
  }
 },
 {
  "tab": "fx",
  "id": "coins",
  "name": "Monedes",
  "price": 600,
  "colors": [],
  "requirement": {
   "wins": 10
  }
 },
 {
  "tab": "fx",
  "id": "aurora",
  "name": "Aurora",
  "price": 650,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "celestial",
  "name": "Celestial",
  "price": 850,
  "colors": []
 },
 {
  "tab": "fx",
  "id": "gold_rain",
  "name": "Pluja imperial",
  "price": 1000,
  "colors": []
 }
];
export const DEFAULTS:Record<CosmeticTab,string>={backgrounds:'auto',boards:'classic',pieces:'classic',marks:'orange',fx:'none'};
export const EXTRAS=[{id:'hints',name:'Pack de pistes',price:120,field:'hints',amount:3},{id:'hints_xl',name:'Pistes XL',price:350,field:'hints',amount:10},{id:'undos',name:'Pack de desfer',price:40,field:'undos',amount:5},{id:'undos_xl',name:'Desfer XL',price:100,field:'undos',amount:15},{id:'double',name:'Multiplicador x2',price:250,field:'double',amount:3},{id:'double_xl',name:'Multiplicador XL',price:700,field:'double',amount:10}] as const;

export interface Pack {id:string;name:string;discount:number;items:[CosmeticTab,string][]}
export const PACKS:Pack[]=[
 {
  "id": "natura",
  "name": "Pack Natura",
  "discount": 0.25,
  "items": [
   [
    "boards",
    "forest"
   ],
   [
    "pieces",
    "wood"
   ],
   [
    "marks",
    "lime"
   ],
   [
    "fx",
    "bubbles"
   ]
  ]
 },
 {
  "id": "arcade",
  "name": "Pack Arcade",
  "discount": 0.3,
  "items": [
   [
    "boards",
    "cherry"
   ],
   [
    "pieces",
    "neon"
   ],
   [
    "marks",
    "cyan"
   ],
   [
    "fx",
    "confetti"
   ]
  ]
 },
 {
  "id": "reial",
  "name": "Pack Reial",
  "discount": 0.25,
  "items": [
   [
    "boards",
    "lavender"
   ],
   [
    "pieces",
    "gold"
   ],
   [
    "marks",
    "magenta"
   ],
   [
    "fx",
    "stars"
   ]
  ]
 },
 {
  "id": "hivern",
  "name": "Pack Hivern",
  "discount": 0.25,
  "items": [
   [
    "boards",
    "ice"
   ],
   [
    "pieces",
    "royal"
   ],
   [
    "marks",
    "blue"
   ],
   [
    "fx",
    "snow"
   ]
  ]
 },
 {
  "id": "dolc",
  "name": "Pack Caramel",
  "discount": 0.25,
  "items": [
   [
    "boards",
    "peach"
   ],
   [
    "pieces",
    "candy"
   ],
   [
    "marks",
    "pink"
   ],
   [
    "fx",
    "petals"
   ]
  ]
 },
 {
  "id": "atelier",
  "name": "Pack Atelier",
  "discount": 0.25,
  "items": [
   [
    "boards",
    "walnut"
   ],
   [
    "pieces",
    "bronze"
   ],
   [
    "marks",
    "rune"
   ],
   [
    "fx",
    "sparks"
   ]
  ]
 },
 {
  "id": "imperial",
  "name": "Imperial",
  "discount": 0,
  "items": [
   [
    "boards",
    "marble_stone"
   ],
   [
    "pieces",
    "gold"
   ],
   [
    "marks",
    "gold"
   ],
   [
    "fx",
    "coins"
   ]
  ]
 },
 {
  "id": "obsidiana",
  "name": "Obsidiana",
  "discount": 0,
  "items": [
   [
    "boards",
    "obsidian"
   ],
   [
    "pieces",
    "shadow"
   ],
   [
    "marks",
    "rune"
   ],
   [
    "fx",
    "stars"
   ]
  ]
 },
 {
  "id": "kyoto",
  "name": "Kyoto",
  "discount": 0,
  "items": [
   [
    "boards",
    "walnut"
   ],
   [
    "pieces",
    "wood"
   ],
   [
    "marks",
    "teal"
   ],
   [
    "fx",
    "petals"
   ]
  ]
 },
 {
  "id": "industrial",
  "name": "Industrial",
  "discount": 0,
  "items": [
   [
    "boards",
    "cyber"
   ],
   [
    "pieces",
    "faceted"
   ],
   [
    "marks",
    "cyan"
   ],
   [
    "fx",
    "sparks"
   ]
  ]
 },
 {
  "id": "arctic",
  "name": "Arctic",
  "discount": 0,
  "items": [
   [
    "boards",
    "crystal_ice"
   ],
   [
    "pieces",
    "faceted"
   ],
   [
    "marks",
    "blue"
   ],
   [
    "fx",
    "snow"
   ]
  ]
 },
 {
  "id": "roma",
  "name": "Antiga Roma",
  "discount": 0,
  "items": [
   [
    "boards",
    "medieval"
   ],
   [
    "pieces",
    "bronze"
   ],
   [
    "marks",
    "rune"
   ],
   [
    "fx",
    "stars"
   ]
  ]
 }
];
