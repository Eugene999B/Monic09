/* Repair only actual unreadable text left by older, page-specific styles.
 * No whole-page inversion; do not change logos, product photos, charts or print.
 * Re-evaluate on theme changes and dynamic DOM updates, preserving original CSS.
 */
(() => {
  "use strict";
  const root=document.documentElement;
  const repaired=new Map();
  const parse=value=>{
    const match=String(value).match(/^rgba?\(\s*([\d.]+)[, ]+([\d.]+)[, ]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)$/);
    return match ? [+match[1],+match[2],+match[3],match[4]===undefined?1:+match[4]] : null;
  };
  const blend=(top,bottom)=>{const a=top[3]+bottom[3]*(1-top[3]);return a?[0,1,2].map(i=>(top[i]*top[3]+bottom[i]*bottom[3]*(1-top[3]))/a).concat(a):[0,0,0,0]};
  const lum=c=>[0,1,2].map(i=>c[i]/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
  const ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
  let scheduled=false,observer;
  function restore() {
    for(const [el,old] of repaired){
      if(el.style.getPropertyValue("color")===old.applied) {
        if(old.value) el.style.setProperty("color",old.value,old.priority);
        else el.style.removeProperty("color");
      }
    }
    repaired.clear();
  }
  function run(){
    scheduled=false;
    observer?.disconnect();
    restore();
    const styles=new WeakMap(),backgrounds=new WeakMap();
    const css=el=>{if(!styles.has(el)) styles.set(el,getComputedStyle(el));return styles.get(el)};
    const fallback=root.dataset.theme==="dark"?[16,24,39,1]:[245,247,251,1];
    function background(el){
      if(!el||el===root)return fallback;
      if(backgrounds.has(el))return backgrounds.get(el);
      const style=css(el);
      // Gradients and photographs are handled by explicit theme styles.
      // Don't guess the colour underneath an image.
      if(style.backgroundImage!=="none"){backgrounds.set(el,null);return null}
      const own=parse(style.backgroundColor);
      let result;
      if(own&&own[3]>=.999)result=own;
      else {const under=background(el.parentElement);result=under?(own?blend(own,under):under):null}
      backgrounds.set(el,result);return result;
    }
    for(const el of document.body?.querySelectorAll("*")||[]){
      if(el.closest("svg,canvas,video,picture,[data-no-contrast-repair],.leaflet-container,.gm-style"))continue;
      const direct=[...el.childNodes].some(node=>node.nodeType===3&&node.textContent.trim());
      if(!direct&&!el.matches("input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]),select,textarea,button"))continue;
      if(!el.getClientRects().length)continue;
      const style=css(el);
      if(style.visibility!=="visible"||Number(style.opacity)<.9||el.matches(":disabled"))continue;
      const fg=parse(style.color),bg=background(el);
      if(!fg||!bg)continue;
      const size=parseFloat(style.fontSize),weight=parseInt(style.fontWeight)||400;
      const required=(size>=24||(size>=18.66&&weight>=700))?3:4.5;
      if(ratio(blend(fg,bg),bg)>=required)continue;
      const light=[240,244,252,1],dark=[24,35,58,1];
      let choice=ratio(light,bg)>ratio(dark,bg)?light:dark;
      if(ratio(choice,bg)<required)choice=lum(bg)>.179?[0,0,0,1]:[255,255,255,1];
      const value="rgb("+choice.slice(0,3).join(", ")+")";
      repaired.set(el,{value:el.style.getPropertyValue("color"),priority:el.style.getPropertyPriority("color"),applied:value});
      el.style.setProperty("color",value,"important");
    }
    observer?.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:["class","hidden","open"]});
  }
  function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(run)}}
  document.addEventListener("DOMContentLoaded",()=>{observer=new MutationObserver(schedule);schedule()});
  window.addEventListener("monic09:theme",schedule);
  window.addEventListener("resize",schedule);
  window.addEventListener("beforeprint",restore);
  window.addEventListener("afterprint",schedule);
})();
