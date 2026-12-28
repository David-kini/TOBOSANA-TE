window.DCLogic=class{setState(s){this.state=Object.assign({},this.state,typeof s==='function'?s(this.state):s);this.__r&&this.__r();}};
window.addEventListener('DOMContentLoaded',()=>{
  const x=document.querySelector('x-dc'),h=x.querySelector('helmet');if(h){for(const e of[...h.children])document.head.appendChild(e);h.remove();}
  const code=document.querySelector('script[data-dc-script]').textContent;const C=new Function('DCLogic',code+'\nreturn Component;')(window.DCLogic);const c=new C();window.C=c;
  const B=[];const re=/\{\{\s*([\w.]+)\s*\}\}/g;window.MANQUE=new Set();
  (function lire(n){if(n.nodeType===3){if(re.test(n.data)){re.lastIndex=0;B.push([n,null,n.data]);}re.lastIndex=0;return;}
    if(n.nodeType!==1)return;for(const a of[...n.attributes]){re.lastIndex=0;if(re.test(a.value)){const m=/^on(\w+)$/i.exec(a.name);if(m){const k=a.value.replace(/[{}\s]/g,'');n.removeAttribute(a.name);n.addEventListener(m[1].toLowerCase(),e=>window.R[k](e));}else B.push([n,a.name,a.value]);}}
    for(const k of[...n.childNodes])lire(k);})(x);
  const rendre=()=>{const v=c.renderVals();window.R=v;for(const b of B){const s=b[2].replace(re,(_,k)=>{if(!(k in v)||v[k]===undefined||Number.isNaN(v[k])||/NaN|undefined/.test(String(v[k])))window.MANQUE.add(k);return v[k];});if(b[3]!==s){b[3]=s;if(b[1])b[0].setAttribute(b[1],s);else b[0].data=s;}}};
  c.__r=rendre;rendre();c.componentDidMount&&c.componentDidMount();
});
