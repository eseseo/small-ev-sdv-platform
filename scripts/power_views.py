"""Power-state, ECU matrix and functional mapping views from canonical JSON."""
import json,html,textwrap
from pathlib import Path
E=lambda s:html.escape(str(s))
def render(d):
 states=json.loads((d/'lite-power-states.json').read_text());mapping=json.loads((d/'lite-ecu-power-map.json').read_text());modes=mapping['modes']
 assert [x['id'] for x in states['states']]==modes
 for row in mapping['rows']:
  assert set(row['states'])==set(modes)
  assert set(row['states'].values())<=set(mapping['legend'])
 def table(headers,rows):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+E(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+E(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
 state='<h2>전원 상태 · SSOT 자동 생성</h2><p>차량 모드와 실제 HV 접촉기 상태는 별도 확인합니다. 검토 초안·임계치 미확정.</p>'+table(['모드','진입 조건','HV 정책','LV 정책','다음 전이'],[[x['id']+' '+x['label'],x['entryGuard'],x['hvPolicy'],x['lvPolicy'],x['exit']] for x in states['states']])
 matrix='<h2>ECU 전원 상태 · SSOT 자동 생성</h2><p>ON 작동 / S 절전·필요 감시 / OFF 기능 전원 차단 목표 / C 조건부. 그룹은 단일 차단 회로를 의미하지 않습니다. P8 종료 완료 후 P0 전환. 비상 기능 유지 정책은 별도 검증.</p>'+table(['ECU 그룹',*modes],[[r['group'],*[r['states'][m] for m in modes]] for r in mapping['rows']])
 H=170+len(mapping['rows'])*110
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 {H}" role="img" aria-label="Lite ECU 전원과 통신 매핑"><style>text{{font-family:system-ui,sans-serif;fill:#172940;font-size:18px}}rect{{fill:#fff;stroke:#9eb2cc;stroke-width:2}}</style><rect width="1320" height="{H}" rx="20" style="fill:#f3f7fc"/><text x="30" y="40" style="font-size:26px;font-weight:700">Lite 전원·통신 기능 매핑 · SSOT</text><text x="30" y="76">설계 제안 / 분기 정격·배선 미확정 / 실제 하네스 토폴로지 아님</text>']
 for x,label in [(30,'전원 보호 분기'),(460,'ECU 그룹'),(900,'통신 대상·방식')]:svg.append(f'<text x="{x}" y="120">{label}</text>')
 for i,r in enumerate(mapping['rows']):
  y=145+i*110
  for x,w,key in [(30,350,'powerBranchProposal'),(460,350,'group'),(900,390,'communicationProposal')]:
   svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="82" rx="12"/>')
   for j,line in enumerate(textwrap.wrap(r[key],width=24)):svg.append(f'<text x="{x+14}" y="{y+31+j*25}">{E(line)}</text>')
  svg.append(f'<path d="M380 {y+41}H460" stroke="#16889a" stroke-width="5"/><path d="M810 {y+41}H900" stroke="#c28b00" stroke-width="5"/>')
 svg.append('</svg>')
 return {'state_view':state,'matrix_view':matrix,'integrated_svg':''.join(svg)}
