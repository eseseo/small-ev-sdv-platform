const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const elements=new Map();
const element=()=>({textContent:'',replaceChildren(){}});
const context={document:{getElementById(id){if(!elements.has(id))elements.set(id,element());return elements.get(id)},createElement:element},Date,JSON,Math,Object,Error,structuredClone,AbortSignal,setTimeout(){}};
vm.createContext(context);
const script=fs.readFileSync('integration/kuksa/live.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1].replace(/poll\(\);\s*$/,'');
vm.runInContext(script,context);
const payload={connected:true,generatedAt:new Date().toISOString(),signals:{'battery.soc':{value:73,quality:'valid'},'charge.isCharging':{value:false,quality:'valid'},'charge.connectorConnected':{value:true,quality:'valid'}}};
async function send(status,data){context.fetch=async()=>({ok:status===200,status,json:async()=>data});await vm.runInContext('poll()',context);}
(async()=>{
 await send(200,payload);assert.equal(elements.get('soc').textContent,'73%');
 await send(403,{signals:{},generatedAt:payload.generatedAt});assert(!elements.get('raw').textContent.includes('73'));assert.equal(elements.get('soc').textContent,'확인 불가');
 context.fetch=async()=>{throw Error('offline')};await vm.runInContext('poll()',context);assert(!elements.get('raw').textContent.includes('73'));
 await send(200,payload);await send(503,{connected:false,signals:{},generatedAt:payload.generatedAt});assert.equal(elements.get('soc').textContent,'확인 불가');assert(!elements.get('raw').textContent.includes('73'));
 await send(200,{...payload,signals:{'battery.soc':{value:73,quality:'stale'}}});assert.equal(elements.get('soc').textContent,'확인 불가');
 await send(200,payload);assert.equal(elements.get('soc').textContent,'73%');
 console.log('8 UI assertions passed: denial/cache purge, no source, stale, recovery');
})().catch(e=>{console.error(e);process.exitCode=1});
