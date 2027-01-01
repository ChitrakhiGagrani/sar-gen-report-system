// Optional Node 18+ integration check, with a minimal DOM harness and real Python HTTP server.
// This checks the JS workflow, not layout, CSS, or browser rendering.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {join, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=dirname(fileURLToPath(import.meta.url));
const python=process.env.PYTHON || (process.platform==='win32'?'python':'python3');
const child=spawn(python,['server.py','--port','0'],{cwd:root,stdio:['ignore','pipe','pipe']});
let url;
const timer=setTimeout(()=>child.kill(),8000);
try{
  for await(const chunk of child.stdout){
    url=String(chunk).match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0];
    if(url) break;
  }
  assert(url,'Test server did not start');
  clearTimeout(timer);
  class Element{
    constructor(){this.children=[];this.style={};this.listeners={};this.classList={remove(){},toggle(){}};this._text='';this.disabled=false;this.value='';}
    appendChild(el){this.children.push(el);if(this.children.length===1&&el.value)this.value=el.value;return el;}
    replaceChildren(){this.children=[];this._text='';this.value='';}
    set textContent(v){this._text=String(v);this.children=[];}
    get textContent(){return this._text+this.children.map(x=>x.textContent).join(' ');}
    get options(){return this.children;}
    addEventListener(name,fn){this.listeners[name]=fn;}
    setAttribute(){}
  }
  const elements=new Map();
  const document={getElementById(id){if(!elements.has(id))elements.set(id,new Element());return elements.get(id);},createElement(){return new Element();}};
  const context=vm.createContext({document,fetch:(p,opts)=>fetch(new URL(p,url),opts),Intl,JSON,Error,String});
  const js=fs.readFileSync(join(root,'index.html'),'utf8').split('<script>')[1].split('</script>')[0];
  vm.runInContext(js+'\n',context);
  const e=id=>document.getElementById(id);
  for(let i=0;i<80&&e('rescanBtn').disabled;i++) await new Promise(r=>setTimeout(r,50));
  // Wait for initialized catalog and case load.
  for(let i=0;i<80&&!e('apiStatus').textContent.includes('API connected');i++) await new Promise(r=>setTimeout(r,50));
  assert.equal(e('caseSelect').options.length,24);
  assert.equal(e('caseId').textContent,'DEMO-01');
  await e('rescanBtn').listeners.click();
  assert.match(e('narrative').textContent,/\$400\.00/);
  assert.equal(e('applyRevision').disabled,false);
  await e('applyRevision').listeners.click();
  assert.match(e('narrative').textContent,/\$470\.00/);
  assert.match(e('claimList').textContent,/tx-b@v2/);
  assert.match(e('changeNotice').textContent,/3 of 4/);
  e('caseSelect').value='DEMO-03';
  await e('caseSelect').listeners.change();
  await e('rescanBtn').listeners.click();
  await e('applyRevision').listeners.click();
  assert.match(e('narrative').textContent,/Conflicting identity records require human review/);
  assert.equal(e('benchmarkBars').children.length,3);
  console.log('PASS: original frontend script loads cases, drafts, revises, updates evidence, handles conflict, and displays live evaluation.');
} finally {clearTimeout(timer);child.kill();await once(child,'exit').catch(()=>{});}
