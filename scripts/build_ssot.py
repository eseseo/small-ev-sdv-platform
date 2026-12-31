"""Render maintained views from canonical JSON; --check rejects stale output."""
import json,re,csv,io,sys,html
from pathlib import Path
p=Path(__file__).resolve().parents[1];d=p/'dist'
b=json.loads((d/'platform-baseline.json').read_text());q=json.loads((d/'lite-power-budget.json').read_text());a=q['assumptions'];loads=q['loads']
m=sum(x['mild_W'] for x in loads);w=sum(x['winter_W'] for x in loads);peak=sum(x['peak_W'] for x in loads);target=(w+a['lv_charge_allowance_W'])*(1+a['design_margin']);parking=a['sleep_A']*24*a['parking_days']+a['wake_W']/a['nominal_V']*a['wake_minutes_per_day']/60*a['parking_days'];cap=parking/(a['usable_SOC_fraction']*a['cold_aging_factor'])
q['results']=dict(mild_W=m,winter_W=w,sum_individual_peak_W=peak,dcdc_output_target_W=round(target,2),parking_Ah=parking,battery_capacity_Ah=cap)
v={'ac':b['approved']['lite_ac'],'target1':f'{target:,.1f}','target0':f'{target:,.0f}','targetk':f'{target/1000:.3f}','targetplain':f'{target:.1f}','wintercomma':f'{w:,}','winter':str(w),'peakcomma':f'{peak:,}','peak':str(peak),'mild':str(m),'parking':f'{parking:.2f}','capacity':f'{cap:.1f}','energy':f'{m/100:.2f}','hvenergy':f'{m/100/.92:.2f}','peakgap':str(max(peak-2500,0)),'margin25':f'{2500-target:.0f}','margin20':f'{2000-target:.0f}'}
v['load_rows']=''.join('<tr><td>'+html.escape(x['group'])+'</td>'+''.join('<td>'+str(x[k])+'</td>' for k in ['mild_W','winter_W','peak_W'])+'</tr>' for x in loads)+f'<tr><th>합계</th><th>{m}</th><th>{w}</th><th>{peak}</th></tr>'
from power_views import render
v.update(render(d))
market_strategy=json.loads((d/'lite-market-strategy.json').read_text())
v['market_summary']='<aside style="padding:20px;background:#e8f4f8;border-left:6px solid #176079"><b>타깃: '+html.escape(' · '.join(x['name'] for x in market_strategy['regions']))+'</b><p>첫 출시국은 미선정입니다. 필리핀은 기존 세금·가격 비교 시나리오이며, 약€6,420 공급가 상한은 해당 가정의 계산입니다. 프랑스·인도네시아·칠레·한국의 별도 계산을 추가했습니다. <a href="/lite-country-market-review">국가별 안전·세금·공급가 상한</a></p><a href="/lite-air-platform-fit">공개자료 적합성과 업체 질문 보기</a></aside>'
outputs={d/'lite-power-budget.json':json.dumps(q,ensure_ascii=False,indent=2), d/'lite-integrated-power-data.svg':v['integrated_svg'],d/'lite-power-lv.svg':v['low_voltage_svg']}
for f in (p/'templates').glob('*.html'):
 s=re.sub(r'\{\{(\w+)\}\}',lambda match:v[match[1]],f.read_text())
 product=b.get('lite_product')
 if product:
  notice='<aside style="padding:20px;background:#eaf0fb;border-left:5px solid #2456aa;margin:20px 0"><b>최신 Lite 기준 · '+html.escape(b['revision'])+'</b><p>'+html.escape(product['body'])+' / 최고속도 '+str(product['max_speed_kmh'])+'km/h / 주행거리 '+str(product['range_target_km'])+'km 목표 / '+html.escape(product['charging'])+'</p><p>최신 방향은2인승·100km/h·도심혼합100km·€9990 목표입니다. 배터리/전압/모터는 실제2인승 플랫폼에 맞춰 재검토합니다. 기존5인승·20kWh·50kW 계산과40kWh·250km안은 이전 참고 자료입니다. <a href="/lite-2seat-platforms">최신 양산 플랫폼 비교</a></p></aside>'
  pos=s.index('>',s.index('<main'))+1
  s=s[:pos]+notice+s[pos:]
 outputs[d/f.name]=s
buf=io.StringIO(newline='');writer=csv.writer(buf);writer.writerow(['load_group','mild_drive_W','winter_sustained_W','individual_peak_W','evidence']);writer.writerows((x['group'],x['mild_W'],x['winter_W'],x['peak_W'],'engineering_assumption_unverified') for x in loads);outputs[d/'lite-power-budget-estimates.csv']=buf.getvalue()

product=b['lite_product']
style='body{margin:0;background:#edf2f8;color:#172940;font:18px/1.7 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:30px}section,header{background:white;border:1px solid #d7e0ec;border-radius:16px;padding:26px;margin:20px 0}table{border-collapse:collapse;width:100%}td,th{padding:14px;text-align:left;border-bottom:1px solid #d7e0ec}a{color:#2456aa}'
rows=[('제품','Lite · '+product['body']),('포지션',b['product_tiers']['Lite']),('좌석',str(product['seats'])+'인승 · 사용자 최신 방향'),('최고속도',str(product['max_speed_kmh'])+'km/h 목표'),('주행거리',str(product['range_target_km'])+'km 목표'),('주행거리 시험 기준',product['range_test_basis']),('충전',product['charging']),('AC 출력',product['ac_power']),('배터리',product['battery_capacity_basis']),('안전/주행보조',product['adas']),('판매가격','€9,990 · VAT 포함/보조금 전 사용자 지시 목표; 원가 달성 미확인'),('Standard',b['product_tiers']['Standard']),('Luxury',b['product_tiers']['Luxury'])]
rows.extend([('타깃 시장',' · '.join(x['name'] for x in market_strategy['regions'])),('첫 출시국','미선정 · 필리핀은 세금/원가 비교 시나리오')])
page='<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 최신 제품 정의</title><style>'+style+'</style><main><nav><a href="/">전체 설계</a> · <a href="/platform-baseline.json">SSOT 원본</a></nav><header><p>사용자 승인 방향 · '+html.escape(b['revision'])+'</p><h1>Lite 최신 제품 정의</h1><p>초저가 도심형 소형차로 재정의했습니다. 제품 방향 승인이며 실차 성능 검증 전입니다.</p></header><section><table>'+''.join('<tr><th>'+html.escape(k)+'</th><td>'+html.escape(v)+'</td></tr>' for k,v in rows)+'</table></section><section><h2>이전안의 처리</h2><p>크로스오버·40kWh·250km·DC 급속 포함 자료는 이전 검토안입니다. Standard의 검토 후보로만 보존하며 자동 확정하지 않습니다. 기존 전력 예산·DC/DC 후보도 새 Lite 부하와 배터리 구성에 맞춰 재검토합니다.</p><h2>다음 단계</h2><p>100km 목표의 측정 조건과 에너지 소비 가정을 정리해 배터리 후보 용량을 비교합니다. 기존20kWh는 이전 계산의 승인 이력으로 보존합니다.2인승·100km/h·100km 양산 플랫폼을 비교하고 배터리 용량·전압·구동계 사양을 다시 검토합니다. <a href="/lite-2seat-platforms">최신 비교표</a></p></section></main></html>'
outputs[d/'lite-product-definition.html']=page

from battery_view import render as battery_render
outputs[d/'lite-battery-options.html']=battery_render(d)
from lite_energy_model import render as energy_render
energy_page,energy_results=energy_render(d)
outputs[d/'lite-energy-review.html']=energy_page
outputs[d/'lite-energy-results.json']=json.dumps(energy_results,ensure_ascii=False,indent=2)
from lite_powertrain import render as powertrain_render
powertrain_page,powertrain_results=powertrain_render(d)
outputs[d/'lite-powertrain-review.html']=powertrain_page
outputs[d/'lite-powertrain-results.json']=json.dumps(powertrain_results,ensure_ascii=False,indent=2)
from component_review import render as component_render
component_page,component_results=component_render(d)
outputs[d/'lite-component-review.html']=component_page
outputs[d/'lite-component-cost-results.json']=json.dumps(component_results,ensure_ascii=False,indent=2)
from drive_rfq import render as drive_rfq_render
outputs.update(drive_rfq_render(d))
from bom_budget import render as bom_budget_render
outputs.update(bom_budget_render(d))
from target_cost import render as target_cost_render
outputs.update(target_cost_render(d))
from two_seat_platforms import render as two_seat_render
outputs.update(two_seat_render(d))
legacy_pages={"lite-bom-budget.html","lite-target-cost.html","lite-energy-review.html","lite-powertrain-review.html","lite-battery-options.html","lite-drive-rfq.html","lite-component-review.html"}
for f in list(outputs):
 if f.name in legacy_pages:
  s=outputs[f]; pos=s.index(">",s.index("<main"))+1
  note='<aside style="padding:20px;background:#fff0c7;border-left:6px solid #a87100;margin:20px 0"><b>이전 계산/조사 자료 · 최신 Lite는2인승·100km/h·100km</b><p>본문의5인승·20kWh·50kW·1600kg 및그원가값은 이전안입니다. 새2인승 부품사양/가격으로 확정하지 않습니다. <a href="/lite-2seat-platforms">최신 양산 플랫폼 비교</a></p></aside>'
  outputs[f]=s[:pos]+note+s[pos:]
from air_battery import render as air_battery_render
outputs.update(air_battery_render(d))
from sdv_allocation import render as allocation_render
outputs.update(allocation_render(d))
from interface_register import render as interface_register_render
outputs.update(interface_register_render(d))
from lite_status_mock import render as lite_status_mock_render
outputs.update(lite_status_mock_render(d))
from adapter_mapping import render as adapter_mapping_render
outputs.update(adapter_mapping_render(d))
from philippines_review import render as philippines_review_render
outputs.update(philippines_review_render(d))
from battery_tradeoff import render as battery_tradeoff_render
outputs.update(battery_tradeoff_render(d))
from platform_requirements import render as platform_requirements_render
outputs.update(platform_requirements_render(d))
from platform_fit import render as platform_fit_render
outputs.update(platform_fit_render(d))
from country_market_review import render as country_market_review_render
outputs.update(country_market_review_render(d))
from safety_gap import render as safety_gap_render
outputs.update(safety_gap_render(d))
from lite_safety import apply as apply_lite_safety
apply_lite_safety(d,outputs)
from abbreviations import process_outputs
process_outputs(d,outputs)
from readability import apply as apply_readability
apply_readability(d,outputs)
stale=[]
for f,s in outputs.items():
 if '--check' in sys.argv:
  if f.read_bytes()!=s.encode():stale.append(str(f.relative_to(p)))
 else:f.write_bytes(s.encode())
if stale:raise SystemExit('Stale generated views: '+', '.join(stale))
print('SSOT: validated/rendered',len(outputs),'outputs')
