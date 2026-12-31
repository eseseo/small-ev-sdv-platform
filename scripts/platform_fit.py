"""Public evidence and unanswered supplier questions for the multi-market Lite."""
import collections
import html
import json


def render(d):
    q=json.loads((d/'lite-air-platform-fit.json').read_text())
    market=json.loads((d/'lite-market-strategy.json').read_text())
    if market['launch_country'] is not None:
        raise ValueError('This review cannot select the first launch country')
    e=lambda x:html.escape(str(x))
    sources={s['id']:s for s in q['sources']}
    counts=collections.Counter(x['status'] for x in q['rows'])
    for x in q['rows']:
        if any(s not in sources for s in x['sources']):raise ValueError('Unknown evidence reference')
    def refs(ids):
        return ' · '.join('<a href="'+e(sources[i]['url'])+'">'+e(i)+'</a>' for i in ids) or '업체 증빙 필요'
    public='<div class="scroll"><table><thead><tr><th>항목</th><th>요구</th><th>공개자료로 확인한 내용</th><th>판정</th><th>근거</th></tr></thead><tbody>'
    questions='<div class="scroll"><table><thead><tr><th>질문 / 우선순위</th><th>업체에 확인할 내용</th><th>받아야 할 증빙</th><th>검토 역할</th><th>답변 상태</th></tr></thead><tbody>'
    for x in q['rows']:
        public+='<tr><th>'+e(x['id']+' · '+x['area'])+'</th><td>'+e(x['requirement'])+'</td><td>'+e(x['public'])+'</td><td><strong>'+e(x['status'])+'</strong></td><td>'+refs(x['sources'])+'</td></tr>'
        key=x['question'].split(':')[0]
        priority='우선 확인' if key in q['priority_questions'] else '상세 확인'
        questions+='<tr id="'+e(key)+'"><th>'+e(key)+'<br>'+priority+'</th><td>'+e(x['question'].split(':',1)[1].strip())+'</td><td>'+e(x['evidence'])+'</td><td>'+e(x['owner'])+'</td><td>미발송 · 미수신</td></tr>'
    public+='</tbody></table></div>';questions+='</tbody></table></div>'
    region_cards=''.join('<article><h3>'+e(x['name'])+'</h3><p class="use">'+e(x['use_case'])+'</p><p>'+e(x['review'])+'</p><p>'+e(x['price'])+'</p><b>'+e(x['decision'])+'</b><p>'+refs(x['sources'])+'</p></article>' for x in market['regions'])
    style='''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#142b44;font:20px/1.7 system-ui,sans-serif}main{max-width:1800px;margin:auto;padding:28px}nav{display:flex;flex-wrap:wrap;gap:22px}a{color:#1757a3}header,section{background:#fff;padding:30px;border:1px solid #c8d7e7;border-radius:18px;margin:22px 0}h1{font-size:42px;line-height:1.25}h2{font-size:30px}.notice{padding:22px;border-left:6px solid #ac6800;background:#fff1d2}.targets{display:grid;grid-template-columns:1fr 1fr;gap:18px}.targets article{padding:22px;border:1px solid #c8d7e7;border-top:6px solid #176079;border-radius:13px;background:#f7faff}.targets h3{margin-top:0}.use{color:#315b7d;font-weight:700}.metrics{display:flex;flex-wrap:wrap;gap:16px}.metric{background:#173c64;color:white;border-radius:13px;padding:20px;flex:1;min-width:230px}.metric strong{display:block;font-size:30px}.scroll{overflow:auto}table{width:100%;min-width:1100px;border-collapse:collapse}th,td{padding:17px;text-align:left;vertical-align:top;border-bottom:1px solid #ccdae9}thead th{background:#173c64;color:#fff}tbody tr:nth-child(even){background:#f1f6fc}tbody th{min-width:150px}li{margin:12px 0}.links{display:flex;gap:22px;flex-wrap:wrap}@media(max-width:850px){main{padding:12px}header,section{padding:20px}.targets{grid-template-columns:1fr}}@media print{nav,.sdv-reading-tools{display:none!important}.scroll{overflow:visible}table{min-width:0}body{background:white}.targets{grid-template-columns:1fr 1fr}section{break-inside:auto}}
'''
    page='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Air EV 플랫폼 적합성 · 다지역 타깃</title><style>'+style+'</style></head><body><main><nav><a href="/">전체 설계</a><a href="/lite-kr-cl-safety-gap">한국·칠레 안전 사양 차이</a><a href="/lite-country-market-review">국가별 가격·안전 비교</a><a href="/lite-platform-requirements">플랫폼 요구조건 한 장</a><a href="/lite-battery-tradeoff">배터리 비용 비교</a><a href="/lite-interface-register">신호·진단 상세</a></nav>'
    page+='<header><p>'+e(q['id'])+' · '+e(q['checked_date'])+' · 공개자료 대조 / 업체 문의 미발송</p><h1>타깃은 다지역.<br>Air EV는 아직 검증할 플랫폼 후보입니다.</h1><p><b>유럽 · 신흥국(동남아/남미) · 아시아 도심 세컨카.</b> 첫 출시국과 차량 분류는 미선정입니다.</p><p class="notice">'+e(market['philippines_role'])+' 기존 약 €6,420 공급가 상한은 필리핀 세제·1,000대 개발비 회수 가정의 산식이며, 모든 시장의 공통 상한이 아닙니다. €9,990 목표는 국가별로 다시 계산해야 합니다.</p><p>'+e(q['verdict'])+'</p><div class="metrics">'+''.join('<div class="metric"><strong>'+e(k)+' '+str(counts[k])+'개</strong><span>공개자료 상태 구분 · 개발 완료율 아님</span></div>' for k in ['공개 제원 확인','부분 확인','업체 확인 필요'])+'</div><p>'+e(q['reference'])+'</p><div class="links"><a href="#markets">타깃 범위</a><a href="#public">공개자료 체크표</a><a href="#questions">업체 질문·증빙</a></div></header>'
    page+='<section id="markets"><h2>제품 타깃과 첫 판매국을 구분합니다</h2><div class="targets">'+region_cards+'</div><p>하나의 공통 플랫폼을 검토하되, 안전·충전·좌/우핸들·통신·언어·인증·세금·보증은 국가별 변형과 사업 조건으로 관리합니다. 특정 국가의 낮은 세금이 전체 제품 타깃을 결정하지 않습니다.</p></section>'
    page+='<section id="public"><h2>공개자료 적합성 체크표</h2><p>‘공개 제원 확인’은 카탈로그의 해당 항목 확인이며 실차 검증·판매 승인·공급 계약 충족을 뜻하지 않습니다. ‘부분 확인’은 기능이 있어도 우리 사용 조건·연동·지역 적합성까지 증명되지 않은 상태입니다. 공개 명세를 확보하지 못한 항목은 불가능으로 단정하지 않습니다.</p>'+public+'<p class="notice">지역형 혼용 금지: 인도네시아4인승 페이지에 있는 팩 전압·안전 구성은 중국형2인승 제원이 아닙니다. 현재2인승의 팩 전압·차량 통신망을 확인하기 전 기존400V 또는 특정 통신 구조를 원차 확정 사양으로 사용하지 않습니다.</p></section>'
    page+='<section id="questions"><h2>업체에 물어봐야 할 질문과 받아야 할 자료</h2><p>발송 준비용 목록입니다. 업체에 연락하지 않았고 지원 여부·견적 답변을 받지 않았습니다. 우선 확인 질문은 현재 공급 형식, 국가별 안전/승인 구성, 정식 데이터 연결과 키 연동, 가격·권리, 지역 변형입니다.</p>'+questions+'<p>보안 접근은 제조사가 승인한 인증·권한 경로로 통합합니다. 신호/진단 명세 제공과 실제 사용·재배포 권한을 구분하고, 원차 앱 존재만으로 우리 서버·앱 연결이 가능하다고 처리하지 않습니다.</p></section>'
    page+='<section><h2>현재 판단과 바로 다음 단계</h2><ul><li><b>기본 제원 후보 적합:</b>2인승·작은 차체·최고100km/h·완속 방향은 참고할 수 있습니다.</li><li><b>채택 판정 보류:</b>다지역 승인·정식 SDV 연결·키·개발/판매권·원가가 핵심 미확인 조건입니다. 유럽은 현재 속도 목표에서 별도 승인/안전 구성이 특히 중요합니다.</li><li><b>다음:</b>'+e(q['next'])+'</li></ul><p><a href="/lite-air-platform-fit.json">적합성·질문 원본</a> · <a href="/lite-market-strategy.json">타깃 범위 원본</a> · <a href="/lite-philippines-review">필리핀 비교 시나리오</a></p></section>'
    page+='<section><h2>공식 근거·용어</h2><ul>'+''.join('<li id="source-'+e(s['id'])+'"><b>'+e(s['id'])+'</b> · <a href="'+e(s['url'])+'">'+e(s['title'])+'</a><br>'+e(s['note'])+'</li>' for s in q['sources'])+'</ul><p>SGMW = SAIC-GM-Wuling Automobile, 상하이자동차·제너럴모터스·우링 합작사. SDV = Software-Defined Vehicle, 소프트웨어 중심 차량. NFC = Near Field Communication, 근거리무선통신. API = Application Programming Interface, 소프트웨어 연결 규약. L7e-C는 유럽의 폐쇄형 사륜차 분류입니다.</p></section></main></body></html>'
    return {d/'lite-air-platform-fit.html':page}
