'use strict';
(async function(){
const $=id=>document.getElementById(id),M=window.LiteStatus;
const qualityNames={valid:'정상',stale:'오래된 값',invalid:'무효값',unavailable:'확인 불가'};
const reasons={access_denied:'조회 권한 없음',missing_sample:'표본 미수신',unsupported:'미지원',source_invalid:'원천 오류',missing_value_or_time:'값/시각 누락',type_or_range:'타입/범위 오류',invalid_timestamp:'시각 오류',expired_sample:'표본 만료',disconnected:'통신 끊김'};
const enumNames={P:'P · 주차',R:'R · 후진',N:'N · 중립',D:'D · 주행',other:'기타',waiting:'충전 대기',charging:'충전 중',complete:'충전 완료',paused:'충전 중단',fault:'충전 오류',disconnected:'케이블 미연결'};
let contract;try{const r=await fetch('/lite-status-mock-contract.json');if(!r.ok)throw Error('contract');contract=await r.json();}catch(e){$('connection').textContent='계약을 읽지 못했습니다. 새로고침해 주세요.';return;}
let state=M.empty(),seq=0,epoch=1,scenario='drive',paused=false,lastView;
const table=$('signals'),rows=new Map();
for(const spec of contract.signals){const tr=document.createElement('tr');tr.dataset.signal=spec.key;for(let i=0;i<6;i++)tr.appendChild(document.createElement('td'));tr.children[0].textContent=spec.id+' · '+spec.name;table.appendChild(tr);rows.set(spec.key,tr);}
function generate(now){if(scenario==='offline'){state=M.disconnect(state);return;}if(scenario==='denied'){state=M.deny(state);return;}state=M.applyFrame(state,M.frame(contract,scenario,now,++seq,'mock-boot-'+epoch),contract,now);}
function textValue(s,spec){if(s.value===null)return '—';if(typeof s.value==='boolean')return s.value?'true':'false';return (enumNames[s.value]||s.value)+(spec.unit?' '+spec.unit:'');}
function render(now){const view=M.snapshot(state,contract,now);lastView=view;const sig=view.signals;const ready=key=>sig[key]?.quality==='valid';
 $('connection').textContent=view.connectionState==='access_denied'?'조회 권한 상실 · 캐시 삭제':view.connectionState==='disconnected'?'통신 끊김 · 마지막 표본 확인':paused?'수신 일시정지 · 표본 나이 증가':'합성 프레임 수신 중';
 $('meta').textContent=contract.vehicleId+' · 세션 '+(state.epoch||'없음')+' · 프레임 '+state.sequence;
 $('tick').textContent='화면 시각 '+new Date(now).toLocaleTimeString('ko-KR');
 for(const spec of contract.signals){const s=sig[spec.key],cells=rows.get(spec.key).children;cells[1].textContent=textValue(s,spec);cells[2].textContent=qualityNames[s.quality];cells[2].className=s.quality;cells[3].textContent=reasons[s.reason]||'—';cells[4].textContent=s.ageMs===null?'—':(s.ageMs/1000).toFixed(1)+'초';cells[5].textContent=(spec.staleAfterMs/1000)+'초';}
 for(const card of document.querySelectorAll('[data-card]')){const key=card.dataset.card,s=sig[key],spec=contract.signals.find(x=>x.key===key);let value=ready(key)?textValue(s,spec):'확인 불가',detail=reasons[s.reason]||'합성 표본 · '+(s.ageMs/1000).toFixed(1)+'초 전';
 if(key==='vehicle.gear'){value=ready(key)&&ready('vehicle.ready')?enumNames[s.value]+' / '+(sig['vehicle.ready'].value?'READY':'대기'):'확인 불가';}
 if(key.includes('.isOpen')){const lock=key.replace('.isOpen','.isLocked');value=ready(key)?(s.value?'열림':'닫힘'):'열림 미확인';value+=' / '+(ready(lock)?(sig[lock].value?'잠김':'잠금 해제'):'잠금 미확인');}
 if(key==='charge.state'&&ready(key)&&ready('charge.isCharging')&&ready('charge.connectorConnected')){const bad=(s.value==='charging')!==sig['charge.isCharging'].value||((s.value==='disconnected')===sig['charge.connectorConnected'].value);if(bad){value='충전 상태 불일치';detail='원천 상태를 확인해야 합니다.';}}
 const group=key==='vehicle.gear'?[key,'vehicle.ready']:key.includes('.isOpen')?[key,key.replace('.isOpen','.isLocked')]:key==='charge.state'?[key,'charge.isCharging','charge.connectorConnected']:[key];const bad=group.map(k=>sig[k]).find(x=>x.quality!=='valid');const q=bad?.quality||s.quality;if(bad){detail=reasons[bad.reason]||'구성 신호 확인 필요';if(key==='charge.state')value='확인 불가';}card.querySelector('.value').textContent=value;const quality=card.querySelector('.quality');quality.className='quality '+q;quality.textContent=qualityNames[q];card.querySelector('.sub').textContent=detail;}
 if($('payload').parentElement.open)$('payload').textContent=JSON.stringify(view,null,2);
}
$('scenario').addEventListener('change',()=>{scenario=$('scenario').value;paused=false;$('pause').textContent='자동 수신 일시정지';epoch++;seq=0;state=M.empty();if(scenario==='offline'){generateBaseline();state=M.disconnect(state);}else if(scenario==='reconnect'){scenario='drive';generate(Date.now());}else generate(Date.now());render(Date.now());});
function generateBaseline(){state=M.applyFrame(state,M.frame(contract,'drive',Date.now(),++seq,'mock-boot-'+epoch),contract,Date.now());}
$('pause').onclick=()=>{paused=!paused;$('pause').textContent=paused?'자동 수신 재개':'자동 수신 일시정지';if(!paused)generate(Date.now());render(Date.now());};
$('reset').onclick=()=>{$('scenario').value='drive';scenario='drive';state=M.empty();epoch++;seq=0;paused=false;$('pause').textContent='자동 수신 일시정지';generate(Date.now());render(Date.now());};
$('payload').parentElement.addEventListener('toggle',()=>{if($('payload').parentElement.open)$('payload').textContent=JSON.stringify(lastView,null,2);});
generate(Date.now());render(Date.now());setInterval(()=>{if(!paused)generate(Date.now());render(Date.now());},200);
})();
