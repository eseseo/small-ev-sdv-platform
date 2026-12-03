'use strict';
const $=id=>document.getElementById(id);
function render(scene){
 const {data,now}=ReadonlyModel.sample(scene);const v=ReadonlyModel.view(data,now);
 $('soc').textContent=v.soc;$('charge').textContent=v.charge;$('cable').textContent=v.cable;
 $('soc-meta').textContent=({valid:'유효한 가상 데이터',stale:'현재 상태 확인 불가 · 마지막 잔량: '+data.battery.value+'%',invalid:'범위 밖 데이터 거부',unavailable:'데이터 없음'})[v.socQuality];
 $('charge-meta').textContent=scene==='offline'?'마지막 기록: 충전 중 · 현재 상태 아님':'가상 상태 피드백';
 $('door-summary').textContent=v.doorSummary;$('lock-summary').textContent=v.lockSummary;
 $('doors').replaceChildren(...v.doors.map(d=>{const li=document.createElement('li');li.textContent=d.label+': '+(d.open===null?'열림 미확인':d.open?'열림':'닫힘')+' / '+(d.locked===null?'잠금 미확인':d.locked?'잠김':'잠금 해제');return li;}));
 $('stamp').textContent='마지막 관측: '+new Date(data.battery.observedAt).toLocaleString('ko-KR')+' · 가상 경과 '+Math.round((now-Date.parse(data.battery.observedAt))/1000)+'초';
 $('context').textContent=scene==='offline'?'가상 신호 수신 중단 · 15초 만료 기준 초과':'가상 조회 데이터 · 차량 제어 없음';
 $('payload').textContent=JSON.stringify(data,null,2);
 document.querySelectorAll('[data-scene]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.scene===scene)));
}
document.querySelectorAll('[data-scene]').forEach(b=>b.addEventListener('click',()=>render(b.dataset.scene)));render('normal');
