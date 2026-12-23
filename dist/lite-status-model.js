/* Synthetic Lite read contract: pure adapter/store model shared by browser and tests. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.LiteStatus=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
function empty(){return {samples:{},epoch:null,retiredEpochs:[],sequence:-1,connected:false,authorized:true,error:null};}
function applyFrame(state,frame,contract,now){
 if(!frame||frame.vehicleId!==contract.vehicleId||frame.contractVersion!==contract.contractVersion||typeof frame.epoch!=='string'||!frame.epoch||!Number.isSafeInteger(frame.sequence)||frame.sequence<0||!frame.signals||typeof frame.signals!=='object')return {...state,error:'frame_contract_mismatch'};
 if(state.retiredEpochs.includes(frame.epoch))return {...state,error:'retired_epoch'};
 if(state.epoch===frame.epoch&&frame.sequence<=state.sequence)return {...state,error:'duplicate_or_out_of_order'};
 const changed=state.epoch!==null&&state.epoch!==frame.epoch;
 const samples=changed?{}:{...state.samples};
 for(const spec of contract.signals){const sample=frame.signals[spec.key];if(sample!==undefined)samples[spec.key]={value:sample?.value,sourceTimestamp:sample?.sourceTimestamp,receivedAt:now,availability:sample?.availability||'supported'};}
 return {samples,epoch:frame.epoch,retiredEpochs:changed?[...state.retiredEpochs,state.epoch]:state.retiredEpochs,sequence:frame.sequence,connected:true,authorized:true,error:null};
}
function disconnect(state){return {...state,connected:false,error:'transport_disconnected'};}
function deny(state){return {...empty(),authorized:false,error:'access_denied',retiredEpochs:state.retiredEpochs};}
function normalized(state,spec,now){
 const x=state.samples[spec.key];let quality='valid',reason=null;
 if(!state.authorized){quality='unavailable';reason='access_denied';}
 else if(!x){quality='unavailable';reason='missing_sample';}
 else if(x.availability==='unsupported'){quality='unavailable';reason='unsupported';}
 else if(x.availability!=='supported'){quality='invalid';reason='source_invalid';}
 else if(x.value===undefined||x.value===null||x.sourceTimestamp===undefined||x.sourceTimestamp===null){quality='unavailable';reason='missing_value_or_time';}
 else if((spec.type==='number'&&(typeof x.value!=='number'||!Number.isFinite(x.value)||(spec.minimum!==null&&x.value<spec.minimum)||(spec.maximum!==null&&x.value>spec.maximum)))||(spec.type==='boolean'&&typeof x.value!=='boolean')||(spec.type==='enum'&&!spec.enum.includes(x.value))){quality='invalid';reason='type_or_range';}
 else if(typeof x.sourceTimestamp!=='number'||!Number.isFinite(x.sourceTimestamp)||x.sourceTimestamp>now||x.sourceTimestamp<0||typeof now!=='number'||!Number.isFinite(now)){quality='invalid';reason='invalid_timestamp';}
 else if(!state.connected||now-x.sourceTimestamp>spec.staleAfterMs){quality='stale';reason=state.connected?'expired_sample':'disconnected';}
 return {key:spec.key,value:quality==='valid'||quality==='stale'?x.value:null,quality,reason,sourceTimestamp:x?.sourceTimestamp??null,receivedAt:x?.receivedAt??null,ageMs:typeof x?.sourceTimestamp==='number'&&Number.isFinite(x.sourceTimestamp)?Math.max(0,now-x.sourceTimestamp):null};
}
function snapshot(state,contract,now){return {contractVersion:contract.contractVersion,vehicleId:contract.vehicleId,generatedAt:now,connectionState:!state.authorized?'access_denied':state.connected?'connected':'disconnected',source:'synthetic-frame-provider',sequence:state.sequence,epoch:state.epoch,error:state.error,signals:Object.fromEntries(contract.signals.map(s=>[s.key,normalized(state,s,now)]))};}
function frame(contract,scenario,now,sequence,epoch='mock-boot-1'){
 const values={'battery.soc':70,'charge.isCharging':false,'charge.connectorConnected':false,'charge.state':'disconnected','vehicle.speed':0,'vehicle.gear':'N','vehicle.ready':false,'vehicle.brakePressed':false,'doors.frontLeft.isOpen':false,'doors.frontLeft.isLocked':true,'doors.frontRight.isOpen':false,'doors.frontRight.isLocked':true};
 if(scenario==='drive'){values['vehicle.speed']=28+(sequence%9);values['vehicle.gear']='D';values['vehicle.ready']=true;values['battery.soc']=69.8;}
 if(scenario==='charge'){values['charge.isCharging']=true;values['charge.connectorConnected']=true;values['charge.state']='charging';}
 if(scenario==='waiting'){values['charge.connectorConnected']=true;values['charge.state']='waiting';}
 if(scenario==='open'){values['doors.frontLeft.isOpen']=true;values['doors.frontLeft.isLocked']=false;}
 if(scenario==='invalid')values['battery.soc']=140;
 const signals=Object.fromEntries(contract.signals.map(s=>[s.key,{value:values[s.key],sourceTimestamp:now,availability:'supported'}]));
 if(scenario==='unsupported')signals['vehicle.brakePressed']={value:null,sourceTimestamp:now,availability:'unsupported'};
 if(scenario==='partialStale')signals['vehicle.speed'].sourceTimestamp=now-2000;
 if(scenario==='partial')delete signals['doors.frontRight.isLocked'];
 return {vehicleId:contract.vehicleId,contractVersion:contract.contractVersion,epoch,sequence,signals};
}
return {empty,applyFrame,disconnect,deny,normalized,snapshot,frame};
});
