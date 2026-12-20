"""Reverse price waterfall and unverified cost-reduction challenge, not a quote."""
import csv,html,io,json

def calculate(q,bom):
    if q['retail_target_eur']<=0 or q['usd_per_eur']<=0 or q['vat_fraction']<0:
        raise ValueError('Invalid retail, FX or VAT input')
    if not 0<=q['margin_fraction_of_net_revenue']<1 or q['parts_reserve_fraction']<0:
        raise ValueError('Invalid allowance input')
    bases={x['id']:x for x in bom['line_items']}
    ids=[x['id'] for x in q['challenge']]
    if len(ids)!=len(set(ids)) or set(ids)!=set(bases):
        raise ValueError('Every BOM category must appear exactly once')
    net_eur=q['retail_target_eur']/(1+q['vat_fraction'])
    net_usd=net_eur*q['usd_per_eur']
    burden=sum(x['usd'] for x in q['fixed_burden_allowances'])
    assembly=sum(x['base'] for x in bom['separate_costs'])
    margin=net_usd*q['margin_fraction_of_net_revenue']
    def cap(other):return (net_usd-margin-other-assembly)/(1+q['parts_reserve_fraction'])
    parts_cap=cap(burden)
    baseline=sum(x['base'] for x in bases.values())
    challenge_rows=[]
    for x in q['challenge']:
        base=bases[x['id']]['base'];target=x['target_usd']
        if not 0<=target<=base:raise ValueError('Challenge must be a nonnegative reduction')
        challenge_rows.append(dict(**x,name=bases[x['id']]['name'],baseline_usd=base,saving_usd=base-target,saving_fraction=(base-target)/base))
    challenge_total=sum(x['target_usd'] for x in q['challenge'])
    return dict(net_revenue_eur=net_eur,vat_eur=q['retail_target_eur']-net_eur,net_revenue_usd=net_usd,
        nonmanufacturing_allowances_usd=burden,margin_allowance_usd=margin,assembly_operations_usd=assembly,
        allowed_parts_usd=parts_cap,allowed_parts_reserve_usd=parts_cap*q['parts_reserve_fraction'],
        baseline_parts_usd=baseline,required_reduction_usd=baseline-parts_cap,required_reduction_fraction=(baseline-parts_cap)/baseline,
        challenge_parts_usd=challenge_total,challenge_saving_usd=baseline-challenge_total,
        unresolved_gap_usd=challenge_total-parts_cap,challenge_rows=challenge_rows,
        burden_sensitivity=[dict(burden_usd=x,allowed_parts_usd=cap(x)) for x in q['burden_sensitivity_usd']],
        current_battery_drive_usd=sum(bases[x]['base'] for x in ('battery','drive')),
        required_retail_for_challenge_eur=(challenge_total*(1+q['parts_reserve_fraction'])+assembly+burden)/(1-q['margin_fraction_of_net_revenue'])/q['usd_per_eur']*(1+q['vat_fraction']))

def render(d):
    q=json.loads((d/'lite-target-cost.json').read_text());bom=json.loads((d/'lite-bom-budget.json').read_text());r=calculate(q,bom)
    e=lambda s:html.escape(str(s))
    m=lambda n:f'${n:,.0f}'
    def table(headers,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+v+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    waterfall=[['판매 목표 · VAT 포함',f'€{q["retail_target_eur"]:,.0f}','사용자 지시 기준; 보조금 적용 전'],['VAT 차감',f'−€{r["vat_eur"]:,.0f}','판매국 미정 ·20% 시나리오'],['세전 순매출',f'€{r["net_revenue_eur"]:,.0f}',m(r['net_revenue_usd'])+' · 참고환율 적용']]
    waterfall += [[e(x['name']),'−'+m(x['usd']),'PM 미검증 대당 배분 가정'] for x in q['fixed_burden_allowances']]
    waterfall += [['이익·잔여 위험 여유','−'+m(r['margin_allowance_usd']),'세전 순매출의10% 가정'],['조립·공장 운영','−'+m(r['assembly_operations_usd']),'기존 BOM 별도 비용 유지'],['부품비 + 부품 예비비',m(r['allowed_parts_usd']+r['allowed_parts_reserve_usd']),'부품비의10% 예비비 별도 확보'],['허용 부품비','<b>'+m(r['allowed_parts_usd'])+'</b>','역산 결과 · 조달 가능 가격 아님']]
    rows=[[e(x['name']),m(x['baseline_usd']),'<b>'+m(x['target_usd'])+'</b>',m(x['saving_usd']),f'{x["saving_fraction"]:.0%}',e(x['action'])] for x in r['challenge_rows']]
    style='''*{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#172940;font:18px/1.7 system-ui}main{max-width:1440px;margin:auto;padding:28px}header,section{background:white;border:1px solid #ccd9e8;border-radius:16px;padding:26px;margin:20px 0}h1{font-size:36px;line-height:1.3}h2{font-size:25px}a{color:#1754a0}nav{display:flex;flex-wrap:wrap;gap:20px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.card{background:#193953;color:white;padding:20px;border-radius:12px}.card b{display:block;font-size:32px}.notice{background:#fff0c7;padding:20px;border-radius:10px}.gap{background:#fff0f2;border-left:6px solid #a82b45;padding:20px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;min-width:850px}td,th{padding:15px;text-align:left;vertical-align:top;border-bottom:1px solid #d3deec}thead{background:#193553;color:white}small{font-size:16px}button{font:inherit;border:0;border-radius:8px;padding:10px 20px;background:#193553;color:white}@media(max-width:700px){main{padding:12px}header,section{padding:18px}.cards{grid-template-columns:1fr}h1{font-size:28px}}@media print{nav,button{display:none}body{background:white;font-size:11pt}main{padding:0}section,header{border:0;padding:8px}table{min-width:0;font-size:10pt}td,th{padding:7px}.scroll{overflow:visible}thead{display:table-header-group}tr{break-inside:avoid}.card{color:#172940;background:white;border:1px solid #172940}}'''
    page='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite €9,990 목표 원가 역산</title><style>'''+style+'''</style></head><body><main><nav><a href="/">전체 설계</a><a href="/lite-bom-budget">기존 전체 부품 예산</a><a href="/lite-product-definition">승인 제품 정의</a><a href="#reductions">어디서 얼마나 줄이나</a></nav><header><p>'''+e(q['id'])+' · '+e(q['revision'])+'''</p><h1>Lite €9,990<br>팔 가격에서 거꾸로 계산한 원가</h1><div class="cards"><div class="card">기존 부품 예산<b>'''+m(r['baseline_parts_usd'])+'''</b></div><div class="card">역산 허용 부품비<b>'''+m(r['allowed_parts_usd'])+'''</b></div><div class="card">필요 절감액<b>'''+m(r['required_reduction_usd'])+'''</b></div></div><p class="notice">€9,990는 사용자 지시에 따른 판매 목표입니다. 원가 달성·양산 가능 가격으로 확인된 값이 아닙니다. 기존 $13,000도 실견적 없는 PM 예산입니다. 아래 절감 도전안은 공급가 확인이나 제품 사양 변경 승인이 아닙니다.</p><p>금액은 계산 편의를 위해 반올림해 표시하며 JSON/CSV에는 계산 정밀도를 보존합니다.</p><button onclick="window.print()">인쇄 / PDF 저장</button></header><section><h2>판매가에서 허용 부품비까지</h2>'''+table(['단계','금액','근거·가정'],waterfall)+'''<p>부품비 한도 = [세전 순매출USD − 이익 여유 − 판매/물류/보증/개발비 배분 − 조립·운영] ÷1.10. 마지막1.10은 부품비에 별도10% 예비비를 두기 위한 값입니다. 개발비·금형·설비 회수는 대당 배분 한 번만 계상합니다.</p><p>'''+e(q['vat_basis'])+' '+e(q['fx_basis'])+'''</p><p>'''+e(q['burden_basis'])+'''</p></section><section class="gap"><h2>먼저 인정해야 할 격차</h2><p>허용 부품비는 약'''+m(r['allowed_parts_usd'])+'이고, 기존 대비 약'+f'{r["required_reduction_fraction"]:.0%}'+''' 절감이 필요합니다. 현재 배터리와 구동계만'''+m(r['current_battery_drive_usd'])+'''로, 다른 부품을 넣기 전부터 한도를 넘습니다.</p><p>따라서 기존 부품을 조금 공용화하는 수준으로 €9,990가 된다고 결론 낼 수 없습니다. 또한 현재 예산을 근거로 모든 공급망에서 불가능하다고 단정할 수도 없습니다.</p></section><section id="reductions"><h2>항목별 절감 도전안 · 아직 달성 근거 없음</h2><p>현재 사용자 승인 구동계 예산은 $2,500으로 보존합니다. 아래 $1,200은 차기 검토용 도전 목표이며 기존 원가 기준을 변경하지 않습니다. 배터리20kWh·5인승·안전·ADAS 기능을 임의 삭제하지 않았습니다.</p>'''+table(['부품군','기존 예산','도전 목표','절감 목표','비율','줄이는 방법·미결 조건'],rows)+'''</section><section><h2>도전안을 모두 달성해도 남는 부족액</h2>'''+table(['구분','금액'],[['기존 부품 예산',m(r['baseline_parts_usd'])],['절감 도전안 합계',m(r['challenge_parts_usd'])],['1차 절감 목표',m(r['challenge_saving_usd'])],['€9,990 허용 부품비',m(r['allowed_parts_usd'])],['추가로 해결해야 할 부품비 격차','<b>'+m(r['unresolved_gap_usd'])+'</b>']])+'''<p class="gap">이 도전안을 달성해도 같은 가정에서 필요한 판매가는 약 €'''+f'{r["required_retail_for_challenge_eur"]:,.0f}'+'''입니다. 이는 €9,990 목표를 바꾸자는 승인안이 아니라, 도전안만으로 원가가 맞지 않는다는 계산 결과입니다.</p><p>'''+e(q['interpretation'])+'''</p></section><section><h2>미정 부대비용에 따른 민감도</h2><p>기타 조건은 고정하고 판매·물류·보증·투자회수 배분 합계만 변경합니다. 낮은 가정이 현실적이거나 충분하다는 뜻은 아닙니다.</p>'''+table(['부대비용 대당 배분','허용 부품비'],[[m(x['burden_usd']),m(x['allowed_parts_usd'])] for x in r['burden_sensitivity']])+'''</section><section><h2>유지한 제품 방향과 다음 결정</h2><ul>'''+''.join('<li>'+e(s)+'</li>' for s in q['unchanged_requirements'])+'''</ul><p>'''+e(q['next'])+'''</p><p>총괄 PM 판단: €9,990를 목표로 기록하되 현재 원가 달성 상태는 미달입니다. 완성 플랫폼 공급·사용권·내부 SW 통합권과 추가 투자 조건이 확인되지 않은 상태에서 공용화 절감액을 확정하지 않습니다.</p><p><a href="/lite-target-cost.json">가정 SSOT JSON</a> · <a href="/lite-target-cost-results.json">계산 결과 JSON</a> · <a href="/lite-target-cost-reductions.csv" download>항목별 절감 CSV</a></p><h2>확인한 외부 자료</h2><ul>'''+''.join('<li><a href="'+e(s['url'])+'">'+e(s['title'])+'</a></li>' for s in q['sources'])+'''</ul><p>외부 자료는 환율·세율만 뒷받침합니다. 부품별 절감 목표·부대비용·이익률의 근거가 아닙니다.</p></section></main></body></html>'''
    out=io.StringIO(newline='');w=csv.writer(out);w.writerow(['id','name','baseline_usd','challenge_target_usd','saving_target_usd','saving_fraction','evidence','action'])
    for x in r['challenge_rows']:w.writerow([x['id'],x['name'],x['baseline_usd'],x['target_usd'],x['saving_usd'],x['saving_fraction'],'PM_unverified_challenge_not_quote',x['action']])
    return {d/'lite-target-cost.html':page,d/'lite-target-cost-results.json':json.dumps(r,ensure_ascii=False,indent=2)+'\n',d/'lite-target-cost-reductions.csv':'\ufeff'+out.getvalue()}
