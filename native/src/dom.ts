export function el<K extends keyof HTMLElementTagNameMap>(tag:K,cls='',text?:string):HTMLElementTagNameMap[K]{
 const node=document.createElement(tag);if(cls)node.className=cls;if(text!==undefined)node.textContent=text;return node;
}
export function button(text:string,action:()=>void,cls='',disabled=false):HTMLButtonElement{
 const b=el('button',cls,text);b.type='button';b.disabled=disabled;b.addEventListener('click',action);return b;
}
export function asset(path:string):string{return new URL('./assets/'+path,document.baseURI).href}
