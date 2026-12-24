"""Orthogonal, port-based diagram. Geometry is checked against unrelated node boxes."""
import html
COLORS={'eth':'#f6c800','can':'#cd324e','sensor':'#8350c8','local':'#60758c','wireless':'#12888b'}
def validate(q):
 nodes={n['id']:n for n in q['nodes']}
 for edge in q['connections']:
  pts=edge['points'];assert len(pts)>=2
  for a,b in zip(pts,pts[1:]):
   assert a[0]==b[0] or a[1]==b[1],edge['id']+' non-orthogonal'
   for nid,n in nodes.items():
    if nid in (edge['source'],edge['target']):continue
    x,y,w,h=[n[k] for k in ('x','y','w','h')]
    hit=(a[0]==b[0] and x<a[0]<x+w and max(min(a[1],b[1]),y)<min(max(a[1],b[1]),y+h)) or (a[1]==b[1] and y<a[1]<y+h and max(min(a[0],b[0]),x)<min(max(a[0],b[0]),x+w))
    assert not hit,(edge['id'],nid,'line through unrelated box')
  for pt,nid in [(pts[0],edge['source']),(pts[-1],edge['target'])]:
   n=nodes[nid];x,y,w,h=[n[k] for k in ('x','y','w','h')]
   assert (pt[0] in (x,x+w) and y<=pt[1]<=y+h) or (pt[1] in (y,y+h) and x<=pt[0]<=x+w),(edge['id'],'unattached port')
 return True

def render_svg(q):
 validate(q);e=lambda x:html.escape(str(x));parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1800 1530" role="img" aria-labelledby="diagram-title diagram-desc"><title id="diagram-title">Lite SDV 최소 기능 배치도</title><desc id="diagram-desc">기존 차량과 우리 개발 기능을 구분한 직각 연결도。화살표는 데이터/요청과 결과의 방향。실제 부품/배선은 미확정。</desc><style>text{font-family:system-ui,sans-serif;fill:#142b45}.node{cursor:pointer}.node:focus rect{stroke-width:5}.tag{font-size:18px;font-weight:700}.title{font-size:28px;font-weight:750}.body{font-size:24px}.wirelabel{font-size:20px;font-weight:650}</style><defs>']
 for kind,color in COLORS.items():
  parts.append(f'<marker id="end-{kind}" viewBox="0 0 16 16" refX="15" refY="8" markerWidth="17" markerHeight="17" orient="auto" markerUnits="userSpaceOnUse"><path d="M1 1 L15 8 L1 15 Z" fill="{color}" stroke="'+('#6c5700' if kind=='eth' else color)+'" stroke-width="1.5"/></marker>')
  parts.append(f'<marker id="start-{kind}" viewBox="0 0 16 16" refX="1" refY="8" markerWidth="17" markerHeight="17" orient="auto" markerUnits="userSpaceOnUse"><path d="M15 1 L1 8 L15 15 Z" fill="{color}" stroke="'+('#6c5700' if kind=='eth' else color)+'" stroke-width="1.5"/></marker>')
 parts.append('</defs><rect width="1800" height="1530" fill="#fff"/><rect x="20" y="240" width="1760" height="1170" rx="28" fill="#f7f9fc" stroke="#d1dbe8" stroke-width="2"/><text x="40" y="225" font-size="23" font-weight="700">車両内部</text>'.replace('車両内部','차량 내부 · 기능 배치 초안 / 실물 ECU·배선 미확정'))
 for edge in q['connections']:
  k=edge['kind'];path='M'+' L'.join(' '.join(map(str,pt)) for pt in edge['points'])
  parts.append(f'<g data-edge="{edge["id"]}"><title>{e(edge["id"]+" · "+edge["data"])}</title>')
  if k=='eth':parts.append(f'<path d="{path}" fill="none" stroke="#6c5700" stroke-width="11" stroke-linejoin="round"/>')
  parts.append(f'<path d="{path}" fill="none" stroke="{COLORS[k]}" stroke-width="5" stroke-linejoin="round" marker-end="url(#end-{k})"'+(f' marker-start="url(#start-{k})"' if edge['bidirectional'] else '')+(' stroke-dasharray="10 7"' if k in ('local','wireless') else '')+'/></g>')
 labels=[(752,105,'서비스 조회/알림'),(350,260,'LTE / 5G'),(1010,215,'로컬 인증/결과'),(55,465,'Ethernet · 개별 링크'),(748,462,'인증/결과'),(1525,465,'법정 센서 · 조건부'),(1458,752,'법정 기능 요청'),(1458,787,'실행 상태/거부'),(48,1020,'Ethernet 개별 포트 · 원차 종단/어댑터 확인 필요'),(1120,1080,'Ethernet 개별 링크 · 제안')]
 for x,y,t in labels:
  parts.append(f'<rect x="{x-9}" y="{y-24}" width="{len(t)*12+25}" height="34" rx="7" fill="white"/><text x="{x}" y="{y}" class="wirelabel">{e(t)}</text>')
 colors={'ours':('#edf4ff','#2563eb','우리 개발'),'existing':('#f1f5f9','#65758b','기존 차량 재사용'),'joint':('#fff8e6','#b9800b','공동 통합 · 확인 필요')}
 for n in q['nodes']:
  bg,stroke,tag=colors[n['kind']];x,y,w,h=[n[k] for k in ('x','y','w','h')]
  parts.append(f'<g class="node" data-node="{n["id"]}" tabindex="0" role="button" aria-label="{e(n["title"])} 상세"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="{bg}" stroke="{stroke}" stroke-width="3"'+(' stroke-dasharray="10 5"' if n['kind']=='joint' else '')+f'/><text x="{x+24}" y="{y+29}" class="tag" style="fill:{stroke}">{tag}</text><text x="{x+24}" y="{y+66}" class="title">{e(n["title"])}</text>')
  lines=n['lines'][:1] if h==120 else n['lines'];start=y+101 if h==120 else y+104;step=36 if h>220 else 30
  for i,line in enumerate(lines):parts.append(f'<text x="{x+24}" y="{start+i*step}" class="body">{e(line)}</text>')
  if h>220:parts.append(f'<text x="{x+24}" y="{y+h-22}" class="tag">{e(n["owner"])}</text>')
  parts.append('</g>')
 parts.append('<text x="40" y="1455" font-size="23">양방향'+' 화살표 = 요청/상태·결과 교환 · 일반 앱의 제어 권한을 뜻하지 않음</text><text x="40" y="1495" font-size="22">노랑 Ethernet · 빨강 CAN · 보라 센서 전용 · Ethernet은 선을 공유하는 버스가 아닌 개별 포트 연결 제안</text></svg>')
 return ''.join(parts)
