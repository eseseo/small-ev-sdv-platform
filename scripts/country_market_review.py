"""Country-specific landed-cost ceilings. Budget scenarios, never supplier quotes."""
import html
import json


def calculate(q, ph, country, case, volume=None):
    n = volume if volume is not None else q['assumptions']['volume']
    if n <= 0:
        raise ValueError('Recovery volume must be positive')
    b = ph['budget']
    recurring = sum(x['eur_per_vehicle'] for x in b['recurring_allocations'])
    reserve = recurring + (b['illustrative_nre_eur'] + q['assumptions']['country_approval_budget_eur']) / n
    # Both ordinary and countervailing EU duties use the same customs value.
    factor = (1 + case['duty'] + case.get('countervailing', 0)) * (1 + case.get('excise_effective', 0))
    net = q['assumptions']['retail_eur'] / (1 + country['vat'])
    compliant = (net - reserve) / factor - country['freight_eur']
    return dict(volume=n, reserve_eur=round(reserve, 2), retail_net_eur=round(net, 2),
                compliant_fob_ceiling_eur=round(compliant, 2),
                donor_fob_ceiling_eur=round(compliant-q['assumptions']['factory_safety_allowance_eur'], 2),
                extra_local_cost_100_eur_effect=round(100/factor, 2),
                retail_at_reference_eur=round(((q['assumptions']['reference_compliant_fob_eur']+country['freight_eur'])*factor+reserve)*(1+country['vat']), 2),
                actual_quote_eur=None, sale_approved=False)


def render(d):
    q=json.loads((d/'lite-country-market-review.json').read_text())
    ph=json.loads((d/'lite-philippines-review.json').read_text())
    e=lambda x:html.escape(str(x))
    money=lambda x:'€'+format(x, ',.0f')
    results={c['id']:[dict(name=k['name'], **calculate(q, ph, c, k)) for k in c['cases']] for c in q['countries']}
    def table(head, rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    rows=[]
    cards=[]
    for c in q['countries']:
        main=results[c['id']][0]
        rows.append([e(c['region'])+'<br><b>'+e(c['name'])+'</b>', e(c['cases'][0]['name']), '<b>'+money(main['compliant_fob_ceiling_eur'])+'</b>', money(main['donor_fob_ceiling_eur']), money(main['retail_at_reference_eur']), e(c['judgement'])])
        links=' · '.join('<a href="'+e(q['sources'][s]['url'])+'">'+e(s)+'</a>' for s in c['sources'])
        cases=table(['세금 조건','적합 완성차 공급가 상한','기본차 상한¹','€6,000 적합차 공급 시 판매가'], [[e(k['name']), money(r['compliant_fob_ceiling_eur']), money(r['donor_fob_ceiling_eur']), money(r['retail_at_reference_eur'])] for k,r in zip(c['cases'],results[c['id']])])
        volume=table(['비용 회수 대수²','적합 완성차 공급가 상한'], [[str(n)+'대',money(calculate(q,ph,c,c['cases'][0],n)['compliant_fob_ceiling_eur'])] for n in [100,1000,5000]])
        cards.append('<section id="'+e(c['id'])+'"><p class="eyebrow">'+e(c['region'])+' · 대표 비교국</p><h2>'+e(c['name'])+'</h2><p>'+e(c['why'])+'</p><h3>안전·인증 요구와 Air EV 차이</h3><ul>'+''.join('<li>'+e(x)+'</li>' for x in c['safety'])+'</ul><h3>세금 적용 조건</h3><p>'+e(c['tax_note'])+'</p>'+cases+'<p>현지 운송·보험 예산 '+money(c['freight_eur'])+'/대. '+e(c['registration_note'])+'</p><h3>인증비 회수 물량에 따른 차이</h3>'+volume+'<h3>추가 확인할 자료</h3><p>'+e(c['gate'])+'</p><p>근거: '+links+'</p></section>')
    style='''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#142b45;font:20px/1.7 system-ui,sans-serif}main{max-width:1700px;margin:auto;padding:28px}header,section{padding:28px;background:white;border:1px solid #c5d5e6;border-radius:18px;margin:22px 0}nav{display:flex;flex-wrap:wrap;gap:22px}a{color:#1456a2}h1{font-size:43px;line-height:1.25}h2{font-size:32px}h3{font-size:24px}h1,h2,h3{color:#143652}.eyebrow{font-weight:750;color:#4c627b}.notice{background:#fff1c8;border-left:6px solid #9b6300;padding:20px}.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.kpis div{background:#173d65;color:white;padding:22px;border-radius:12px}.kpis b{display:block;font-size:32px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:950px}th,td{padding:17px;text-align:left;vertical-align:top;border-bottom:1px solid #cbd8e6}th{background:#163c63;color:#fff}tbody tr:nth-child(even){background:#f0f5fa}td b{font-size:24px}li{margin:10px 0}.formula{background:#e8f3fa;padding:20px;border-radius:12px}.sources li{overflow-wrap:anywhere}@media(max-width:800px){main{padding:12px}header,section{padding:18px}.kpis{grid-template-columns:1fr}h1{font-size:32px}}@media print{nav,.sdv-reading-tools{display:none}body{background:white;font-size:12pt}main{padding:0}.scroll{overflow:visible}table{min-width:0}th,td{padding:8px;font-size:10pt}h1{font-size:24pt}section{break-inside:avoid}}'''
    page='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 국가별 안전·세금·공급가 상한</title><style>'+style+'</style></head><body><main><nav><a href="/">전체 설계</a><a href="/lite-kr-cl-safety-gap">한국·칠레 안전 사양 차이</a><a href="/lite-air-platform-fit">Air EV 적합성</a><a href="/lite-platform-requirements">플랫폼 요구조건</a><a href="/lite-country-market-review.json">원본 데이터</a></nav><header><p class="eyebrow">'+e(q['id'])+' · 확인일 '+e(q['checked_at'])+'</p><h1>€9,990에서 역산한<br>국가별 공급가 상한</h1><p>중국산 Air EV 2인승 · 순정 26.7kWh 팩 유지 검토 · 최고 100km/h · 완속 충전. 첫 출시국과 실제 공급사는 미선정입니다.</p><div class="kpis"><div><b>€9,990</b>부가세 포함 · 보조금 전</div><div><b>1,000대</b>국가별 비용 회수 비교 물량</div><div><b>4개국</b>프랑스 · 인도네시아 · 칠레 · 한국</div></div><p class="notice"><b>이 숫자는 허용 구매가격이지 실제 공급 견적이 아닙니다.</b> 안전장치·인증을 모두 갖춘 적합 완성차의 선적항 본선인도 공급가 상한입니다. 공통 개발비에 국가별 인증·통합 예산 €500,000을 추가해 회수합니다. 그 예산으로 인증이 가능하다는 의미는 아닙니다. 충돌 구조 변경·재시험·개발권 비용은 견적 전이며 예산 초과 시 상한이 더 낮아집니다.</p></header><section><h2>먼저 보는 비교</h2>'+table(['타깃 / 대표국','주 계산 세금 조건','적합 완성차 상한','기본차 상한¹','€6,000 적합차 판매가','현재 판단'],rows)+'<p>¹ 기본차 상한은 적합 완성차 상한에서 공장 안전장치 추가 예산 €500을 뺀 값입니다. 부품 견적이 아니며 이미 충족한 차량에는 중복 차감하지 않습니다. ² 비용 회수 대수는 수요·발주 약정이 아닙니다.</p><p class="notice">프랑스는 중국 제조사 추가 관세와 승용차 안전 인증 부담이 큽니다. 한국·칠레는 적합 완성차 가격과 인증 지원을 먼저 확인할 후보입니다. 인도네시아는 완성차 수입과 현지 조립의 조건이 달라 수입 세율·우핸들 2인승 공급 확인 전 우선순위를 확정하지 않습니다. 이 비교는 판매량·수요 조사 결과가 아닙니다.</p></section><section><h2>같은 기준으로 계산한 예산</h2><p>모든 금액은 비교용 유로입니다. 현지 통화 판매가·환율 전망은 확정하지 않았습니다. 등록·취득·번호판·의무보험 및 연간 보유세는 판매가 밖의 고객 지출로 별도 표시하며, 보조금과 소비자 지원금은 넣지 않았습니다.</p><ul><li>유통·서비스·보증·이익 €1,150 + 기본 현지화 €100 + 우리 차량 연결 장치·설치·운영 €200 + 예비비 €100 = €1,550/대. 기존 필리핀 원본의 공통 비교 예산을 재사용하며 각국 실제 견적은 아닙니다.</li><li>공통 개발비 €250,000 + 국가별 인증·통합 추가 예산 €500,000 = 총 €750,000. 1,000대로 회수하면 €750/대, 반복비와 합쳐 €2,300/대입니다. 국가별 예산은 동일하게 둔 민감도 기준이며 실제 인증비 순위로 해석하지 않습니다.</li><li>공장 안전장치 추가 예산 €500/대는 공급가 안에 포함해 과세합니다. 법규에 따라 실제 필요한 센서·제어기·탑승자 보호 장치가 달라 €500을 넘을 수 있습니다. 신형 차체/충돌 구조 재설계가 필요하면 공급가 비교 이전에 후보 부적합을 검토합니다.</li><li>기본 충전 설비가 공급 차량에 포함된 조건입니다. 가정용 케이블·현지 규격 충전기·설치공사가 빠졌다면 비용을 추가해야 합니다. 집 충전 공사는 고객 별도이며 기본 차값에 포함하지 않습니다.</li></ul><div class="formula"><b>적합 완성차 공급가 상한</b><br>(부가세 제외 판매가 − 현지 반복비 − 개발·인증비 배분) ÷ 수입 세금 계수 − 운송·보험<br>수입 세금 계수 = (1 + 일반 관세 + 추가 관세) × (1 + 실효 수입 소비세)</div><p>EU 일반 관세와 추가 관세는 같은 수입 과세가격에 더합니다. 수입 부가세는 공제 가능한 등록 수입·판매 사업자를 가정해 최종 판매 부가세와 이중 합산하지 않습니다. 인도네시아 수입 소득세 선납 등은 회수 가능한 경우 자금 부담으로 분리하며, 공제 불가·손실·이자 비용은 별도 추가해야 합니다.</p><p>미포함 현지 순비용 €100이 추가될 때 공급가 상한은 €100 ÷ 수입 세금 계수만큼 낮아집니다. 공장 공급가에 추가되는 비용 €100은 기본차 구매 여유를 €100 줄입니다.</p></section>'+''.join(cards)+'<section><h2>지금 권하는 다음 작업</h2><p><b>한국·칠레 안전 사양 차이표를 작성했습니다.</b> <a href="/lite-kr-cl-safety-gap">장치 추가·원차 통합·구조 변경 조건 보기</a>. 다음은 충돌·탑승자 보호, 2인승 조수석 에어백, 한국 긴급제동, 순정 팩 인증, 보안·정식 연결의 증빙으로 후보 유지/재검토 기준을 압축하는 작업입니다.</p><p>유럽 타깃은 유지하되 €9,990 동일 사양의 첫 출시 후보로 즉시 확정하지 않습니다. 칠레는 남미 전체의 세율을 대표하지 않으며, 브라질·기타국은 별도 비교가 필요합니다. 아시아 도심 세컨카는 사용 목적이며 안전 예외 차종이 아닙니다.</p></section><section><h2>공식 근거와 확인 범위</h2><ul class="sources">'+''.join('<li><b>'+e(k)+'</b> · <a href="'+e(v['url'])+'">'+e(v['title'])+'</a><br>'+e(v['note'])+'</li>' for k,v in q['sources'].items())+'</ul><p>공개 법령·기관 안내의 1차 검토입니다. 모델별 세번·원산지·등록일·형식·수입자 자격·경과 규정까지 확정한 법규 적합 판정은 아닙니다. 원차 인증 서류와 실제 견적 확보 후 다시 계산합니다.</p></section></main></body></html>'
    return {d/'lite-country-market-review.html':page,d/'lite-country-market-results.json':json.dumps(results,ensure_ascii=False,indent=2)+'\n'}
