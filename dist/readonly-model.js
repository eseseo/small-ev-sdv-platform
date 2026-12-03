(function(root){
'use strict';
const labels={frontLeft:'앞좌',frontRight:'앞우',rearLeft:'뒤좌',rearRight:'뒤우'};
function sample(scene, now=Date.now()){
 const s=(value)=>({value,quality:'valid',observedAt:new Date(now).toISOString(),sequence:1});
 const data={schemaVersion:'sev.readonly.v0.2',battery:s(70),charging:s(true),connected:s(true),state:s('CHARGING'),doors:Object.fromEntries(Object.keys(labels).map(k=>[k,{open:s(false),locked:s(true)}]))};
 if(scene==='waiting'){data.charging.value=false;data.state.value='WAITING';}
 if(scene==='unlocked')data.doors.frontLeft.locked.value=false;
 if(scene==='open'){data.doors.frontLeft.open.value=true;data.doors.frontLeft.locked.value=false;}
 if(scene==='invalid')data.battery.value=120;
 if(scene==='unknown'){data.doors.rearRight.open.quality='unavailable';data.doors.rearRight.open.value=null;}
 return {data,now:now+(scene==='offline'?20000:0)};
}
function quality(s,now,type){if(!s||s.quality!=='valid')return 'unavailable';if(typeof s.value!==type||type==='number'&&(!Number.isFinite(s.value)||s.value<0||s.value>100))return 'invalid';const age=now-Date.parse(s.observedAt);if(!Number.isFinite(age)||age<0)return 'unavailable';return age>15000?'stale':'valid';}
function view(data,now){
 const q=quality(data.battery,now,'number');
 const b=s=>quality(s,now,'boolean')==='valid';
 const doors=Object.entries(labels).map(([key,label])=>{const d=data.doors[key];return {label,open:b(d.open)?d.open.value:null,locked:b(d.locked)?d.locked.value:null};});
 let charge='상태 확인 불가';
 if(b(data.charging)&&b(data.connected)&&quality(data.state,now,'string')==='valid'){
 const state=data.state.value;
 if(data.charging.value&&data.connected.value&&state==='CHARGING')charge='충전 중';
 else if(!data.charging.value){if(!data.connected.value&&state==='DISCONNECTED')charge='미연결';else if(data.connected.value)charge=({WAITING:'충전 대기',PAUSED:'일시정지',COMPLETE:'충전 완료',ERROR:'충전 오류'})[state]||'상태 확인 불가';}
 }
 return {soc:q==='valid'?Math.round(data.battery.value)+'%':'확인 불가',socQuality:q,charge,cable:b(data.connected)?(data.connected.value?'케이블 연결됨':'케이블 미연결'):'케이블 상태 확인 불가',doors,doorSummary:doors.some(d=>d.open===true)?'열린 문 있음':doors.every(d=>d.open===false)?'모두 닫힘':'열림 상태 미확인',lockSummary:doors.some(d=>d.locked===false)?'잠금 해제된 문 있음':doors.every(d=>d.locked===true)?'모든 문 잠김':'잠금 상태 미확인'};
}
const api={sample,view,quality};root.ReadonlyModel=api;if(typeof module!=='undefined')module.exports=api;
})(globalThis);
