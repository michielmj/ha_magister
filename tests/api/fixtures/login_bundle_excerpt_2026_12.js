/* Trimmed excerpt of the Magister login bundle (js/account-*.js), captured 2026-12-23. */
var oi=e=>({value:e}),Rr=0,zr=oi(!1),Br=oi(!0);var gi=`8eb985`,P={UNKNOWN_ERROR:`Er is een onbekende fout opgetreden.`};
/* ... */
function sa(e,t){let n=t.split(`.`).filter(Boolean),r=e;for(let e of n){if(r==null)return;r=r[e]}return r}
/* ... */
unsubscribe(e){this.subscribers=this.subscribers.filter(t=>t!==e)}},Rl=`52d80a`,zl=new class{constructor(e){this.storageProvider=e}getIndex(){return parseInt(this.storageProvider.getItem(`INDEX`)??`0`)}};
/* ... */
async searchTenants(e){let r=await this.fetch(`GET`,`/challenges/tenant/search?key=${e}`);return r.status===204?[]:r.json()}}(_o,yo),Bl=`0c4a`,Vl=class{constructor(e){this.window=e,this.subscriptions=[]}
/* ... */
unsubscribe(e){this.subscriptions=this.subscriptions.filter(t=>t!==e)}},Hl=[`authCode`],Ul=`034d7d85`;function Wl(){let e=[Ul,gi,Rl,Bl];return[`1`,`2`].map(t=>e[parseInt(t)||0]).join(``)}var Gl=`AuthCodeValidation`,Kl=new class{constructor(e,t,n){this.fetch=e,this.location=t,this.session=n}getCurrent(){return this.post(`/challenges/current`,{})}async post(e,t){let n=this.session.getSessionData();n[Hl[0]]=Wl();return this.fetch(`POST`,e,{...n,...t})}};
