"""Transparent synthetic longitudinal model. Not WLTP or vehicle validation."""
import json,math,html

def calculate(q):
 trace=[]
 def hold(v,n):trace.extend([v/3.6]*n)
 def ramp(a,b,n):trace.extend([(a+(b-a)*(i+1)/n)/3.6 for i in range(n)])
 for seg in q['trace']:
  if seg['type']=='hold':hold(seg['speed_kmh'],seg['seconds'])
  else:ramp(seg['from_kmh'],seg['to_kmh'],seg['seconds'])
 out=[]
 for case in q['cases']:
  for gross in q['capacities_kwh']:
   mass=case['curb_kg']+case['payload_kg']+(gross-q['reference_pack_kwh'])/q['incremental_pack_kwh_per_kg']
   energy=0;distance=0;prev=0;parts={'traction_kwh':0,'regen_kwh':0}
   for v in trace:
    vm=(prev+v)/2;acc=v-prev
    force=mass*9.81*q['crr']+.5*q['air_density']*q['cda_m2']*vm**2+mass*q['rotating_mass_factor']*acc
    power=force*vm
    e=(power/q['drive_efficiency'] if power>=0 else power*q['regen_efficiency'])/3600000
    energy+=e;parts['traction_kwh' if e>=0 else 'regen_kwh']+=e
    distance+=vm/1000;prev=v
   hours=(len(trace)+case['extra_idle_seconds_per_cycle'])/3600
   traction=energy/distance*100
   aux=q['base_aux_battery_kw']*hours/distance*100
   hvac=case['hvac_battery_kw']*hours/distance*100
   consumption=traction+aux+hvac
   available=gross*q['usable_fraction']*case['cold_available_factor']*case['state_of_health']
   demand=consumption*(1+q['energy_margin'])+case['warmup_kwh_per_trip']
   range_km=max(available-case['warmup_kwh_per_trip'],0)/(consumption*(1+q['energy_margin']))*100
   out.append(dict(case=case['name'],gross_kwh=gross,mass_kg=round(mass,1),average_kmh=round(distance/hours,2),traction_kwh_100=round(traction,3),aux_kwh_100=round(aux,3),hvac_kwh_100=round(hvac,3),consumption_kwh_100=round(consumption,3),available_kwh=round(available,3),demand_100km_kwh=round(demand,3),range_with_margin_km=round(range_km,1),passes_100km=demand<=available))
 return out

def render(d):
 q=json.loads((d/'lite-energy-model.json').read_text());r=calculate(q)
 headers=['조건','명목 kWh','주행 중량 kg','평균 km/h','구동 에너지','보조 부하','공조','100km 필요 kWh¹','가용 kWh','거리 km¹']
 rows=[[x['case'],x['gross_kwh'],x['mass_kg'],x['average_kmh'],f"{x['traction_kwh_100']:.1f}",f"{x['aux_kwh_100']:.1f}",f"{x['hvac_kwh_100']:.1f}",f"{x['demand_100km_kwh']:.1f}",f"{x['available_kwh']:.1f}",x['range_with_margin_km']] for x in r]
 table='<div style="overflow:auto"><table><tr>'+''.join('<th>'+html.escape(h)+'</th>' for h in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</table></div>'
 style='body{background:#eef3f8;color:#172940;font:17px/1.7 system-ui;margin:0}main{max-width:1450px;margin:auto;padding:28px}section,header{background:white;border:1px solid #d1ddeb;padding:24px;border-radius:14px;margin:20px 0}table{border-collapse:collapse;width:100%;min-width:1150px}td,th{padding:12px;text-align:left;border-bottom:1px solid #d1ddeb}a{color:#2456aa}'
 page='<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 중량·공조 배터리 검토</title><style>'+style+'</style><main><nav><a href="/">전체 설계</a> · <a href="/lite-battery-options">단순 용량 비교</a></nav><header><h1>Lite 배터리 · 중량과 공조를 넣은 검토</h1><p><b>PM 권고: 20kWh를 우선 설계 후보, 18kWh를 원가 절감 대안으로 좁힙니다.</b> 15kWh는 여름·5인 여유가 부족해 우선 후보에서 제외합니다. 모두 가정 기반 결과로 부품 선정 승인 전입니다.</p><p>A안은 도심·혼합 100km 목표입니다. 겨울·저속 정체의 100km 보장으로 확대하지 않았습니다.</p></header><section><h2>조건별 계산 결과</h2><p>구동·보조·공조는 배터리에서 소비한 kWh/100km입니다. ¹필요 에너지와 거리는 10% 에너지 여유 및 초기 냉난방 에너지를 포함한 계산입니다. 인증 주행거리가 아닙니다.</p>'+table+'</section><section><h2>공개한 가정</h2><ul><li>18kWh 기준 공차 1,100kg. 민감도 공차 1,100/1,200kg. 탑승 2인 150kg / 5인 375kg. 적재 한도와 차체 중량은 미확정.</li><li>팩 용량 차이에 따른 중량 변화는 120Wh/kg의 증분 비에너지 가정. 실제 팩 전체 비에너지는 아니며 케이스 고정 중량을 모델링하지 않음.</li><li>CdA 0.70m², 구름저항계수 0.011, 공기밀도 1.225kg/m³, 구동 효율 86%, 회생 효율 55%, 회전 질량 계수 1.05. 모두 자체 가정.</li><li>배터리 측 보조 부하 0.25kW: 전자장비·송풍 등 포함. 공조 값은 추가 압축기/히터 전력이며 송풍을 중복 합산하지 않음. 온화 0.3 / 여름 1.0 / 겨울 2.5kW 평균, 초기 냉난방 0 / 0.2 / 0.6kWh를 한 번 반영.</li><li>가용 SOC 창 90%. 겨울 가용 에너지 계수 85%, 신품 SOH 100%; 노화 별도 사례 SOH 80%. 겨울 계수·난방 전력은 온도 실측과 연결되지 않은 스트레스 가정.</li><li>도심 정차·50km/h·근교 80km/h를 합친 250초/약 3.26km 합성 사이클. 느린 정체는 사이클당 정차 250초 추가. 초기 예열은 100km 전체에 한 번이며 여러 짧은 주행을 반복하면 결과가 나빠질 수 있음.</li></ul></section><section><h2>계산식·한계</h2><p>바퀴 힘 = m·g·Crr + ½ρ·CdA·v² + m·회전계수·가속도. 양의 바퀴 에너지는 구동 효율로 나누고, 음의 에너지는 회생 효율을 곱합니다. 여기에 시간에 비례한 보조·공조 부하를 더했습니다.</p><p>평지·무풍 가정입니다. 경사·바람·타이어 온도·배터리 내부저항 지도·회생 제한·최대 모터 출력·정격 적재·제상 성능은 미검증입니다. 10% 여유는 인증 안전계수나 위험 커버 보증이 아닙니다. 표의 정밀도는 계산 출력일 뿐 입력의 정확도를 뜻하지 않습니다.</p><p>100km/h 정속 100km는 이 표로 보증하지 않습니다. 5인승 차량의 충돌안전·구조·제동 검증도 별도입니다.</p></section><section><h2>왜 20kWh인가</h2><p>18kWh는 신품·2인·일반 공조에서는 가능성이 있지만, 5인·무거운 차체·여유 에너지를 합치면 빠듯합니다. 20kWh도 겨울 정체나 노화까지 100km를 보장하지 못합니다. 원가를 최우선하면 18kWh를 유지할 수 있으나 공차·공조·표준 운행 조건을 더 엄격히 관리해야 합니다.</p><p>후속 사용자 승인으로 20kWh가 명목 설계 기준이 되었습니다. 이 페이지는 그 승인에 사용한 계산 근거입니다. 다음은 20kWh를 계산 기준으로 사용할지 검토하고, 팩 전압·셀 직렬 수·모터 요구 출력을 함께 비교하는 단계입니다. 실견적 없이 판매가나 절감액을 확정하지 않습니다.</p></section><section><h2>참고 근거와 원본</h2><p><a href="https://www.media.dacia.com/dacia-spring-an-optimised-driving-experience-still-at-an-affordable-price/?lang=eng">Dacia 공식 Spring 자료</a>: 약 1톤의 4인승 및 CdA 개선 사례를 규모 참고로만 사용했습니다. 우리 5인승의 중량을 검증하는 자료가 아닙니다. <a href="https://research-hub.nlr.gov/en/publications/climate-control-load-reduction-strategies-for-electric-drive-vehi-4/">NREL 공조 연구</a>는 공조가 주행거리에 미치는 영향의 근거이며 위 공조 숫자를 제공하는 자료가 아닙니다.</p><p><a href="/lite-energy-model.json">모델 입력 JSON</a> · <a href="/lite-energy-results.json">계산 결과 JSON</a></p></section></main></html>'
 return page,r
