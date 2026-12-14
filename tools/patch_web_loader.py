"""Apply the RATLLA loader to the generated Pygbag web page."""
from pathlib import Path
import shutil
import sys

path=Path(sys.argv[1])
assets=Path(sys.argv[2])
html=path.read_text(encoding="utf-8")
assert '<div id="infobox">' in html and "</body>" in html and "</head>" in html
# Keep Pygbag's original element: its Python/JS updates it during download,
# package installation and the mandatory media gesture.
html=html.replace('<html lang="en-us">','<html lang="ca">',1)
# Keep Pygbag's site script first; register navigation inside the original head.
external_navigation="""
<script id="ratlla-external-navigation">
(() => {
  const links = new Set([
    "https://arcaro123.github.io/CORONA-CEGA/catan.html",
    "https://arcaro123.github.io/CORONA-CEGA/",
    "https://arcaro123.github.io/ratlla/illa-prohibida/",
    "https://arcaro123.github.io/ratlla/selva-prohibida/"
  ]);
  let leaving = false;
  let previousHandler = null;
  let previousCanClose;
  let runtimeConfig;
  function restoreNavigationGuard() {
    if (!leaving) return;
    leaving = false;
    window.onbeforeunload = previousHandler;
    if (runtimeConfig) runtimeConfig.can_close = previousCanClose;
    runtimeConfig = null;
  }
  window.addEventListener("beforeunload", event => {
    if (leaving) event.stopImmediatePropagation();
  }, true);
  window.addEventListener("pageshow", restoreNavigationGuard);
  window.ratllaOpenExternal = url => {
    if (!links.has(url) || leaving) return;
    leaving = true;
    previousHandler = window.onbeforeunload;
    runtimeConfig = window.config;
    if (runtimeConfig) {
      previousCanClose = runtimeConfig.can_close;
      runtimeConfig.can_close = 1;
    }
    // Pygbag also installs a property-based close warning. Remove it only
    // for the two explicit menu links, not for normal reloads or tab closes.
    window.onbeforeunload = null;
    try {
      window.location.assign(url);
    } catch (error) {
      restoreNavigationGuard();
      throw error;
    }
  };
})();
</script>
"""
assert '<html lang="ca">' in html
html=html.replace("</head>",external_navigation+"\n</head>",1)
assert html.index('id="site"') < html.index('id="ratlla-external-navigation"'), "Pygbag bootstrap must remain first"
html=html.replace("<title>ratlla</title>","<title>RATLLA · Col·lecció d'estratègia</title>",1)
html=html.replace("Loading, please wait ...","Carregant RATLLA…",1)
html=html.replace('msg  = "Ready to start ! Please click/touch page"','msg  = "Ready to start ! Please click/touch page"',1)
style="""
<style id="ratlla-splash-style">
#infobox{opacity:0!important;pointer-events:none!important}
#ratlla-splash{position:fixed;inset:0;z-index:1000001;display:grid;place-items:center;
background:radial-gradient(ellipse at 50% 35%,#29494c 0%,#132930 48%,#101522 100%);
color:#e5dfd3;font-family:system-ui,sans-serif;text-align:center;pointer-events:none;
transition:opacity .4s ease}
#ratlla-splash::before{content:"";position:absolute;inset:0;background-image:linear-gradient(45deg,rgba(184,149,96,.045) 25%,transparent 25%,transparent 75%,rgba(184,149,96,.045) 75%),linear-gradient(45deg,rgba(184,149,96,.045) 25%,transparent 25%,transparent 75%,rgba(184,149,96,.045) 75%);background-size:100px 100px;background-position:0 0,50px 50px;mask-image:radial-gradient(ellipse,#000 0%,transparent 78%)}
#ratlla-splash .inner{position:relative;width:min(86vw,440px);padding:24px 12px}
#ratlla-splash img{width:clamp(72px,18vh,134px);height:auto;object-fit:contain;filter:drop-shadow(0 5px 18px #091316)}
#ratlla-splash .wordmark{font-family:Georgia,serif;font-size:clamp(32px,7vw,57px);font-weight:500;letter-spacing:.24em;margin:8px 0 2px;padding-left:.24em}
#ratlla-splash .eyebrow{color:#b89560;font-size:11px;letter-spacing:.25em;font-weight:700;text-transform:uppercase}
#ratlla-splash .track{height:3px;width:220px;max-width:80%;background:#385256;margin:26px auto 16px;overflow:hidden;border-radius:4px}
#ratlla-splash .track::after{content:"";display:block;width:40%;height:100%;background:#c9a56c;animation:ratlla-flow 1.65s ease-in-out infinite}
@keyframes ratlla-flow{0%{transform:translateX(-110%)}100%{transform:translateX(360%)}}
#ratlla-splash .status{font-size:clamp(16px,3vw,20px);font-weight:600;min-height:1.6em}
#ratlla-splash .tip{color:#a5b8b3;font-size:13px;line-height:1.5;margin:12px auto;max-width:340px}
#ratlla-splash .action{pointer-events:auto;background:#b89560;color:#132930;border:1px solid #d5b17a;border-radius:3px;padding:12px 25px;font:700 15px system-ui;cursor:pointer;margin-top:8px}
#ratlla-splash .action[hidden]{display:none}
#ratlla-splash.ready{opacity:0;visibility:hidden;transition:opacity .4s ease,visibility 0s .4s}
#ratlla-splash.ready .action{pointer-events:none}
@media(prefers-reduced-motion:reduce){#ratlla-splash .track::after{animation:none;width:100%;opacity:.6}#ratlla-splash{transition:none}}
</style>
"""
body="""
<div id="ratlla-splash" role="status" aria-live="polite">
  <div class="inner">
    <img src="ratlla-loading-logo.png" alt="">
    <div class="wordmark">RATLLA</div>
    <div class="eyebrow">Col·lecció d'estratègia</div>
    <div class="track" aria-hidden="true"></div>
    <div class="status" id="ratlla-status">Carregant RATLLA…</div>
    <p class="tip" id="ratlla-tip">Preparant els taulers, les peces i els rivals.</p>
    <button class="action" id="ratlla-start" hidden>Entra a RATLLA</button>
    <button class="action" id="ratlla-retry" hidden>Torna a carregar</button>
  </div>
</div>
<script id="ratlla-splash-script">
(function(){
 const splash=document.getElementById("ratlla-splash"),status=document.getElementById("ratlla-status"),tip=document.getElementById("ratlla-tip"),start=document.getElementById("ratlla-start"),retry=document.getElementById("ratlla-retry");
 const info=document.getElementById("infobox");
 let done=false,clicked=false;
 const tips=["Abans de moure, anticipa la resposta del rival.","Una bona defensa també prepara el teu atac.","Explora diferents estratègies a l’acadèmia."];
 let index=0;
 const rotate=setInterval(()=>{if(!done&&start.hidden&&retry.hidden)tip.textContent=tips[index++%tips.length]},6500);
 const observer=new MutationObserver(sync);
 function sync(){
   if(done)return;
   const msg=info.textContent.toLowerCase();
   if(msg.includes("ready to start")||msg.includes("click/touch")){
     if(!clicked){status.textContent="Tot preparat!";tip.textContent="Prem el botó per iniciar el joc i activar l’àudio.";start.hidden=false}
   }else if(msg.includes("installing")){
     status.textContent="Preparant el motor del joc…";start.hidden=true;
   }else if(msg.includes("error")||msg.includes("failed")){
     status.textContent="No s’ha pogut completar la càrrega.";retry.hidden=false;start.hidden=true;
   }
 }
 observer.observe(info,{childList:true,characterData:true,subtree:true});sync();
 start.addEventListener("click",()=>{clicked=true;start.hidden=true;status.textContent="Iniciant RATLLA…";tip.textContent="Obrint la biblioteca.";document.getElementById("canvas").focus()});
 retry.addEventListener("click",()=>location.reload());
 const slow=setTimeout(()=>{if(!done&&start.hidden){status.textContent="La càrrega està trigant més del normal.";retry.hidden=false}},90000);
 // Called from Python only after App.draw has succeeded. Two animation
 // frames allow present() to paint the real canvas before the fade.
 window.ratllaReady=()=>{if(done)return;done=true;clearTimeout(slow);clearInterval(rotate);observer.disconnect();start.hidden=true;retry.hidden=true;requestAnimationFrame(()=>requestAnimationFrame(()=>{splash.classList.add("ready");splash.setAttribute("aria-hidden","true")}))};
})();
</script>
"""
html=html.replace("</head>",style+"\n</head>",1).replace("</body>",body+"\n</body>",1)
path.write_text(html,encoding="utf-8")
shutil.copyfile(assets/"home"/"logo_celestial.png",path.parent/"ratlla-loading-logo.png")
