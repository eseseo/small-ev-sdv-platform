const layers=[
{n:'01',title:'외부 서비스',en:'OFFBOARD',color:'#647992',wash:'#f0f3f7',nodes:[['cloud','클라우드 · 고객 앱','차량 조회 · 원격 진단 · OTA','wide'],['tester','정비기','서비스 포트를 통한 정비 접근']]},
{n:'02',title:'연결 · 접근 보안',en:'CONNECTIVITY & ACCESS',color:'#a77923',wash:'#fbf7ef',nodes:[['tcu','TCU · eCall','차량이 개시하는 인증된 외부 연결'],['gw','보안 진단 게이트웨이','접근 권한 검사 · 진단 라우팅','wide']]},
{n:'03',title:'서비스 · 연산',en:'VEHICLE COMPUTE',color:'#426ac5',wash:'#f0f4fc',nodes:[['central','중앙 컴퓨터','IVI · 차량 API · KUKSA 후보 / 진단 집계 · OTA 조정','wide'],['adas','스마트카메라 연산부','자체 SW · AEB · ACC · 차선 중앙 유지']]},
{n:'04',title:'차량 통신',en:'ETHERNET BACKBONE',color:'#2465cd',wash:'#edf4ff',nodes:[['eth','Automotive Ethernet','Lite / Standard 공통 백본 · 속도 / 스위치 배치 미정','full']]},
{n:'05',title:'존 · 전용 제어기',en:'LOCAL CONTROL',color:'#168574',wash:'#eff8f5',nodes:[['front','Front Zone','앞문 · 램프 · 와이퍼 / 근접 I/O · 전력 분배'],['rear','Rear Zone','뒷문 · 후미등 · 트렁크 / 충전구 I/O · 전력 분배'],['ecu','독립 제어기 묶음','ESC · EPS · VCU · BMS · ACU']]},
{n:'06',title:'센서 · 주변 모듈',en:'FIELD DEVICES',color:'#8061aa',wash:'#f6f3fa',nodes:[['fi','전방 주변 모듈','도어 · 램프 · 와이퍼'],['ri','후방 주변 모듈','도어 · 후미등 · 트렁크'],['sensor','카메라 · 레이더','전용 센서 링크 / 수량 · 후방 처리 위치 미정']]}
];
const views={
all:{title:'전체 구조',desc:'왼쪽은 역할별 구성, 아래는 주요 연결 관계입니다.',ids:[],steps:[['외부 접근','클라우드 ↔ TCU ↔ 보안 GW ↔ 중앙 / 정비기 ↔ 보안 GW'],['공통 백본','중앙·ADAS ↔ Ethernet ↔ Front / Rear Zone'],['로컬 I/O','각 존 ↔ 해당 전방·후방 주변 모듈'],['전용 센서 경로','카메라·레이더 ↔ ADAS 연산부'],['제어·진단 관계','중앙·ADAS ↔ 독립 제어기 묶음']],note:'이 목록은 하나의 직렬 통신 경로가 아닙니다. 상단에서 검토할 경로를 선택하세요.'},
diag:{title:'진단 접근 경로',desc:'외부와 정비 접근은 권한 검사 경계를 거칩니다.',ids:['cloud','tester','tcu','gw','central','eth','front','rear','ecu'],steps:[['원격 / 정비 진입','클라우드 ↔ TCU ↔ 보안 GW / 정비기 ↔ 보안 GW'],['접근 권한 확인','보안 GW ↔ 중앙 진단 서비스'],['진단 전달·집계','중앙 ↔ Ethernet ↔ 존 / 중앙 ↔ 독립 ECU'],['ECU 자체 진단','각 ECU는 자체 상태와 고장 기록을 유지']],note:'UDS / DoIP 지원, 독립 ECU까지의 버스와 중앙 고장 시 정비 경로는 추가 설계 대상입니다.'},
adas:{title:'ADAS 연결 경로',desc:'인지·판단과 제동·조향 실행의 책임을 분리합니다.',ids:['sensor','adas','eth','ecu'],steps:[['센서 입력','카메라·레이더 ↔ ADAS · 전용 영상 / 센서 링크'],['인지·판단','A안 스마트카메라 내부 · 자체 SW 목표'],['제어 요청·피드백','ADAS ↔ ESC / EPS / VCU 등 담당 ECU'],['상태·서비스 데이터','ADAS ↔ 공통 Ethernet 백본']],note:'센서 링크는 존을 경유하지 않는 방향입니다. 제어 요청의 실제 버스·지연·중재는 미정입니다.'},
body:{title:'바디 연결 경로',desc:'중앙 서비스와 근접 I/O 실행을 연결합니다.',ids:['central','eth','front','rear','fi','ri'],steps:[['차량 서비스','중앙 컴퓨터 · 서비스 요청과 상태 관리'],['공통 Ethernet','중앙 ↔ Front / Rear Zone'],['존 로컬 제어','Front ↔ 전방 모듈 / Rear ↔ 후방 모듈'],['주변 장치 연결','CAN FD / LIN / 직접 I/O 후보']],note:'통신 단절 시 도어·램프 등의 로컬 동작과 전원 보호 조건은 후속 설계 대상입니다.'}
};
const details={
cloud:'원격 조회·진단·OTA의 오프보드 역할입니다. 고객·차량 권한의 상세 모델은 미완료입니다.',
tester:'정비기 접근은 보안 진단 게이트웨이를 거치는 제안입니다. 서비스 포트와 비상 정비 경로는 미정입니다.',
tcu:'외부 통신과 eCall 역할입니다. 연결 수립은 차량이 개시하는 방향이며 부품 선정 전입니다.',
gw:'논리적 보안 경계입니다. 별도 ECU 확정이 아니며 Front Zone 등과의 통합 위치를 검토합니다.',
central:'IVI·차량 API·진단·OTA 조정의 배치 후보입니다. KUKSA 검증은 합성 데이터를 사용한 로컬 환경 결과입니다.',
adas:'A안 스마트카메라 + 전방 레이더를 선택했습니다. ADAS SW 내부 개발 방향이며 SDK·센서 접근·연산·열 검증과 부품 선정은 남아 있습니다.',
eth:'Lite와 Standard의 공통 Ethernet 방향입니다. 링크 속도·스위치 위치·망 분리·시간 동기화는 미정입니다.',
front:'전방 주변 I/O와 전력 분배 역할입니다. 실제 채널·전류·게이트웨이 통합 여부는 추가 검토합니다.',
rear:'후방 주변 I/O와 전력 분배 역할입니다. 충전구 I/O는 고전압 충전 제어 전체를 의미하지 않습니다.',
ecu:'ESC·EPS·VCU·BMS·ACU를 모아 표시했습니다. 하나의 ECU로 통합한다는 뜻이 아닙니다.',
fi:'전방의 도어·램프·와이퍼 주변 장치입니다. 존 연결 방식은 CAN FD / LIN / 직접 I/O 후보입니다.',
ri:'후방의 도어·후미등·트렁크 주변 장치입니다. 존 연결 방식은 CAN FD / LIN / 직접 I/O 후보입니다.',
sensor:'전용 링크로 ADAS 연산부와 연결하는 방향입니다. 센서 수량과 후방 영상 처리 위치·공유 조건은 미정입니다.'
};
const root=document.getElementById('layers');
for(const l of layers){const row=document.createElement('section');row.className='layer';row.style.setProperty('--accent',l.color);row.style.setProperty('--wash',l.wash);row.innerHTML='<div class="layer-label"><span class="layer-num">LAYER '+l.n+'</span><h2>'+l.title+'</h2><small>'+l.en+'</small></div><div class="cells">'+l.nodes.map(([id,title,desc,size])=>'<button class="node '+(size||'')+'" data-node="'+id+'" aria-pressed="false"><div><strong>'+title+'</strong></div><span>'+desc+'</span></button>').join('')+'</div>';root.append(row);}
function selectView(name){const v=views[name];document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===name)));document.querySelectorAll('[data-node]').forEach(b=>{b.classList.toggle('dim',v.ids.length>0&&!v.ids.includes(b.dataset.node));b.classList.toggle('route',v.ids.includes(b.dataset.node));b.classList.remove('selected');b.setAttribute('aria-pressed','false');});document.getElementById('viewtitle').textContent=v.title;document.getElementById('viewdesc').textContent=v.desc;document.getElementById('viewnote').textContent=v.note;document.getElementById('path').innerHTML=v.steps.map(([t,d])=>'<li><strong>'+t+'</strong><small>'+d+'</small></li>').join('');document.getElementById('detail').hidden=true;}
document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>selectView(b.dataset.view)));
document.querySelectorAll('[data-node]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('[data-node]').forEach(n=>{n.classList.toggle('selected',n===b);n.setAttribute('aria-pressed',String(n===b));});const d=document.getElementById('detail');d.hidden=false;d.replaceChildren();const title=document.createElement('strong');title.textContent=b.querySelector('strong').textContent;const p=document.createElement('p');p.textContent=details[b.dataset.node];d.append(title,p);}));
document.getElementById('print').addEventListener('click',()=>window.print());selectView('all');

let diagramZoom=100;
const modeTabs=[document.getElementById('tab-layer'),document.getElementById('tab-connection')];
function setMode(connection){
  modeTabs.forEach((tab,index)=>{const active=(index===1)===connection;tab.setAttribute('aria-selected',String(active));tab.tabIndex=active?0:-1;});
  document.getElementById('layer-panel').hidden=connection;
  document.getElementById('connection-panel').hidden=!connection;
  document.getElementById('route-controls').hidden=connection;
  document.querySelector('.mobilehint').hidden=connection;
  document.getElementById('mode-description').textContent=connection?'블록 사이의 통신·제어 관계를 확인합니다.':'역할별 구성을 정렬해서 봅니다.';
}
modeTabs.forEach((tab,index)=>{
  tab.addEventListener('click',()=>setMode(index===1));
  tab.addEventListener('keydown',event=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(event.key)){event.preventDefault();const next=event.key==='Home'?0:event.key==='End'?1:1-index;setMode(next===1);modeTabs[next].focus();}});
});
function zoomDiagram(value){
  diagramZoom=Math.max(100,Math.min(250,value));
  document.getElementById('connection-image').style.width=diagramZoom+'%';
  document.getElementById('zoom-label').textContent=diagramZoom+'%';
  document.getElementById('zoom-out').disabled=diagramZoom===100;
  document.getElementById('zoom-in').disabled=diagramZoom===250;
}
document.getElementById('zoom-in').addEventListener('click',()=>zoomDiagram(diagramZoom+25));
document.getElementById('zoom-out').addEventListener('click',()=>zoomDiagram(diagramZoom-25));
document.getElementById('zoom-fit').addEventListener('click',()=>{zoomDiagram(100);document.getElementById('connection-scroll').scrollTo(0,0);});
zoomDiagram(100);
