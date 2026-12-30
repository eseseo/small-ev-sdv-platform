"""Render the provisional Philippines compliance register and reverse budget."""
import html
import json


def calculate(q):
    a = q['budget']
    recurring = sum(x['eur_per_vehicle'] for x in a['recurring_allocations'])
    nre_unit = a['illustrative_nre_eur'] / a['illustrative_volume']
    reserve = recurring + nre_unit
    pool = a['retail_target_eur'] / (1 + a['vat'])
    ceiling = pool - a['freight_insurance_eur'] - reserve
    cases = []
    for fob in [6000, 6400, 7000]:
        retail = (fob + a['freight_insurance_eur'] + reserve) * (1 + a['vat'])
        cases.append(dict(fob_eur=fob, retail_eur=round(retail, 2),
                          meets_budget=retail <= a['retail_target_eur']))
    volumes = []
    for volume in [100, 500, 1000, 2000]:
        unit = a['illustrative_nre_eur'] / volume
        retail = (6000 + a['freight_insurance_eur'] + recurring + unit) * (1 + a['vat'])
        volumes.append(dict(volume=volume, nre_per_vehicle_eur=round(unit, 2),
                            retail_eur=round(retail, 2)))
    return dict(recurring_allocations_eur=recurring, nre_per_vehicle_eur=nre_unit,
                total_reserve_eur=reserve, net_retail_pool_eur=round(pool, 2),
                maximum_fob_eur=round(ceiling, 2), price_cases=cases,
                volume_cases=volumes, actual_supply_quote_eur=None,
                actual_certification_quote_eur=None, price_target_verified=False,
                legal_minimum_finalized=False)


def render(d):
    q = json.loads((d / 'lite-philippines-review.json').read_text())
    r = calculate(q)
    e = lambda x: html.escape(str(x))
    def table(headers, rows):
        return '<div class="scroll"><table><thead><tr>' + ''.join('<th>'+e(x)+'</th>' for x in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows) + '</tbody></table></div>'
    register = table(['항목', '필리핀 법적 판정', 'Air EV 중국형 2인승 기본형', '필요 작업 / 비용 처리', '근거'],
                     [[x['item'], x['legal_status'], x['reference_platform'], x['action'], ', '.join(x['sources'])] for x in q['requirements']])
    allocations = table(['예산 항목', '차량당 배분', '확인 상태'],
                        [[x['item'], '€'+format(x['eur_per_vehicle'], ',.0f'), 'PM 예산 한도 · 실제 가격 미확인'] for x in q['budget']['recurring_allocations']] +
                        [['일회성 개발·인증비 배분', '€250', '총 €250,000 / 1,000대 가정 · 견적 아님']])
    cases = table(['완성차 공급가 · 선적 전', '예상 판매가 · 세금 포함', '€9,990 예산'],
                  [['€'+format(x['fob_eur'], ',.0f'), '€'+format(x['retail_eur'], ',.0f'), '계산상 이내' if x['meets_budget'] else '초과'] for x in r['price_cases']])
    volumes = table(['개발비 회수 판매량 · 가정', '일회성 비용 / 대', '공급가 €6,000일 때 판매가'],
                    [[format(x['volume'], ','), '€'+format(x['nre_per_vehicle_eur'], ',.0f'), '€'+format(x['retail_eur'], ',.0f')] for x in r['volume_cases']])
    gates = table(['해야 할 일', '담당 역할', '통과 조건'], q['gates'])
    style = '''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#152b43;font:20px/1.75 system-ui,sans-serif}main{max-width:1600px;margin:auto;padding:30px}nav{display:flex;flex-wrap:wrap;gap:24px}a{color:#1256aa}header,section{padding:32px;background:#fff;border:1px solid #c7d6e6;border-radius:20px;margin:24px 0}h1{font-size:44px;line-height:1.25}h2{font-size:30px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.card{padding:24px;background:#173e66;color:#fff;border-radius:16px}.card b{display:block;font-size:34px}.notice{padding:22px;border-left:6px solid #b87500;background:#fff1cf}.scroll{overflow-x:auto}table{width:100%;min-width:1000px;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:18px;border-bottom:1px solid #d4dfeb}th{background:#173e66;color:#fff}tbody tr:nth-child(even){background:#f0f5fb}li{margin:12px 0}.formula{padding:24px;background:#eaf4fb;font-size:25px;line-height:1.8;border-radius:14px}@media(max-width:760px){main{padding:12px}section,header{padding:20px}.cards{grid-template-columns:1fr}h1{font-size:34px}}'''
    # Page-local agency names complement the existing site-wide technical glossary.
    agency_names = table(['약어', '영문 전체 이름', '한글 뜻'], [
        ['RA', 'Republic Act', '필리핀 공화국 법률'],
        ['HB', 'House Bill', '하원 법안'],
        ['DAO', 'Department Administrative Order', '부처 행정명령'],
        ['DTI', 'Department of Trade and Industry', '필리핀 무역산업부'],
        ['BPS', 'Bureau of Philippine Standards', '필리핀 표준국'],
        ['LTO', 'Land Transportation Office', '필리핀 육상교통청'],
        ['NTC', 'National Telecommunications Commission', '필리핀 국가통신위원회'],
        ['PNS', 'Philippine National Standard', '필리핀 국가표준'],
        ['UN ECE', 'United Nations Economic Commission for Europe', '유엔 유럽경제위원회'],
        ['BEV', 'Battery Electric Vehicle', '배터리 전기차'],
        ['HS', 'Harmonized Commodity Description and Coding System', '국제 통일 상품분류 체계'],
        ['SGMW', 'SAIC-GM-Wuling Automobile', '상하이자동차·제너럴모터스·우링 합작 자동차회사']])
    page = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 필리핀 안전장치와 €9,990 예산</title><style>'+style+'</style></head><body><main>'
    page += '''<nav><a href="/">전체 설계</a><a href="/lite-safety-baseline">최소 안전 방향</a><a href="/lite-platform-requirements">플랫폼 요구조건 한 장</a><a href="/lite-air-battery-review">배터리 축소 검토</a><a href="/lite-battery-tradeoff">순정·16kWh 총비용 비교</a><a href="/lite-sdv-allocation">기능 배치와 책임</a></nav><header><p>필리핀 판매 검토 · '''+e(q['checked_date'])+''' · 추천안 / 출시 승인 전</p><h1>기존 안전장치를 살리고,<br>추가 개발비를 제한해야 €9,990에 접근합니다.</h1><p>2인승 · 최고 100km/h · 도심혼합 100km · AC 완속. Air EV 중국형 2인승은 참고차이며 공급·개발권을 확보한 플랫폼이 아닙니다. 16kWh 팩은 계산 가정이며 판매 가능한 승인 사양이 아닙니다.</p><div class="cards"><div class="card"><b>€6,420 이하</b>차량 공급가 예산 한도</div><div class="card"><b>€1,800 / 대</b>현지 비용·SDV·일회성 비용 배분 가정</div><div class="card"><b>미확정</b>최종 법정 목록·실제 견적·인증 가능 여부</div></div><p class="notice">공개 법령·기관 자료에서 확인한 항목과 미확인 항목을 구분했습니다. 완결된 형식승인 목록이나 판매 허가가 아닙니다. 첫 판매국·차량 분류·판매일은 최종 승인 전입니다. 일반 승용차 경로를 잠정 검토하며 저속차 규제 완화를 전제하지 않습니다.</p></header>'''
    page += '<section><h2>필수 장치 / 기존 플랫폼 / 추가 작업</h2>'+register+'<p>기존 장착과 필리핀 인증 충족은 다릅니다. 형식·연식·부품 번호·증명서가 일치해야 합니다. 별도 부품 수입과 완성차에 장착된 순정 부품의 인증 경로도 구분합니다.</p></section>'
    page += '<section><h2>싸게 가려면 무엇을 더하고, 무엇을 유지하나</h2><ul>'+''.join('<li>'+e(x)+'</li>' for x in q['design_actions'])+'</ul><p class="notice">차체자세제어·에어백의 변경에는 센서·배선·제어기·보정·차량 검증이 따를 수 있습니다. 부품값만으로 사후 장착비를 확정하지 않습니다. 중국형 2인승 두 사양 모두 공개 표에는 운전석 에어백만 있습니다.</p></section>'
    page += '''<section><h2>€9,990 역산 · 보조금 없이</h2><p>가정: 해당 전기차 품목 관세 0%, 순수 전기차 자동차 소비세 면제, 부가가치세 12%. 품목분류·에너지부 전기차 인정·판매 시점 적용을 확인해야 합니다. 정상적인 부가세 매입 공제를 가정하며 수입 부가세를 판매 부가세에 중복 가산하지 않습니다. 통관 현금흐름은 별도입니다. 등록비·의무보험은 제외했습니다.</p><div class="formula">€9,990 ÷ 1.12 = €8,919.64<br>− 운송·보험 €700 − 현지·개발 예산 €1,800<br><b>완성차 공급가 상한 = €6,419.64</b></div><p>아래 금액은 전부 PM 목표 예산입니다. 공급사·시험기관 견적이 아닙니다. 기존 장착 안전장치는 차량 공급가에 포함하며 중복 가산하지 않습니다. 추가 장치나 인증비가 없다고 확정한 것은 아닙니다.</p>'''+allocations+cases+'''<p>공급가 €6,000이면 세전 약 €420/대의 추가 비용 여유가 있습니다. 조건부 안전 구성 차액을 €200/€400으로 가정하면 판매가는 €9,744/€9,968입니다. 실제 차체자세제어·에어백 단가가 아닌 민감도 계산입니다. SDV 운영·통신·보증 기간도 배분액 안에서 실제 사업계획 검증이 필요합니다.</p></section>'''
    page += '''<section><h2>일회성 개발비와 판매량</h2><p>개발·인증·시험 총 €250,000, 공급가 €6,000, 운송 €700, 반복 예산 €1,550을 가정합니다. 개발 인건비·배터리 재설계·시험차·금형 변경·권리 비용도 총 일회성 예산 안에 들어와야 합니다. 실제 금액·회수 판매량은 미정입니다.</p>'''+volumes+'''<p>1,000대 회수 조건, 공급가 €6,000에서 총 일회성 비용 한도는 약 €669,643입니다. 추가 반복 부품비가 생기면 한도는 줄어듭니다. 계약·수요·재고·개발비가 미확정이므로 수익성을 입증한 것은 아닙니다.</p><p class="notice">26.7kWh를 16kWh로 줄이면 전압·출력·열관리·배터리 관리 소프트웨어·안전 증명서·보증을 재검토해야 합니다. 재료비 절감을 순이익으로 확정하지 않습니다. 소량에서는 인증 자료가 있는 순정 팩 유지안과 총비용을 비교해야 합니다.</p></section>'''
    page += '<section><h2>남은 확인과 역할</h2>'+gates+'<p><b>바로 다음:</b> <a href="/lite-battery-tradeoff">순정·16kWh 개발비 포함 총비용 비교를 작성했습니다.</a> 다음은 추천안의 공급가·안전 구성·SDV 구매 조건 연결입니다. 업체·기관에 연락하지 않았습니다.</p><p><a href="/lite-philippines-review.json">근거·가정 원본</a> · <a href="/lite-philippines-results.json">계산 결과</a></p></section>'
    page += '<section><h2>기관·법규 이름</h2>'+agency_names+'</section><section><h2>근거와 확인 한계</h2><ul>'+''.join('<li id="'+e(x['id'])+'"><b>'+e(x['id'])+' · </b><a href="'+e(x['url'])+'">'+e(x['title'])+'</a><br>'+e(x['note'])+'</li>' for x in q['sources'])+'</ul><p>표준 채택·국제협정 가입은 국내 모든 신차의 장착 의무와 동일하지 않습니다. 법안을 시행 법률로 취급하지 않습니다. 원문 로그인 제한·기관 답변 첨부 미확인 항목은 미확정으로 남겼습니다.</p></section></main></body></html>'
    page=page.replace('<main>','<main>'+'<p class="notice"><b>타깃 범위 정리:</b> 유럽·신흥국(동남아/남미)·아시아 도심 세컨카가 대상입니다. 이 페이지의 필리핀 세제·비용 계산은 비교 시나리오이며 첫 출시국 확정이나 타 지역 가격 검증이 아닙니다. <a href="/lite-air-platform-fit">시장 범위·Air EV 적합성 체크표</a></p>',1)
    return {d/'lite-philippines-review.html':page,
            d/'lite-philippines-results.json':json.dumps(r, ensure_ascii=False, indent=2)+'\n'}
