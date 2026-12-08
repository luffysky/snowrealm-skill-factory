/* Deterministic SRF-PLANNING/1 runtime; no AI, I/O or execution authority. */
(function(root){
  'use strict';
  const MAX=1048576;
  const KEYS=['protocol','mode','idea','goal','language','allow_paid_api','github_opt_in','documents','production_authorized','status'];
  const encoder=new TextEncoder();
  const blank=s=>/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u.test(s);
  const validText=s=>typeof s==='string'&&!s.includes('\x00')&&!/[\ud800-\udfff]/u.test(s);
  const key=s=>s.toUpperCase().toLowerCase();
  const mode=(idea,docs)=>docs.length?'REFERENCE_INTAKE':blank(idea)?'DISCOVER':'CREATE';
  function validate(p){
    if(!p||typeof p!=='object'||Array.isArray(p)||Object.keys(p).length!==KEYS.length||!KEYS.every(k=>Object.prototype.hasOwnProperty.call(p,k)))throw Error('草稿欄位不合法');
    if(p.protocol!=='SRF-PLANNING/1'||p.status!=='REVIEW_REQUIRED'||[p.allow_paid_api,p.github_opt_in,p.production_authorized].some(v=>v!==false))throw Error('草稿版本或權限不合法');
    if(!validText(p.idea)||Array.from(p.idea).length>20000||!['sell','personal','team'].includes(p.goal)||!["en","zh-TW","zh-CN","ja","ko","es","pt","fr","de","id","vi","th","hi","ar","ru"].includes(p.language)||!Array.isArray(p.documents)||p.documents.length>32)throw Error('草稿資料不合法');
    const seen=new Set();let total=0;
    for(const d of p.documents){
      if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).length!==2||!validText(d.name)||!validText(d.content))throw Error('文件欄位不合法');
      const n=d.name,k=key(n);
      if(!/\.md$/i.test(n)||n.startsWith('.')||n!==n.normalize('NFC')||/[\\/:*?"<>|\x00-\x1f]/.test(n)||encoder.encode(n).length>200||seen.has(k)||blank(d.content))throw Error('文件內容或名稱不合法');
      seen.add(k);total+=encoder.encode(d.content).length;
    }
    if(total>MAX||p.mode!==mode(p.idea,p.documents))throw Error('草稿大小或模式不合法');
    return p;
  }
  function parseJSON(raw){
    if(typeof raw!=='string'||encoder.encode(raw).length>8*MAX)throw Error('草稿過大');
    const data=JSON.parse(raw),stack=[];
    // JSON.parse verifies grammar; scan its valid input for duplicate decoded keys.
    const tokens=/"(?:\\.|[^"\\])*"|[{}\[\]:]/gs;
    let m;
    while((m=tokens.exec(raw))!==null){
      const t=m[0];
      if(t==='{'||t==='['){stack.push(t==='{'?new Set():null);if(stack.length>16)throw Error('草稿巢狀過深');}
      else if(t==='}'||t===']')stack.pop();
      else if(t[0]==='"'&&stack[stack.length-1]){
        let i=tokens.lastIndex;while(i<raw.length&&' \t\r\n'.includes(raw[i]))i++;
        if(raw[i]===':'){const k=JSON.parse(t),s=stack[stack.length-1];if(s.has(k))throw Error('重複 JSON 欄位');s.add(k);}
      }
    }
    return data;
  }
  function parse(raw){return validate(parseJSON(raw));}
  function make(idea,goal,language,documents){return validate({protocol:'SRF-PLANNING/1',mode:mode(idea,documents),idea,goal,language,allow_paid_api:false,github_opt_in:false,documents,production_authorized:false,status:'REVIEW_REQUIRED'});}
  function route(p){validate(p);return {mode:p.mode,next:p.mode==='DISCOVER'?'OPPORTUNITY_LAB':'REVIEW',production_authorized:false};}
  const api=Object.freeze({validate,parse,parseJSON,make,route});
  if(typeof module==='object'&&module.exports)module.exports=api;else root.SRFPlanning=api;
})(globalThis);
