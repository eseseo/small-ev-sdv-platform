"""Mapping specification and explicit readiness report; does not operate a vehicle bus."""
import html,json,csv,io

def validate(q,contract):
 expected={s['id']:s for s in contract['signals']}
 actual=[s['signalId'] for s in q['mappings']]
 if len(actual)!=len(set(actual)) or set(actual)!=set(expected):raise ValueError('Mapping coverage must match the Lite mock contract')
 if q['outputContract']!=contract['contractVersion']:raise ValueError('Contract version mismatch')
 for m in q['mappings']:
  c=expected[m['signalId']];o=m['output']
  if m['key']!=c['key'] or any(o[a]!=c[b] for a,b in [('type','type'),('unit','unit'),('minimum','minimum'),('maximum','maximum'),('allowedValues','enum'),('displayStaleAfterMs','staleAfterMs')]):raise ValueError('Output contract drift: '+m['signalId'])
  if m['liveEnabled']:raise ValueError('This template does not authorize live operation')
 return True

def readiness(q):
 result=[]
 for m in q['mappings']:
  s=m['source'];ev=m['evidence'];missing=[]
  for k in ('transport','busOrService','dbcOrEquivalentRef','documentRevision','timestampDefinition'):
   if s[k] is None:missing.append(k)
  if s['transport'] in ('CAN','CAN FD'):
   for k in ('messageId','payloadBytes','startBit','bitLength','byteOrder','signed','invalidRawValues'):
    if s[k] is None:missing.append(k)
   if m['output']['type']=='enum':
    if s['enumMap'] is None:missing.append('enumMap')
   else:
    for k in ('factor','offset'):
     if s[k] is None:missing.append(k)
  elif s['transport'] is not None:missing.append('nonCANServiceSchemaReview')
  for k in ('supplierAccessConfirmed','mappingReviewed','decodeTestPassed','vehicleTestPassed'):
   if ev[k] is not True:missing.append(k)
  for k in ('sampleInput','expectedOutput'):
   if ev[k] is None:missing.append(k)
  result.append({'id':m['id'],'signalId':m['signalId'],'key':m['key'],'evidenceComplete':not missing,'liveEnabled':m['liveEnabled'],'missing':missing})
 return {'status':'draft','mappedSignals':len(result),'evidenceCompleteCount':sum(x['evidenceComplete'] for x in result),'liveEnabledCount':sum(x['liveEnabled'] for x in result),'scope':'문서/증거 누락 검사. 명세 진위·디코더 정확성·차량 안전성의 자동 판정이 아님.','signals':result}

def render(d):
 q=json.loads((d/'lite-adapter-mapping.json').read_text());c=json.loads((d/'lite-status-mock-contract.json').read_text());validate(q,c);r=readiness(q);e=lambda x:html.escape(str(x))
 def table(head,rows):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
 rows=''
 for m in q['mappings']:
  o=m['output'];output=o['type']+' / '+(o['unit'] or '단위 없음')+' / '+(' | '.join(o['allowedValues']) if o['allowedValues'] else '범위 '+str(o['minimum'])+'..'+str(o['maximum']))
  rows+='<tr><td><b>'+e(m['signalId']+' · '+m['name'])+'</b><p><code>'+e(m['key'])+'</code></p></td><td>'+e(m['sourceEcuProposal'])+'<p class="muted">원천 제안 · 실차 미확인</p></td><td>'+e(m['receiveFromVehicle'])+'<details><summary>공급사 기입 필드</summary><p>버스·메시지 ID·길이·비트·엔디언·부호·스케일·무효값·송신/이벤트 주기: 모두 미정</p><p>명세 파일·개정·입력 예제·기대 정답·정식 접근권: 미확인</p></details></td><td>'+e(m['normalizationRule'])+'<p>'+e(output)+'</p></td><td>'+e(str(o['displayStaleAfterMs'])+'ms · 조회 화면 제안')+'<p>원천 시각/수신 시각 구분</p></td><td><b>실차 비활성</b><p>원차 매핑/시험 증거 미확보</p></td></tr>'
 style='''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#162d46;font:18px/1.65 system-ui}main{max-width:1800px;margin:auto;padding:28px}nav{display:flex;flex-wrap:wrap;gap:22px}a{color:#1456a4}header,section{background:white;border:1px solid #c9d9ea;border-radius:20px;padding:28px;margin:24px 0}h1{font-size:40px;line-height:1.3}h2{font-size:29px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.card{padding:22px;background:#edf4ff;border-top:5px solid #2461c4;border-radius:13px}.card b{display:block;font-size:31px}.notice{background:#fff3d5;padding:20px;border-left:6px solid #ac7600}.scroll{overflow:auto}table{width:100%;min-width:1250px;border-collapse:collapse}th,td{padding:16px;border-bottom:1px solid #d2deeb;text-align:left;vertical-align:top}th{background:#193c62;color:white}td{min-width:160px}tbody tr:nth-child(even){background:#f5f8fc}summary{cursor:pointer;color:#1555a0;font-weight:600}code{overflow-wrap:anywhere}.muted{color:#5f748b}li{margin:10px 0}.toolbar{display:flex;gap:20px;flex-wrap:wrap}button{font:inherit;padding:10px 18px;border:1px solid #a0b4cb;border-radius:9px;background:white;color:#193c62;cursor:pointer}@media(max-width:750px){main{padding:12px}header,section{padding:18px}.cards{grid-template-columns:1fr}h1{font-size:30px}}@media print{body{background:white;font-size:10px}nav,.toolbar{display:none}table{min-width:0;font-size:9px}td,th{padding:5px;min-width:0}.scroll{overflow:visible}}'''
 page='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 차량 어댑터 · 신호/진단 매핑 명세</title><style>'''+style+'''</style></head><body><main><nav><a href="/">전체 설계</a><a href="/lite-status-mock">모의 조회</a><a href="/lite-interface-register">필수 신호·진단</a><a href="/lite-sdv-allocation#connected">시스템 아키텍처</a><a href="#mapping">12신호 매핑</a><a href="#diagnostics">진단 매핑</a></nav><header><p>LITE / VEHICLE ADAPTER MAPPING</p><h1>원차 입력에서 Lite 조회 데이터까지<br>어댑터 매핑 명세</h1><p>기존 차량에서 받을 입력 명세와 우리가 구현할 변환 규칙을 신호별로 연결했습니다.</p><div class="cards"><div class="card">조회 출력 정의<b>12 / 12</b>모의 조회 계약과 ID·형식·단위·만료 일치</div><div class="card">원차 증거 확보<b>0 / 12</b>실제 인코딩·권한·예제·실차 시험 미확인</div><div class="card">실차 활성 매핑<b>0 / 12</b>원차 데이터 경로 기본 비활성</div></div><p class="notice">명세 초안입니다. CAN ID·비트 위치·스케일·DID·ECU 주소를 추정해 채우지 않았습니다. 원차의 정확한 입력을 받으면 이 표를 채워 디코더와 조회 어댑터를 구현합니다.</p></header><section><h2>입력에서 출력까지 처리 순서와 담당</h2>'''+table(['단계','우리가 확인/구현할 처리','담당'],q['decode_sequence'])+'''<p class="notice">조회 만료값은 화면용 제안입니다. ADAS·기동·제동·충전 안전 제어의 주기/타임아웃으로 사용하지 않습니다. 조회 어댑터가 기존 차량 제어권을 가져오는 구조가 아닙니다.</p></section><section id="mapping"><h2>12개 신호 매핑</h2><div class="toolbar"><a href="/lite-adapter-mapping.json">매핑 원본 JSON</a><a href="/lite-adapter-mapping.csv">공급사 기입용 CSV</a><a href="/lite-adapter-readiness.json">누락/준비 상태 JSON</a><button onclick="window.print()">인쇄 / PDF</button></div><p>아래 표의 출력은 모의 조회 계약 <code>'''+e(q['outputContract'])+'''</code>와 연결됩니다. 원차가 CAN인지 Ethernet 서비스인지, 진단 조회로 제공하는지는 공급사 명세로 결정합니다.</p><div class="scroll"><table><thead><tr><th>출력 신호</th><th>원천 ECU 제안</th><th>기존 차량에서 받을 입력</th><th>우리 변환 규칙 / 출력</th><th>시간·조회 품질</th><th>현재 상태</th></tr></thead><tbody>'''+rows+'''</tbody></table></div></section><section id="diagnostics"><h2>조회용 진단 어댑터 매핑</h2><p>UDS(Unified Diagnostic Services, 통합 진단 서비스) 지원·ECU 주소·DID(Data Identifier, 진단 데이터 식별자)·응답 형식·세션/응답 시간은 모두 원차 자료가 필요합니다. 고장코드 삭제·리셋·작동 시험·기존 ECU 플래시는 이번 조회 매핑에서 제외합니다.</p>'''+table(['인터페이스','기존 차량에서 받을 것','우리 개발','주소/세션/권한','운용 경계'],[[x['interfaceId']+' · '+x['name'],x['receive'],x['develop'],'주소·요청/응답·세션·권한 문서 미정',x['priority']+' / 기본 비활성'] for x in q['diagnostics']])+'''</section><section><h2>아직 풀어야 할 입력 조건</h2>'''+table(['항목','현재 판단','결정 시점'],q['open_decisions'])+'''<h2>기존 차량에서 받을 자료 · 기입 목록</h2><ul>'''+''.join('<li>'+e(x)+'</li>' for x in q['supplier_fill_fields'])+'''</ul><p>자료 요청서를 발송하거나 공급사와 접촉하지 않았습니다. 현재는 기입 가능한 명세와 우리 개발 경계를 준비한 단계입니다.</p><h2>완료 판단 기준</h2><p>매핑 명세 검토·정식 접근권·입력/정답 데이터·디코딩 시험·실차 통합 결과가 각각 필요합니다. 자동 누락 검사는 명세 진위나 차량 안전성을 인증하지 않습니다. 실행 활성화는 별도 통합 검토 대상입니다.</p><p class="notice"><b>다음: 합성 입력 프레임 디코더 시험</b><br>실제 원차 명세를 기다리는 동안 별도로 표시한 시험용 프레임 규격으로 비트/단위/무효값 변환을 구현하고, 기존 조회 화면까지 연결할 수 있습니다. 시험용 ID·인코딩은 원차 매핑과 분리해 관리합니다.</p></section></main></body></html>'''
 csvout=io.StringIO(newline='');w=csv.writer(csvout);w.writerow(['signalId','key','name','원천 ECU 제안','bus','messageId','startBit','bitLength','byteOrder','signed','factor','offset','invalidRawValues','periodMs','문서/개정','제공받을 내용','우리 변환 규칙','상태'])
 for m in q['mappings']:w.writerow([m['signalId'],m['key'],m['name'],m['sourceEcuProposal']]+['']*11+[m['receiveFromVehicle'],m['normalizationRule'],'未確認'.replace('未確認','미확인·실차 비활성')])
 return {d/'lite-adapter-mapping.html':page,d/'lite-adapter-mapping.csv':'\ufeff'+csvout.getvalue(),d/'lite-adapter-readiness.json':json.dumps(r,ensure_ascii=False,indent=2)+'\n'}
