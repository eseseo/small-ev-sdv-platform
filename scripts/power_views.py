"""Readable Korean power-state, ECU matrix and functional mapping views from SSOT."""
import json,html,unicodedata
E=lambda s:html.escape(str(s))
def lines(text,width=480,font=25):
 out=[];line='';size=0
 for ch in text:
  w=font if unicodedata.east_asian_width(ch) in ('W','F') else font*.56
  if size+w>width and line:out.append(line.strip());line='';size=0
  line+=ch;size+=w
 if line:out.append(line.strip())
 return out

def low_voltage_svg():
 s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1900 1120" role="img" aria-label="저전압 전원 보호·분배 기능도"><defs><marker id="power-arrow" viewBox="0 0 14 14" refX="13" refY="7" markerWidth="18" markerHeight="18" orient="auto" markerUnits="userSpaceOnUse"><path d="M1 1 L13 7 L1 13 Z" fill="#087d8d"/></marker></defs><style>text{font-family:system-ui,sans-serif;fill:#142b45}.head{font-size:34px;font-weight:750}.body{font-size:26px}.small{font-size:23px}</style><rect width="1900" height="1120" rx="24" fill="#f4f8fc"/><text x="45" y="65" class="head">저전압 전원 · 용도별 보호와 분배</text><text x="45" y="112" class="small">전압·정격·퓨즈·배선 미확정 · 같은 저전압 전원을 용도별로 구분한 기능도</text>']
 def box(x,y,w,h,title,body,color='#eaf3ff'):
  s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{color}" stroke="#91aac5" stroke-width="2"/>')
  for i,line in enumerate(lines(title,w-40,28)):s.append(f'<text x="{x+20}" y="{y+42+i*34}" style="font-size:28px;font-weight:700">{E(line)}</text>')
  for i,line in enumerate(lines(body,w-40,25)):s.append(f'<text x="{x+20}" y="{y+h-55+i*31}" class="body">{E(line)}</text>')
 for path in ['M430 330 V390 H820 V450','M1470 330 V390 H1080 V450','M950 590 V690']:
  s.append(f'<path d="{path}" fill="none" stroke="#087d8d" stroke-width="7" marker-end="url(#power-arrow)"/>')
 s.append('<path d="M205 690 H1685" stroke="#087d8d" stroke-width="7"/>')
 for x in [205,575,945,1315,1685]:s.append(f'<path d="M{x} 690 V770" stroke="#087d8d" stroke-width="7" marker-end="url(#power-arrow)"/>')
 box(120,180,620,150,'고전압 → 저전압 변환기','고전압 활성 시 저전압 전력 공급')
 box(1160,180,620,150,'저전압 배터리','기동·버퍼·필요한 유지 전원')
 box(650,450,600,140,'저전압 보호·분배','전원별 보호·전류 감시·선택 차단')
 items=[('상시·깨우기 전원','키·감지·필요 감시'),('차량 제어·보호 전원','기존 차량·보호 제어기'),('화면·서비스 전원','서비스 컴퓨터·화면'),('법정 안전 전원','적용 시 필요한 장치'),('바디·부하별 전원','조명·모터·개별 부하')]
 for i,(title,body) in enumerate(items):box(40+i*370,770,330,190,title,body,'#fff5dc' if i==3 else '#fff')
 s.append('<text x="45" y="1025" class="body">상시 전원 공급 ≠ 모든 장치 상시 실행 · 기능 묶음 ≠ 단일 퓨즈/차단 회로</text><text x="45" y="1070" class="small">법정 안전 장치는 판매국·차량 분류에 따라 적용 · 운행 중 필요한 기능은 원차 보호·작동 요구 준수</text></svg>')
 return ''.join(s)

def render(d):
 states=json.loads((d/'lite-power-states.json').read_text());mapping=json.loads((d/'lite-ecu-power-map.json').read_text());modes=mapping['modes'];labels={x['id']:x['label'] for x in states['states']}
 assert list(labels)==modes
 for row in mapping['rows']:
  assert set(row['states'])==set(modes)
  assert set(row['states'].values())<=set(mapping['legend'])
 def table(headers,rows):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+E(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+E(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
 def readable(x):
  for a,b in [('HV','고전압'),('LV','저전압'),('DC/DC','직류 전압 변환기'),('TCU','외부 통신 장치'),('MCU','제어기'),('wake','깨우기'),('self-test','자체 점검'),('OPEN','차단 확인'),('ACTIVE','활성'),('OFF','정지'),('ON','작동')]:x=x.replace(a,b)
  return x
 state='<h2>차량 전원 상태</h2><p>차량 모드와 실제 고전압 접촉기 상태는 별도 확인합니다. 임계치와 실제 장치 구성은 미확정입니다.</p>'+table(['모드','진입 조건','고전압 상태','저전압 상태','다음 전이'],[[labels[x['id']]+' ('+x['id']+')',readable(x['entryGuard']),readable(x['hvPolicy']),readable(x['lvPolicy']),readable(x['exit'])] for x in states['states']])
 names={'ON':'작동','S':'절전·필요 감시','OFF':'기능 전원 차단 목표','C':'조건부 적용/작동'}
 matrix='<h2>장치별 전원 상태</h2><p>조건부 법정 안전 장치는 해당 시장에서 필요한 경우 원차의 작동·보호 요구를 따릅니다. 기능 묶음은 단일 차단 회로를 뜻하지 않습니다.</p>'+table(['장치 / 기능',*[labels[m]+' ('+m+')' for m in modes]],[[r['group'],*[names[r['states'][m]] for m in modes]] for r in mapping['rows']])
 H=240+len(mapping['rows'])*166
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1900 {H}" role="img" aria-label="한글 용도로 정리한 전원·장치·통신 연결도"><defs><marker id="map-power-tip" viewBox="0 0 14 14" refX="13" refY="7" markerWidth="18" markerHeight="18" orient="auto" markerUnits="userSpaceOnUse"><path d="M1 1 L13 7 L1 13 Z" fill="#087d8d"/></marker><marker id="map-data-tip" viewBox="0 0 14 14" refX="13" refY="7" markerWidth="18" markerHeight="18" orient="auto" markerUnits="userSpaceOnUse"><path d="M1 1 L13 7 L1 13 Z" fill="#60758b"/></marker></defs><style>text{{font-family:system-ui,sans-serif;fill:#142b45;font-size:25px}}</style><rect width="1900" height="{H}" rx="24" fill="#f3f7fc"/><text x="35" y="55" style="font-size:34px;font-weight:750">전원·장치·통신 연결도 · 최신 Lite</text><text x="35" y="102">청록: 전원 공급 관계 / 회색: 통신 기능 연계 · 실제 회로·배선·정격 미확정</text>']
 for x,label in [(35,'전원 용도와 보호'),(675,'장치 / 기능'),(1315,'통신 대상과 방식')]:svg.append(f'<text x="{x}" y="159" style="font-size:28px;font-weight:700">{label}</text>')
 for i,r in enumerate(mapping['rows']):
  y=195+i*166;conditional='applicability' in r
  for x,w,key in [(35,535,'powerBranchProposal'),(675,535,'group'),(1315,550,'communicationProposal')]:
   wrap=lines(r[key],w-42,25);assert len(wrap)<=3,(r['group'],key,wrap)
   svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="124" rx="16" fill="'+('#fff5dc' if conditional else '#fff')+'" stroke="#91aac5" stroke-width="2"/>')
   for j,line in enumerate(wrap):svg.append(f'<text x="{x+20}" y="{y+37+j*33}">{E(line)}</text>')
  svg.append(f'<path d="M570 {y+62}H675" stroke="#087d8d" stroke-width="6" marker-end="url(#map-power-tip)"/><path d="M1210 {y+62}H1315" stroke="#60758b" stroke-width="6" marker-end="url(#map-data-tip)"/>')
 svg.append(f'<text x="35" y="{H-24}">주황 배경: 법규/차량 구성에 따라 적용 · 상시 공급과 상시 실행은 별도 · 각 장치의 고장/차단 영향 검증 필요</text></svg>')
 columns = [('powerBranchProposal','전원 용도와 보호'), ('group','장치 / 기능'), ('communicationProposal','통신 대상과 방식')]
 flow = ['<div class="power-flow"><div class="power-head">' + ''.join(f'<b>{label}</b>' for _,label in columns) + '</div>']
 for row in mapping['rows']:
  kind = ' conditional' if 'applicability' in row else ''
  flow.append(f'<div class="power-row{kind}">')
  for key,label in columns:
   flow.append(f'<div><small>{label}</small>{E(row[key])}</div>')
  flow.append('</div>')
 flow.append('</div>')
 return {'integrated_flow':''.join(flow),'state_view':state,'matrix_view':matrix,'integrated_svg':''.join(svg),'low_voltage_svg':low_voltage_svg()}
