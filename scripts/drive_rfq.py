"""Drive-set RFQ and blank response sheets; unknown costs never become zero."""
import csv, html, io, json

PRICE_KEYS=('base_set_unit','mandatory_extra_unit','royalty_unit','logistics_unit','nonrecoverable_tax_unit')

def normalized_unit_cost(quote):
    keys=PRICE_KEYS+('nre_unamortized','lifetime_units')
    if any(quote.get(k) is None for k in keys):
        return None
    if quote['lifetime_units'] <= 0 or any(quote[k] < 0 for k in keys[:-1]):
        raise ValueError('Costs must be nonnegative; cumulative volume must be positive')
    return sum(quote[k] for k in PRICE_KEYS)+quote['nre_unamortized']/quote['lifetime_units']

def csv_text(rows):
    out=io.StringIO(newline=''); csv.writer(out).writerows(rows)
    return '\ufeff'+out.getvalue()

def render(d):
    q=json.loads((d/'lite-drive-rfq.json').read_text())
    e=lambda s:html.escape(str(s))
    def table(headers,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    price_rows=[]
    for x in q['candidates']:
        for volume in q['quantities']:
            price_rows.append([x['id'],volume,'견적 미수령','미확인','미확인','미확인','보류'])
    requirements=q['included']+q['technical']
    response=[['document_id','revision','candidate','requirement_id','subject','requirement','response_status','offered_spec','evidence_document_version','deviation','additional_cost_reference','owner','resolution_date']]
    for c in q['candidates']:
        for rid,title,description in requirements:
            response.append([q['id'],q['revision'],c['id'],rid,title,description,'未回答 / 미회신','','','','','',''])
    quote_rows=[['document_id','revision','candidate','order_lot_sets','currency','incoterms_named_place','set_models_motor_inverter_gearbox','base_set_unit','mandatory_extra_unit','royalty_unit','logistics_unit','nonrecoverable_tax_unit','recoverable_vat_unit_cashflow_only','nre_unamortized','nre_already_in_unit_reference','lifetime_units','evidence_quote_id_valid_until','technical_status','scope_status','missing_cost_items','notes']]
    for c in q['candidates']:
        for volume in q['quantities']:
            quote_rows.append([q['id'],q['revision'],c['id'],volume]+['']*17)
    candidates=''.join('<article><h3>'+e(c['id'])+' · '+e(c['name'])+'</h3><p>'+e(c['note'])+'</p><a href="'+e(c['source'])+'">기존 조사 근거</a></article>' for c in q['candidates'])
    style='''*{box-sizing:border-box}body{margin:0;background:#eef3f8;color:#172940;font:18px/1.7 system-ui}main{max-width:1400px;margin:auto;padding:28px}header,section{background:white;border:1px solid #d3deec;border-radius:16px;padding:26px;margin:20px 0}h1{font-size:36px;line-height:1.3}h2{font-size:25px}a{color:#1956aa}table{border-collapse:collapse;width:100%;min-width:800px}td,th{padding:15px;text-align:left;vertical-align:top;border-bottom:1px solid #d3deec}thead{background:#193553;color:white}.scroll{overflow:auto}.notice{background:#fff0c9;padding:18px;border-radius:10px}.formula{background:#193553;color:white;padding:20px;border-radius:12px;font-size:21px}.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}article{border:1px solid #cbd9e8;padding:20px;border-radius:12px}button{font:inherit;background:#193553;color:white;border:0;border-radius:8px;padding:10px 20px;cursor:pointer}nav{display:flex;flex-wrap:wrap;gap:20px}.downloads{display:flex;flex-wrap:wrap;gap:22px}@media(max-width:700px){main{padding:12px}header,section{padding:18px}.cards{grid-template-columns:1fr}h1{font-size:28px}}@media print{nav,button,.downloads{display:none}body{background:white;font-size:11pt}main{padding:0}header,section{border:0;padding:10px;margin:10px 0}h1{font-size:24pt}h2{font-size:16pt}table{min-width:0;font-size:10pt}td,th{padding:7px}.scroll{overflow:visible}thead{display:table-header-group}tr{break-inside:avoid}.formula{color:#172940;background:white;border:1px solid #172940;font-size:13pt}}'''
    page='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 구동계 세트 견적 요청서</title><style>'''+style+'''</style></head><body><main><nav><a href="/">전체 설계</a><a href="/lite-component-review">부품 후보 비교</a><a href="/lite-powertrain-review">출력 계산 근거</a><a href="#price-comparison">세트 총액 비교</a></nav><header><p>'''+e(q['id'])+' · '+e(q['revision'])+'''</p><h1>Lite 구동계 세트<br>견적 요청서</h1><p><b>RFQ — Request for Quotation · 견적 요청서</b></p><p class="notice">'''+e(q['status'])+'''</p><p>소형 EV SDV 플랫폼의 초저가 도심형 Lite용 구동계입니다. 기존 양산품 기반의 가장 경제적인 구성을 제안해 주십시오. 요구를 충족하는 최저 총비용을 비교하며 신규 전용 개발은 필수인 경우에만 이유와 비용을 분리 제출합니다.</p><p><b>'''+e(q['scope'])+'''</b></p><p>20kWh 명목 배터리·최고속도100km/h·도심/혼합100km·AC완속 전용은 제품 기준입니다. 120S·384V·50kW·31kW·120Nm와 중량/기어비/냉각 조건은 부품 조사용 제안·가정이며 최종 차량 사양 승인이 아닙니다. 아래 기술 답변으로 공급 가능한 조건과 차이를 확인합니다.</p><button onclick="window.print()">인쇄 / PDF 저장</button></header><section><h2>견적 수량과 답변 원칙</h2><p><b>1세트 · 100세트 · 1,000세트</b> 각각의 세트 단가와 총액을 제출합니다. '''+e(q['quantity_basis'])+'''</p><p>각 요구에 충족 / 조건부 / 불가 / 미확인으로 답변하고 근거 문서·제품 버전·차이·추가 비용을 연결합니다. 빈칸은 충족이나 무료를 뜻하지 않습니다. 무료/포함이면 0과 포함 근거를 명시합니다.</p><div class="downloads"><a href="/lite-drive-supplier-response.csv" download>기술 답변 양식 CSV</a><a href="/lite-drive-quote-response.csv" download>수량별 세트 견적 양식 CSV</a><a href="/lite-drive-rfq.json" download>요청서 SSOT JSON</a></div></section><section><h2>동일 조건으로 비교할 후보</h2><div class="cards">'''+candidates+'''</div><p>A/B는 견적 비교 후보 식별자이며 기존 차량 시나리오 A안이나 ADAS 단계와 별개입니다. 공급사는 더 저렴한 기존 제품 대안을 제안할 수 있으나 같은 공급 경계와 성능 차이를 제출해야 합니다.</p></section><section><h2>견적에 포함할 공급 범위</h2>'''+table(['ID','항목','요청 내용'],q['included'])+'''</section><section><h2>기술 요청사항</h2>'''+table(['ID','항목','답변과 근거'],q['technical'])+'''<p>기존 <a href="/lite-powertrain-inputs.json">계산 입력</a>과 <a href="/lite-powertrain-results.json">계산 결과</a>를 첨부 참조합니다. 공급사는 자신의 모델/정격 조건으로 차이를 확인해야 합니다. 배터리의 연속/피크 출력 적합성은 별도 미해결 항목입니다.</p></section><section><h2>가격 회신 항목</h2>'''+table(['양식 필드','금액 항목','입력 원칙'],q['pricing_fields'])+'''<p class="formula">동일 조건 대당 총액 = 기본 세트 + 필수 추가비 + 반복 라이선스 + 운송·보험 + 비환급 관세·세금 + 단가 미포함 일회성 비용 ÷ 승인 누적 생산량</p><p>발주 로트 비용과 사업계획상 대당 배분 비용을 구분합니다. 납품 세트 소계는 발주 수량×세트 단가입니다. 1,000세트 로트라는 이유만으로 전체 개발비를1,000대로 상각하지 않습니다. 이미 단가에 상각된 비용·세트 내부 부품별 분해가·차량 공용 냉각비는 다시 더하지 않습니다.</p><p>서로 다른 통화는 승인 환율과 기준일이 확정되기 전 직접 순위를 매기지 않습니다. 동일 통화·인도 장소·보증/권한 범위를 맞춥니다. 환급 가능한 VAT는 원가 합계에서 제외하되 현금 소요로 별도 기록합니다.</p></section><section id="price-comparison"><h2>모터·인버터·감속기 세트 총액 비교표</h2>'''+table(['후보','발주 세트 수','세트 단가','필수 추가비','미상각 개발비','누적 생산량','정규화 대당 총액'],price_rows)+'''<p class="notice">'''+e(q['decision'])+'''</p><p>앞선 모터 단품·중고 구동계 광고가는 이 비교표의 세트 가격으로 대입하지 않습니다. 미회신 금액을0으로 간주하지 않습니다.</p></section><section><h2>상업 조건</h2>'''+table(['분류','제출 내용'],q['commercial'])+'''</section><section><h2>R&amp;R · Roles and Responsibilities · 역할과 책임</h2>'''+table(['역할','책임'],q['roles'])+'''<h2>현재 예산 기준</h2><p>사용자 승인으로 구동계 세트 내부 예산은 $2,500입니다. 실견적 회신값이 아니므로 위 비교표 가격 칸에는 대입하지 않습니다. <a href="/lite-bom-budget">Lite 전체 부품 원가 합산</a>에서 계산 기준을 확인합니다.</p><h2>다음 단계</h2><p>'''+e(q['next'])+'''</p><p>문서 작성과 사이트 반영까지 수행했습니다. 업체 발송·가격 확약·발주·구매는 수행하지 않았습니다.</p></section></main></body></html>'''
    return {d/'lite-drive-rfq.html':page,d/'lite-drive-supplier-response.csv':csv_text(response),d/'lite-drive-quote-response.csv':csv_text(quote_rows)}
