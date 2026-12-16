# Fase 0 — Auditoria de competició, aprenentatge i disseny

Data: 2026-12-16. Revisió estàtica del codi accessible a GitHub, no certificació completa dels motors ni prova de dispositius reals.

## Bases i recuperació

- RATLLA: `dcea8b9ae9191c531075f0cdfde0728e59e017c8`.
- Servidor compartit CORONA-CEGA: `7f71140f8c9a538170d54df787645a84c180a9fc`.
- Ambdós repositoris tenen la branca `restauracio-ratlla-20261216` amb els commits anteriors.
- Desenvolupament RATLLA: `actualitzacio-competicio-20261216`. No es fusiona ni es desplega durant l'auditoria.
- `desenvolupament-entrenador`: divergència de 16 commits propis i 81 de retard respecte de main. `ratlla-multijugador-dev` del servidor: 2 commits propis i 135 de retard. Recuperar mòduls selectivament i comprovar contractes; no substituir main amb cap d'aquestes branques.
- El desplegament Render actiu inspeccionat és `839585e95857c28c1dd6ec524277129a5c0d4227`, desplegament `dep-dcg74s8u01pc73dhv6ig`. No és el HEAD actual del repositori. No reiniciar Render durant l'auditoria: les sales són en memòria.

## Inventari i estat

| Àmbit | Codi existent | Acció |
|---|---|---|
| Morris | main.py: Rules, Morris, Bot | Reutilitzar regles, instantànies, adjacència, repeticions i configuració. Editor amb peces disponibles i fases. |
| Quatre en ratlla | Connect4, C4Bot | Reutilitzar legal/drop, bitboards, victòries; editor amb gravetat i torn. |
| Escacs | Chess, ChessBot | Reutilitzar from_fen, legal_moves, make/unmake; comprovar exportació FEN, drets d'enroc i captura al pas. |
| Go | Go, GoBot, go_group, go_play, go_area | Respectar el tauler 9x9 actual, passades, ko i captures. No prometre altres mides sense suport del motor. |
| Shogi | Shogi, ShogiBot | Reutilitzar mans, promoció, legal_moves i validació de drops. |
| Stratego | ratlla_stratego.py | Preservar exèrcits, obstacles i identitats ocultes; afegir editor específic i deducció només des de la vista visible. |
| Dino Run i Buscamines | DinoRun, MinesRun | Conservar jocs, rècords i controls; no incloure'ls automàticament als tornejos o editors de tauler. |
| IA | ratlla_bots.py, bots dels motors | Respectar els quatre nivells i pressupostos de cerca. |
| Acadèmia | ratlla_academy.py | Cinc jocs, quatre nivells, interacció manual, tornar a intentar, resoldre i puntuació d'intents independents. Avui compara la puntuació del rànquing, no sempre una condició demostrable. R6: objectius verificats i múltiples respostes vàlides; Stratego pendent. |
| Entrenador | ratlla_training.py | Desbloqueig existent de 5000 punts; perfil local, consells, informes, rival adaptatiu. Ampliar en lloc de duplicar. |
| Observador | ratlla_observer.py | Vuit jocs, esdeveniments reals, diferència entre heurístiques i errors demostrats, vista visible de Stratego/Buscamines. |
| Repeticions | ratlla_replay.py | Arxiu, reconstrucció, anàlisi i branques alternatives independents. Base per generar exercicis i informes. |
| Perfil, botiga i desament | ratlla_profile.py, main.py | Mantenir jocs_de_taula_save_v1, ~/.jocs_de_taula.json, deu espais de desament, punts, inventari, cosmètics, estadístiques i progressió. Migracions additives; no reassignar identificadors ni recompensar partides personalitzades. |
| Interfície | ratlla_home.py, ratlla_sidebar.py, ratlla_secondary.py | Paleta compartida i pintor Pygame, menús secundaris, barra lateral persistent. Reutilitzar; afegir components de diàleg/avís i navegació. |
| Mòbil | main.py, workflow main.yml, patch_web_loader.py | Escalat proporcional i toc del canvas, suggeriment de gir horitzontal. Falten proves reals de llegibilitat, teclat i controls tàctils. |
| Cooperatius | web/illa-prohibida, web/selva-prohibida | Aplicacions independents. No modificar-ne art, peons ni regles. |
| Competició | server/ratlla.js, ratlla_online.py | Sis jocs amb sales privades existents; no hi ha gestor general de tornejos o espectadors en aquests mòduls. |

## Riscos prioritaris

1. **Resultat no autoritatiu (bloquejant R2/R4)**: server/ratlla.js actual valida el torn, revision i token, però fora de Stratego només crida shape(kind, move). No comprova la legalitat del motor ni calcula el guanyador d'aquests cinc jocs. No fer servir aquest protocol per competicions fins a validar regles i resultats al servidor.
2. **Reconnexió parcial**: ratlla_online.py de main disposa de health, polling cada 0,8 s, revisió de moviments i reintents de health. Token mantingut en l'app; no té recuperació persistent equivalent a la branca antiga. L'estat és en memòria al servidor i caduca. L'indicador de health no ha d'equivaldre a sala creada.
3. **Privacitat**: Stratego ja filtra els rangs rivals desconeguts en publicState. Cal una projecció d'espectador explícita, separada de les dues vistes de participant; no acceptar el paràmetre side del client com a autorització. No enviar formacions privades, tokens ni cartes ocultes.
4. **Codi principal**: main.py té 2.249.628 bytes segons la fitxa de GitHub (19.405 línies del text retornat). Afegir mòduls independents; no iniciar una modularització global.
5. **Compatibilitat**: el workflow actual publica automàticament main. Fer proves en branca sense desplegament; migrar només els fitxers necessaris. El servei compartit també allotja Kronos, Catan, Illa i Selva: conservar rutes, protocols i proves.
6. **Rendiment**: no hi ha mesura nova de temps de càrrega, FPS, memòria o latència real en aquesta fase. Baseline CI i proves de navegador abans de comparar resultats. Les cerques llargues han de ser fraccionades o limitades.

## Components recuperables de branques existents (encara no integrats)

- ratlla-multijugador-dev: server/ratlla_rules.js (cinc motors), ratlla.js (epoch, requestId, resultats, rematch i presència), test_ratlla.js i test_ratlla_parity.js. Cal comprovar paritat amb main actual, sobretot moviments especials i configuració de Morris.
- desenvolupament-entrenador: ratlla_online.py (recuperació, invitacions, revanja), ratlla_real_exercises.py (exercicis derivats de partides), ratlla_strategy_profile.py (evidència, conceptes, evolució, historial), ratlla_coach_roles.py (quatre perfils previs, adaptar als tres modes aprovats), ratlla_cache.py (LRU). Tests export_online_parity.py i compare_versions.py. No importar motors refactoritzats indiscriminadament.

## Pla i criteris d'acceptació

### Bloc 1 — R3 + base R12
- Vestíbul central de sis jocs competitius compatible amb el menú i sales existents; crear/entrar amb codi o invitació, àlies, configuració, preparació, sortida, canvi de joc per consentiment.
- Reutilitzar transport i recuperació de la branca antiga; requestId idempotent, epoch/revision, missatges de cold start, recuperació i caducitat explícita.
- Integrar autoritat de regles al servidor aïllat de RATLLA abans d'habilitar competicions. No desplegar fins a completar paritat i proves amb dos clients.
- Estil compartit: paleta actual, botons, targetes, diàlegs, avisos i moviment reduït; no canviar regles, peons, recursos comprats ni projectes externs.
- Proves: sis jocs, jugades il·legals, torns duplicats, reintents, invitacions, reconnexió, reinici, regressions dels protocols compartits i captures reals.

### Bloc 2 — R2 + R4
- Motor de torneig separat que consumeixi esdeveniments de resultat autoritatiu; quadres eliminatoris, lliga, múltiples jocs. Configuració validada segons capacitats; empats, absències, temps i abandonaments amb política explícita; bots només on es pugui executar un motor fiable.
- Espectador voluntari de només lectura, vista pública calculada al servidor i retard opcional. Proves de no filtració de rangs/identitats/tokens. No xat públic, no apostes.

### Bloc 3 — R5 + R6
- Adaptadors d'editor per als sis motors compatibles: validar abans de jugar, desfer/refer, guardar i compartir codi amb límit de mida i versió. Partides de pràctica excloses d'economia competitiva.
- Reutilitzar taulers, exercicis i candidats de partides reals. Èxit per objectiu verificat, no per coincidir amb una única jugada del rànquing; les situacions avançades han de tenir solució.
- Provar posicions il·legals, FEN, gravetat, ko, mans i promocions, formacions de Stratego i alternatives vàlides.

### Bloc 4 — R10
- Ampliar l'entrenador i observador actual amb perfils per joc, evidència provisional quan escassa, modes Guiat/Intermedi/Avançat, historial, repeticions alternatives i reptes adaptats.
- Preservar desbloqueig de 5000 punts. No assistència en competició ni ús d'identitats secretes. Provar que les observacions no muten partides ni inflen estadístiques.

### Bloc 5 — Integració i validació
- Navegació creuada, coherència de tots els jocs, compatibilitat de desaments i regressió de botiga. Mesurar càrrega, temps de quadre i memòria en condicions comparables.
- Captures de navegador real, ordinador i mòbil, proves simultànies amb diversos clients. Distingir proves automatitzades, proves reals i limitacions.
- Després de cada bloc, informe i validació explícita «correcte»; publicar només versió final estable validada i comprovar GitHub Pages/Render.

## Evidència de baseline

- GitHub Actions run 49412826202 del commit de RATLLA de referència: completed/success. S'ha comprovat l'estat del run existent, no s'ha repetit encara cada prova en navegador.
- El workflow de main executa py_compile, test_academy.py, build Pygbag i test_jungle.js. Les proves disponibles cobreixen acadèmia, entrenador, bots, repeticions, Stratego, observador i navegació, més la Selva. No equivalen a totes les proves de motors i perifèrics.
- Limitacions: auditoria estàtica de mòduls principals i contractes; no s'han inspeccionat tots els assets binaris, no s'ha mesurat el rendiment ni provat múltiples dispositius. Cap canvi funcional ni desplegament en aquesta fase.
