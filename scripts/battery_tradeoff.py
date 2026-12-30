"""Compare pack reuse with redesign without treating assumed savings as quotes."""
import html
import json
import math


def calculate(q, ph, battery):
    delta = battery['original_pack_kwh'] - battery['review_pack_kwh']
    if delta <= 0 or q['fx']['usd_per_eur'] <= 0:
        raise ValueError('Positive capacity reduction and FX required')
    a = ph['budget']
    common = sum(x['eur_per_vehicle'] for x in a['recurring_allocations'])
    common_fixed = a['illustrative_nre_eur']
    if sum(x['eur'] for x in q['common_fixed_breakdown']) != common_fixed:
        raise ValueError('Common NRE must match the Philippines budget SSOT')
    if any(n <= 0 for n in q['volumes']):
        raise ValueError('Positive recovery volumes required')
    multiplier = 1 + a['vat']
    pool = a['retail_target_eur'] / multiplier
    results = []
    for s in q['scenarios']:
        if not 0 <= s['supplier_pass_through'] <= 1:
            raise ValueError('Pass-through must be between zero and one')
        avoided = delta*s['marginal_avoided_usd_per_kwh']/q['fx']['usd_per_eur']
        reduction = avoided*s['supplier_pass_through']
        net = reduction-s['extra_recurring_eur']
        extra_fixed = sum(x['eur'] for x in s['incremental_fixed_allocations'])
        if extra_fixed < 0 or s['extra_recurring_eur'] < 0:
            raise ValueError('Costs cannot be negative')
        rows = []
        for n in q['volumes']:
            stock_fixed = common_fixed/n
            modified_fixed = (common_fixed+extra_fixed)/n
            stock = (q['stock_vehicle_supply_eur']+a['freight_insurance_eur']+common+stock_fixed)*multiplier
            modified = (q['stock_vehicle_supply_eur']-net+a['freight_insurance_eur']+common+modified_fixed)*multiplier
            rows.append(dict(volume=n,stock_retail_eur=round(stock,2),modified_retail_eur=round(modified,2),
                             saving_per_vehicle_pretax_eur=round(net-extra_fixed/n,2),
                             stock_fixed_per_vehicle_eur=round(stock_fixed,2),modified_fixed_per_vehicle_eur=round(modified_fixed,2),
                             stock_supply_ceiling_eur=round(pool-a['freight_insurance_eur']-common-stock_fixed,2),
                             stock_supply_ceiling_if_modified_eur=round(pool-a['freight_insurance_eur']-common-modified_fixed+net,2)))
        results.append(dict(id=s['id'],label=s['label'],avoided_material_eur=round(avoided,2),
                            supplier_price_reduction_eur=round(reduction,2),net_recurring_saving_eur=round(net,2),
                            incremental_fixed_eur=extra_fixed,
                            crossover_volume=math.ceil(extra_fixed/net) if net>0 else None,volumes=rows))
    base = next(x for x in results if x['id']=='base')
    return dict(removed_kwh=delta,scenarios=results,common_fixed_eur=common_fixed,
                common_recurring_eur=common,doe_application_fee_eur=round(q['doe_application_fee_php']/q['fx']['php_per_eur'],2),
                actual_supply_quote_eur=None,actual_redesign_quote_eur=None,actual_test_quote_eur=None,
                target_price_verified=False,battery_selection_approved=False,
                recommendation='Initial low-volume pack reuse first; redesign only if contracted total cost, volume and compliance support it',
                base_crossover_volume=base['crossover_volume'])


def render(d):
    q=json.loads((d/'lite-battery-tradeoff.json').read_text())
    ph=json.loads((d/'lite-philippines-review.json').read_text())
    battery=json.loads((d/'lite-air-battery-inputs.json').read_text())
    r=calculate(q,ph,battery)
    e=lambda x:html.escape(str(x))
    money=lambda x:('-€' if x < 0 else '€')+format(abs(x),',.0f')
    def table(headers,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    base=next(x for x in r['scenarios'] if x['id']=='base')
    s=next(x for x in q['scenarios'] if x['id']=='base')
    compare=table(['항목','순정 26.7kWh 유지','16kWh 변경'],q['comparison'])
    common=table(['두 안의 공통 일회성 비용','예산 가정'],[[x['item'],money(x['eur'])] for x in q['common_fixed_breakdown']]+[['공통 합계',money(r['common_fixed_eur'])]])
    inc=table(['16kWh안 추가 비용 · 중간 가정','일회성 예산'],[[x['item'],money(x['eur'])] for x in s['incremental_fixed_allocations']]+[['추가 합계',money(base['incremental_fixed_eur'])]])
    prices=table(['개발비 회수 판매량','순정 팩 판매가','16kWh 판매가','16kWh 차량당 순절감 · 세전'],
        [[format(x['volume'],','),money(x['stock_retail_eur']),money(x['modified_retail_eur']),money(x['saving_per_vehicle_pretax_eur'])] for x in base['volumes']])
    scenarios=table(['가정','회피비용 USD/kWh','공급가 반영','추가 반복비 / 대','추가 일회성 비용','변경안이 싸지는 판매량'],
        [[x['label'],a['marginal_avoided_usd_per_kwh'],str(round(a['supplier_pass_through']*100))+'%',money(a['extra_recurring_eur']),money(x['incremental_fixed_eur']),format(x['crossover_volume'],',')+'대' if x['crossover_volume'] else '교차 없음'] for x,a in zip(r['scenarios'],q['scenarios'])])
    ceilings=table(['판매량','순정안 공급가 상한','16kWh 변경 시 원차 공급가 상한'],
        [[format(x['volume'],','),money(x['stock_supply_ceiling_eur']),money(x['stock_supply_ceiling_if_modified_eur'])] for x in base['volumes']])
    work=table(['작업','순정안','16kWh안','근거·담당'],q['work'])
    chart=['<svg viewBox="0 0 1500 650" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="판매량에 따른 두 배터리안의 가정 판매가">']
    chart.append('<rect width="1500" height="650" fill="#fff"/><text x="70" y="46" font-size="28" fill="#173b62">판매량별 세금 포함 가격 · 전부 가정 계산</text>')
    chart.append('<text x="70" y="86" font-size="23" fill="#173b62">공급가 €6,000 · 순정 일회성 €250,000 · 변경 추가 €300,000</text>')
    chart.append('<rect x="850" y="68" width="30" height="18" fill="#176079"/><text x="890" y="85" font-size="23">순정</text><rect x="1030" y="68" width="30" height="18" fill="#773eb5"/><text x="1070" y="85" font-size="23">16kWh</text>')
    y=lambda v:550-(v-8000)/7000*390
    for v in [8000,10000,12000,14000,15000]:
        chart.append(f'<path d="M120 {y(v)}H1440" stroke="#cbd7e5"/><text x="15" y="{y(v)+8}" font-size="22">€{v:,}</text>')
    target_y=y(ph['budget']['retail_target_eur'])
    chart.append(f'<path d="M120 {target_y}H1440" stroke="#ae5900" stroke-width="3" stroke-dasharray="10 8"/><text x="1190" y="{target_y-12}" fill="#8c4300" font-size="23">목표 €9,990</text>')
    for i,row in enumerate(base['volumes']):
        x=180+i*260
        for dx,key,color in [(-40,'stock_retail_eur','#176079'),(45,'modified_retail_eur','#773eb5')]:
            yy=y(row[key]);chart.append(f'<rect x="{x+dx}" y="{yy}" width="65" height="{550-yy}" fill="{color}" rx="6"/><text x="{x+dx+32}" y="{yy-12}" text-anchor="middle" font-size="22" fill="{color}">{row[key]:,.0f}</text>')
        chart.append(f'<text x="{x+35}" y="595" text-anchor="middle" font-size="24">{row["volume"]:,}대</text>')
    chart.append('<text x="120" y="635" font-size="22" fill="#42576f">개발비를 회수할 판매량 기준 · 연간 생산량 확정치나 수요 예측 아님</text></svg>')
    style='''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#152b43;font:20px/1.75 system-ui,sans-serif}main{max-width:1620px;margin:auto;padding:30px}header,section{background:white;border:1px solid #c9d8e8;border-radius:20px;padding:32px;margin:24px 0}nav{display:flex;flex-wrap:wrap;gap:24px}a{color:#1657a4}h1{font-size:44px;line-height:1.3}h2{font-size:31px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.card{background:#173c64;color:white;padding:25px;border-radius:16px}.card b{display:block;font-size:34px}.notice{padding:22px;background:#fff0cd;border-left:6px solid #a76100}.scroll{overflow-x:auto}table{width:100%;min-width:1000px;border-collapse:collapse}td,th{padding:18px;text-align:left;vertical-align:top;border-bottom:1px solid #c9d8e8}th{background:#173c64;color:white}tbody tr:nth-child(even){background:#f2f6fc}.formula{padding:24px;background:#e9f4fb;border-radius:14px;font-size:24px}.chart{overflow:auto}.chart svg{width:1500px;max-width:none}li{margin:12px 0}@media(max-width:760px){main{padding:12px}section,header{padding:20px}h1{font-size:34px}.cards{grid-template-columns:1fr}}'''
    page='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 순정 배터리와 16kWh 총비용 비교</title><style>'+style+'</style></head><body><main>'
    page+='<nav><a href="/">전체 설계</a><a href="/lite-philippines-review">필리핀 안전·가격</a><a href="/lite-platform-requirements">플랫폼 요구조건 한 장</a><a href="/lite-air-battery-review">주행거리 계산</a><a href="/lite-sdv-allocation">기능 배치</a></nav><header><p>배터리 총사업비 비교 · '+e(q['checked_date'])+' · 검토안 / 부품 선정 승인 전</p><h1>초도 소량은 순정 팩 우선.<br>16kWh 변경은 판매량과 공급계약이 뒷받침할 때.</h1><p>두 안 모두 2인승·최고 100km/h·AC 완속 방향입니다. 순정 26.7kWh는 제조사 공개 사양, 16kWh는 설계 가정입니다. 순정의 CLTC 300km와 우리 도심혼합 100km 목표는 시험 기준이 다릅니다. 두 안의 실사용 목표 충족 여부는 별도 검증합니다.</p><div class="cards"><div class="card"><b>'+format(base['crossover_volume'],',')+'대</b>중간 가정에서 16kWh가 싸지는 지점</div><div class="card"><b>'+money(base['net_recurring_saving_eur'])+' / 대</b>개발비 회수 전 반복비 순절감 가정</div><div class="card"><b>견적 미확보</b>공급가·설계비·시험비 모두 달성 미확인</div></div><p class="notice">이 보고서는 가격 역산과 민감도 비교입니다. €6,000 공급가, 비용 배분과 회수 판매량은 실제 견적·계약·수요 예측이 아닙니다. 필리핀 법정 안전·차량 분류·세금 적용도 최종 확정 전입니다. 가격 목표 달성이나 배터리 변경 승인을 의미하지 않습니다.</p></header>'
    page+='<section><h2>두 안의 차이</h2>'+compare+'<p>원차 팩 유지도 필리핀 판매·우리 브랜드·SDV 변경의 적합성을 확인해야 합니다. 기존 증명서를 사용할 권한과 해당 차량 형식의 적용성을 확인하기 전 인증비를 0으로 두지 않습니다.</p></section>'
    page+='<section><h2>개발·시험·인증비는 어디에 드나</h2>'+work+'<p class="notice">현지에서 구동 배터리 에너지를 변경하면 새 전기차 인정 신청 대상입니다. 에너지부 개정 규정 제7.6조에서 확인했습니다. 인정 신청은 안전 형식승인 전체를 대체하지 않습니다. 제6조의 해당 시험 성적서·제9조의 검사 경로와 차량별 요구를 확인해야 합니다.</p><p>공식 수수료표의 승용차 전기차 인정 신청비는 모델당 3,000페소, 비교 환율로 약 '+money(r['doe_application_fee_eur'])+'입니다. 한 대당 비용이 아니며, 배터리 시험비·차량 시험비·기술개발비·전체 인증비가 아닙니다. 이 수수료는 아래 서류·적합성 예산에 포함하며 중복 가산하지 않습니다.</p>'+common+inc+'<p>두 표는 모두 작업별 PM 예산 가정이며 인증기관 견적이 아닙니다. 공통 €250,000은 앞선 필리핀 예산을 이어받은 값이고, 변경안 추가 €300,000은 이번 중간 민감도 가정입니다. 차량당 SDV €200은 반복 장치·설치·운영 배분이며 일회성 통합 개발비와 구분합니다.</p></section>'
    page+='<section><h2>배터리를 줄여 실제 공급가에서 얼마나 빠지나</h2><div class="formula">용량 감소 '+format(r['removed_kwh'],'.1f')+'kWh × 회피 재료비 $80/kWh ÷ 1.0695<br>재료비 감소 약 '+money(base['avoided_material_eur'])+' × 공급가 반영 80% = '+money(base['supplier_price_reduction_eur'])+'<br>− 소량 팩·조립·보증 등 추가 반복비 €100 = <b>'+money(base['net_recurring_saving_eur'])+'/대</b><br>추가 일회성 €300,000 ÷ 반복비 절감 = <b>'+format(base['crossover_volume'],',')+'대부터 변경안이 저렴</b></div><p>$60/$80/$100 회피비용은 기존 배터리 검토의 가정입니다. 조사기관의 평균 팩 가격을 차량별 한계비용이나 견적으로 사용하지 않습니다. 케이스·보호·접촉기·조립·검사 고정비는 용량에 비례해서 삭제하지 않습니다. 이번 계산은 유럽중앙은행 2026-12-24 기준 EUR 1 = USD 1.0695, PHP 68.560을 사용한 비교이며 거래 환율이 아닙니다.</p>'+scenarios+'<p>추가 반복비에는 변경 팩의 소량 조달·조립·검사·보증 차이 등의 배분을 가정합니다. 공급사가 변경 완성차 견적에 포함하면 별도로 또 더하지 않습니다. 원차 공급가 인하와 추가 개발비·보증·최소주문량은 계약으로 확인해야 합니다.</p></section>'
    page+='<section><h2>판매량별 €9,990 충족 조건</h2><p>순정 완성차 공급가 €6,000, 운송 €700, 공통 반복비 €1,550. 관세·자동차 소비세 0% 적용, 부가가치세 12%, 등록·보험 제외 가정은 필리핀 검토와 같습니다. 수입·판매 부가세를 중복 가산하지 않습니다.</p><div class="chart">'+''.join(chart)+'</div>'+prices+'<p>556대는 두 안의 상대적 손익 교차점이며 차량 사업 전체의 손익분기점이나 최소 주문 수량이 아닙니다. 1,000대 가정에서는 16kWh안이 약 €269 저렴하지만, 100대에서는 약 €2,755 비쌉니다. 재고·운전자금·판매 지연·할인·환율·예산 초과의 영향은 별도 검토 대상입니다.</p>'+ceilings+'<p>오른쪽 열은 변경 전 원차 공급가의 허용 상한입니다. 변경 완성차 공급 견적 상한과 혼동하지 않습니다. 예를 들어 1,000대에서 순정 원차 공급가 €7,000이면 16kWh 변경을 가정해도 약 €10,371로 목표를 넘습니다. 배터리만 줄여 높은 공급가를 해결한 것으로 처리하지 않습니다.</p></section>'
    page+='<section><h2>추천과 다음 결정</h2><ul>'+''.join('<li>'+e(x)+'</li>' for x in q['recommendations'])+'</ul><p><b>다음:</b> 순정 유지 기준으로 차량 공급가·안전 사양·충전기·SDV 추가 범위의 비용 상한표를 고정하고, 원차에서 받을 데이터·진단·키 인터페이스를 구매 조건과 연결합니다. 지금 업체 문의나 구매는 하지 않았습니다.</p><p><a href="/lite-battery-tradeoff.json">비용 가정 원본</a> · <a href="/lite-battery-tradeoff-results.json">계산 결과</a></p></section>'
    page+='<section><h2>기관·약어와 근거</h2><p>DOE: Department of Energy, 필리핀 에너지부. ECB: European Central Bank, 유럽중앙은행. BNEF: BloombergNEF, 배터리 가격 조사기관. CLTC: China Light-duty Vehicle Test Cycle, 중국 경형차 시험 사이클. PM: Project Manager, 프로젝트 관리자. USD: United States Dollar, 미국 달러. PHP: Philippine Peso, 필리핀 페소. EUR: Euro, 유로. SDV: Software-Defined Vehicle, 소프트웨어 중심 차량.</p><ul>'+''.join('<li><a href="'+e(x['url'])+'">'+e(x['title'])+'</a><br>'+e(x['note'])+'</li>' for x in q['sources'])+'</ul><p>차량 배터리 제원과 현재 재고·수출 가능성·개발권·보증 계약은 별도입니다. 판매 국가의 배터리 안전·차량 적합성 요구가 확정되지 않아 전체 인증비는 견적 없이 확정할 수 없습니다.</p></section></main></body></html>'
    page=page.replace('<main>','<main>'+'<p class="notice"><b>타깃 범위 정리:</b> 유럽·신흥국(동남아/남미)·아시아 도심 세컨카가 대상입니다. 이 페이지의 필리핀 세제·비용 계산은 비교 시나리오이며 첫 출시국 확정이나 타 지역 가격 검증이 아닙니다. <a href="/lite-air-platform-fit">시장 범위·Air EV 적합성 체크표</a></p>',1)
    return {d/'lite-battery-tradeoff.html':page,d/'lite-battery-tradeoff-results.json':json.dumps(r,ensure_ascii=False,indent=2)+'\n'}
