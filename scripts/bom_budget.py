"""Sum explicit planning allowances; do not present them as supplier quotes."""
import csv, html, io, json

def calculate(q):
    for row in q['line_items']+q['separate_costs']:
        if not 0 <= row['low'] <= row['base'] <= row['high']:
            raise ValueError('Invalid allowance range: '+row['id'])
    if len({r['id'] for r in q['line_items']}) != len(q['line_items']):
        raise ValueError('Duplicate BOM category')
    drive=next(r for r in q['line_items'] if r['id']=='drive')
    if any(drive[k]!=q['approved_drive_set_usd'] for k in ('low','base','high')):
        raise ValueError('Drive allowance must remain the approved amount')
    parts={k:sum(r[k] for r in q['line_items']) for k in ('low','base','high')}
    operations={k:sum(r[k] for r in q['separate_costs']) for k in parts}
    subtotal={k:parts[k]+operations[k] for k in parts}
    reserve={k:round(parts[k]*q['parts_reserve_fraction'],2) for k in parts}
    return dict(parts=parts,separate_costs=operations,manufacturing_subtotal_excluding_fixed_investment=subtotal,
                parts_contingency=reserve,planning_total={k:subtotal[k]+reserve[k] for k in parts},
                battery_pack_base_per_kwh=next(r['base'] for r in q['line_items'] if r['id']=='battery')/q['battery_nominal_kwh'],
                exclusions=q['exclusions'],all_non_drive_lines_unverified=True)

def render(d):
    q=json.loads((d/'lite-bom-budget.json').read_text());r=calculate(q)
    e=lambda s:html.escape(str(s))
    money=lambda n:f'${n:,.0f}'
    def table(head,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(h)+'</th>' for h in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+v+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    rows=[]
    for x in q['line_items']:
        label='사용자 승인 예산' if x['id']=='drive' else 'PM 추정 · 미검증'
        rows.append([e(x['name']),money(x['low']),'<b>'+money(x['base'])+'</b>',money(x['high']),e(label)+'<small>'+e(x['scope'])+'</small>'])
    summary=[]
    for title,data in [('부품비 합계',r['parts']),('별도 조립·공장 운영 가정',r['separate_costs']),('제조비 검토소계 · 고정투자 제외',r['manufacturing_subtotal_excluding_fixed_investment']),('부품비10% 별도 예비비',r['parts_contingency']),('예비비 포함 계획 합계',r['planning_total'])]:
        summary.append([e(title)]+[money(data[k]) for k in ('low','base','high')])
    sources=''.join('<li><a href="'+e(x['url'])+'">'+e(x['title'])+'</a><p>'+e(x['scope'])+'</p></li>' for x in q['sources'])
    bars=''.join('<div class="bar-row"><span>'+e(x['name'])+'</span><div class="track"><div class="bar" style="width:'+str(x['base']/2500*100)+'%"></div></div><b>'+money(x['base'])+'</b></div>' for x in sorted(q['line_items'],key=lambda x:x['base'],reverse=True))
    style='''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#172940;font:18px/1.7 system-ui}main{max-width:1440px;margin:auto;padding:28px}header,section{background:white;border:1px solid #d2deed;border-radius:16px;padding:26px;margin:20px 0}h1{font-size:36px;line-height:1.3}h2{font-size:25px}a{color:#1854a0}nav{display:flex;flex-wrap:wrap;gap:20px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.card{padding:20px;background:#183956;color:white;border-radius:12px}.card b{font-size:32px;display:block}.card small{color:white}.notice{background:#fff2cc;padding:20px;border-radius:12px}small{display:block;font-size:16px;color:#50627a;margin-top:8px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:950px}th,td{padding:16px;text-align:left;vertical-align:top;border-bottom:1px solid #d3deec}thead{background:#193553;color:white}td:first-child{min-width:180px}.bar-row{display:grid;grid-template-columns:290px 1fr 90px;gap:16px;align-items:center;margin:14px 0}.track{height:22px;background:#e3eaf2;border-radius:5px}.bar{height:100%;background:#176b92;border-radius:5px}button{font:inherit;background:#193553;color:white;padding:10px 20px;border:0;border-radius:8px}@media(max-width:700px){main{padding:12px}header,section{padding:18px}.cards{grid-template-columns:1fr}.bar-row{grid-template-columns:1fr 80px}.bar-row .track{grid-column:1/-1;grid-row:2}.bar-row b{grid-column:2;grid-row:1}h1{font-size:28px}}@media print{nav,button{display:none}body{background:white;font-size:11pt}main{padding:0}header,section{border:0;padding:8px}table{min-width:0;font-size:10pt}th,td{padding:7px}.scroll{overflow:visible}thead{display:table-header-group}tr{break-inside:avoid}.card{color:#172940;background:white;border:1px solid #172940}.card small{color:#172940}}'''
    page='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 전체 부품 원가 · 예산 합산</title><style>'''+style+'''</style></head><body><main><nav><a href="/">전체 설계</a><a href="/lite-product-definition">승인 제품 정의</a><a href="/lite-component-review">실제 부품 조사</a><a href="/lite-drive-rfq">보관 중인 견적 요청서</a></nav><header><p>'''+e(q['id'])+' · '+e(q['revision'])+'''</p><h1>Lite 전체 부품 원가<br>구동계 $2,500 기준 합산</h1><p>'''+e(q['product_basis'])+'''</p><div class="cards"><div class="card"><small>부품비 기준안</small><b>'''+money(r['parts']['base'])+'''</b><small>15개 부품군 · 실견적 아님</small></div><div class="card"><small>조립·운영 포함 검토소계</small><b>'''+money(r['manufacturing_subtotal_excluding_fixed_investment']['base'])+'''</b><small>고정투자·개발·인증 등 제외</small></div><div class="card"><small>부품 예비비 포함 계획 합계</small><b>'''+money(r['planning_total']['base'])+'''</b><small>판매가·완성차 확정 원가 아님</small></div></div><p class="notice">구동계 세트 $2,500은 사용자 승인 예산입니다. 나머지14개 부품군은 실견적 없는 PM 추정치입니다. 부품이 실제로 이 가격에 조달된다는 확인은 없으며, 합계의 자릿수는 계산 결과일 뿐 추정의 정확도를 뜻하지 않습니다.</p><p>'''+e(q['basis'])+'''</p><button onclick="window.print()">인쇄 / PDF 저장</button></header><section><h2>부품비 세부 합산</h2><p>통화는 전부 USD·차량1대 기준입니다. 낮음/기준/높음은 내부 가정의 합계이며 견적 범위·확률구간·일제히 달성 가능한 최저가가 아닙니다. 구동계는 요청대로 모든 경우에 $2,500으로 고정했습니다.</p>'''+table(['부품군','낮음','기준','높음','근거 상태·공급 경계'],rows)+'''</section><section><h2>원가에서 큰 항목</h2><p>기준 예산의 크기를 보여줍니다. 시장 조사로 확인한 원가 구성비가 아닙니다.</p>'''+bars+'''</section><section><h2>부품비와 제조·예비비를 분리</h2>'''+table(['구분','낮음 가정','기준 가정','높음 가정'],summary)+table(['별도 비용','낮음','기준','높음','범위'],[[e(x['name'])]+[money(x[k]) for k in ('low','base','high')]+[e(x['scope'])] for x in q['separate_costs']])+'''<p>'''+e(q['reserve_basis'])+'''</p><p>제조비 검토소계는 부품과 지정한 조립·운영 예산만 더한 것입니다. 아래 제외 비용을 포함하는 완성차 제조원가가 아닙니다.</p></section><section><h2>배터리 팩 예산의 해석</h2><p>'''+e(q['battery_allowance_note'])+'''</p><ul>'''+sources+'''</ul><p>시장 평균 자료는 개략 규모 비교용입니다. 우리 팩의 연속·피크 방전 출력, 저온 특성·보호·냉각·안전 적합성이나 실제 가격을 검증하지 않습니다. 차체·섀시·실내 등 다른 항목에는 외부 견적 근거가 없습니다.</p></section><section><h2>합계 밖에 남아 있는 비용</h2><ul>'''+''.join('<li>'+e(s)+'</li>' for s in q['exclusions'])+'''</ul><p>기존 €19,990나 제조원가60% 비율은 새 Lite의 승인 목표가 아니므로 이번 합계에 연결하지 않았습니다. USD를 EUR/KRW로 임의 환산하지 않습니다.</p></section><section><h2>€9,990 목표가 역산</h2><p><a href="/lite-target-cost">최신 · €9,990 허용 원가와 항목별 절감 도전안</a>을 확인합니다. 본 페이지는 기존 비교 예산이며 구동계 $2,500 기준을 유지합니다.</p><h2>PM 판단과 다음 할 일</h2><p>현재 기준 부품비는 약1.3만 달러입니다. 배터리와 구동계만4,900달러이므로 초저가 판매가 달성으로 판정할 수 없습니다. 특히 구동계 $2,500은 완성차 대량 OEM 조달 원가가 확인된 값이 아니라 내부 예산입니다.</p><p>'''+e(q['next'])+'''</p><p>업체 문의·견적 발송·구매는 진행하지 않았습니다. 견적 요청서는 양산 준비용으로 보관합니다.</p><p><a href="/lite-bom-budget.json">원가 가정 SSOT JSON</a> · <a href="/lite-bom-results.json">합산 결과 JSON</a> · <a href="/lite-bom-budget.csv" download>원가표 CSV 다운로드</a></p></section></main></body></html>'''
    out=io.StringIO(newline='');w=csv.writer(out);w.writerow(['section','id','name','currency','low','base','high','evidence','scope'])
    for section,items in [('parts',q['line_items']),('separate_costs',q['separate_costs'])]:
        for x in items:w.writerow([section,x['id'],x['name'],'USD',x['low'],x['base'],x['high'],x.get('evidence','PM_unverified_allowance'),x['scope']])
    return {d/'lite-bom-budget.html':page,d/'lite-bom-results.json':json.dumps(r,ensure_ascii=False,indent=2)+'\n',d/'lite-bom-budget.csv':'\ufeff'+out.getvalue()}
