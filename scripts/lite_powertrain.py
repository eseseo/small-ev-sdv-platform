"""Pack arithmetic and longitudinal power requirements, all assumptions explicit."""
import math,json,html

def calculate(q):
 packs=[]
 dc=q['motor_peak_kw']/q['motor_inverter_efficiency']+q['peak_aux_kw']
 for x in q['pack_candidates']:
  v=x['series']*q['cell_nominal_v'];low=x['series']*q['cell_arithmetic_low_v'];high=x['series']*q['cell_arithmetic_high_v'];ah=x['cell_ah']*x['parallel'];amps=dc*1000/low
  packs.append(dict(label=x['label'],series=x['series'],parallel=x['parallel'],cell_ah=x['cell_ah'],cell_count=x['series']*x['parallel'],nominal_v=v,arithmetic_low_v=low,arithmetic_high_v=high,pack_ah=ah,nominal_kwh=v*ah/1000,peak_dc_kw=dc,low_voltage_current_a=amps,cell_c_rate=amps/ah))
 roads=[];m=q['loaded_mass_kg']
 for x in q['road_cases']:
  v=x['speed_kmh']/3.6;t=math.atan(x['grade']);f=m*9.81*(q['crr']*math.cos(t)+math.sin(t))+.5*q['rho']*q['cda_m2']*v*v
  shaft=f*v/q['gear_efficiency']/1000;torque=f*q['wheel_radius_m']/(q['gear_ratio']*q['gear_efficiency'])
  roads.append(dict(**x,motor_shaft_kw=shaft,motor_torque_nm=torque,with_margin_kw=shaft*(1+q['power_margin'])))
 acc=[]
 for peak in [35,40,45,50]:
  v=0;t=0
  while v<100/3.6 and t<90:
   tr=min(q['peak_torque_nm']*q['gear_ratio']*q['gear_efficiency']/q['wheel_radius_m'],peak*1000*q['gear_efficiency']/max(v,.1))
   road=m*9.81*q['crr']+.5*q['rho']*q['cda_m2']*v*v
   v+=max((tr-road)/(m*q['rotating_mass_factor']),0)*.01;t+=.01
  acc.append({'motor_peak_kw':peak,'estimated_0_100_s':round(t,1)})
 return {'packs':packs,'roads':roads,'acceleration':acc,'rpm_at_100':100/3.6/(2*math.pi*q['wheel_radius_m'])*60*q['gear_ratio']}

def render(d):
 q=json.loads((d/'lite-powertrain-inputs.json').read_text());r=calculate(q)
 def table(headers,rows):return '<div style="overflow:auto"><table><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</table></div>'
 packs=table(['비교 구성','셀 수','셀 Ah','명목 kWh','명목 V','산술 하한~상한 V','저전압 피크 A','필요 C-rate'],[[x['label'],x['cell_count'],x['cell_ah'],f"{x['nominal_kwh']:.2f}",f"{x['nominal_v']:.1f}",f"{x['arithmetic_low_v']:.1f}–{x['arithmetic_high_v']:.1f}",f"{x['low_voltage_current_a']:.0f}",f"{x['cell_c_rate']:.2f}C"] for x in r['packs']])
 roads=table(['부하 조건','속도 km/h','경사 %','모터축 요구 kW','10% 여유 kW','모터 토크 Nm'],[[x['label'],x['speed_kmh'],x['grade']*100,f"{x['motor_shaft_kw']:.1f}",f"{x['with_margin_kw']:.1f}",f"{x['motor_torque_nm']:.1f}"] for x in r['roads']])
 acc=table(['모터 최대출력 kW','0→100km/h 계산 초'],[[x['motor_peak_kw'],x['estimated_0_100_s']] for x in r['acceleration']])
 style='body{margin:0;background:#eef3f8;color:#172940;font:18px/1.7 system-ui}main{max-width:1400px;margin:auto;padding:28px}header,section{background:white;border:1px solid #d3deec;border-radius:14px;padding:24px;margin:20px 0}table{border-collapse:collapse;width:100%;min-width:850px}th,td{padding:13px;text-align:left;border-bottom:1px solid #d3deec}a{color:#2456aa}'
 page='<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lite 20kWh 팩·모터 검토</title><style>'+style+'</style><main><nav><a href="/">전체 설계</a> · <a href="/lite-product-definition">승인 제품 정의</a></nav><header><h1>Lite 20kWh · 팩 전압·셀 구성·모터 출력</h1><p><b>승인: 명목 약 20kWh 설계 기준.</b> 가용 에너지는 기존 비교 가정 90%일 때 약 18kWh이며 실부품 확정 전입니다.</p><p><b>PM 추천 검토안: 120S1P · 약 52Ah · 384V 명목 / 모터 최대 45–50kW, 연속 30–35kW급 검토(아래 조건에서 최소 약 31kW 필요), 최대 토크 약 120Nm.</b> 셀·인버터·감속기·냉각의 공급사 보증 사양은 미확보입니다. 전압과 출력은 이번 검토 제안이며 승인 사양이 아닙니다.</p></header><section><h2>팩 전압과 셀 구성 비교</h2><p>LFP 셀 명목 3.2V, 산술 하한 2.5V·상한 3.65V를 비교 가정으로 적용했습니다. 실제 셀 모델의 허용 범위나 운용 SOC 경계를 지정하는 값이 아닙니다. 52/65/100Ah 셀은 존재·조달·차량 적합성을 확인하지 않은 수학적 용량 후보입니다.</p>'+packs+'<p>S는 직렬, P는 병렬입니다. 예: 120S1P는 120개 직렬·병렬 1열. 120S2P×26Ah도 같은 명목 에너지지만 셀 수가 240개로 늘어납니다. 셀 수를 병렬로 늘려도 같은 에너지·화학계에서 요구되는 C-rate 자체가 자동으로 낮아지지는 않습니다.</p><p>전류는 모터축 최대 50kW ÷ 모터·인버터 효율 90% + 보조 3kW = 약 58.6kW를 산술 하한 전압에서 공급하는 계산입니다. 실제 전압 강하·저온·노화·부하 지속시간은 추가 확인 대상입니다. 이 표는 접속·조립 지침이 아닙니다.</p></section><section><h2>왜 120S인가</h2><p>64S 저전압 대안은 전류가 커지고 기존 400V급 부품 재사용 범위가 좁아질 수 있습니다. 96S는 전류와 케이블·반도체 비용을 비교할 대안입니다. 120S는 400V급 구동·충전 부품과의 접점이 있고 128S보다 산술 상한이 낮아 우선 검토합니다. 최저 가격이라는 결론은 실견적 전에는 내릴 수 없습니다.</p><p>기존 Brogen DC/DC 공개 구성의 206–454V와 대조하면 120S 산술 300–438V는 범위 안이지만, 이는 제품 호환 승인이나 전 범위 정격 출력 보증이 아닙니다. 128S 산술 상한 467.2V는 이 구성의 상한을 넘습니다. 기존 공급사 정보는 <a href="/lite-dcdc-review">후보 비교표</a>에서 확인합니다.</p><p>BMS 감시 채널·셀 규격·퓨즈·접촉기·프리차지·절연·고장 차단·냉각·충돌 보호는 별도 설계가 필요합니다. 부품에 따라 운용 전압 창을 더 좁혀야 합니다. 가용 에너지 90%를 이 전압 양 끝에서 단순 추정할 수 없습니다.</p></section><section><h2>최고속도보다 등판과 가속이 모터 크기를 결정</h2><p>검토 중량 1,600kg: 기존 무거운 차체·5인 계산을 반올림한 가정이며 승인 총중량이 아닙니다. CdA 0.70m², Crr 0.011, 공기밀도 1.225kg/m³, 감속 효율 95%, 바퀴 반경 0.28m, 감속비 9:1을 가정했습니다. 경사율 10%는 각도 10도가 아닙니다.</p>'+roads+'<p>약 31kW 연속 요구는 5% 경사 80km/h·10% 경사 50km/h를 약 10% 여유로 검토한 값입니다. 모터·인버터가 실제 냉각 조건에서 지속 공급하는지 확인해야 합니다. 20% 경사 20km/h의 토크 요구에 10% 여유를 더하면 약 118Nm이므로 120Nm를 토크 검토 기준으로 둡니다. 출발·타이어 접지력·축하중·장시간 등판은 미검증입니다.</p></section><section><h2>최대출력 비교</h2>'+acc+'<p>120Nm 토크 제한·출력 제한·평지·1,600kg로 시간 적분한 결과입니다. 피크 전력 지속시간, 타이어 접지력, 제어 제한, SOC·저온 출력 저하를 보증하지 않으며 가속 목표 승인도 아닙니다. 최대출력 45–50kW를 비교하되 50kW에서 약 19초가 나오는 수준입니다.</p><p>100km/h에서 모터 회전수는 약 '+f"{r['rpm_at_100']:.0f}"+'rpm입니다. 모터 속도·토크 곡선과 전압 저하 시 출력 유지, 감속기 정격을 확인해야 합니다.</p></section><section><h2>셀 출력이 아직 가장 큰 미결 항목</h2><p>120S1P 52Ah 예시는 하한 전압에서 약 195A, 약 3.75C의 방전 능력을 요구합니다. 연속 모터축 30kW와 보조 3kW도 같은 효율·전압 가정에서 약 121A·2.33C입니다. 저가 저장용 1C 셀을 에너지 용량만 보고 선택하면 출력 요구를 충족하지 못할 수 있습니다.</p><p>AC 완속 전용이라 충전 C-rate는 낮출 수 있어도 가속·등판의 방전 C-rate는 남습니다. 약 20kWh 팩의 온도·SOC·노화별 연속/피크 전류, 피크 허용시간과 냉각 조건부터 공급사 자료로 확인해야 합니다.</p></section><section><h2>실제 부품 조사</h2><p><a href="/lite-component-review">실제 셀·모터·인버터 후보와 가격 비교</a>에서 공개 판매가와 적용 조건을 확인합니다. 본 페이지의120S·50kW 기준으로 부품 조사는 승인됐으며, 부품 선정은 아직 미확정입니다.</p></section><section><h2>출처와 다음 승인</h2><p><a href="https://presse.dacia.de/spring-pressemappe/?lang=de">Dacia 공식 2024 Spring 자료</a>는 기존 33/48kW 전기 구동의 규모 참고입니다. 우리 출력 계산을 검증하는 자료가 아닙니다. <a href="https://www.evebattery.com/en/passenger-vehicles">EVE 승용차 배터리 소개</a>는 LFP 적용 참고이며 위 셀 용량·3.75C 보증의 근거가 아닙니다.</p><p><a href="/lite-powertrain-inputs.json">비교 입력 JSON</a> · <a href="/lite-powertrain-results.json">계산 결과 JSON</a>. 실제 견적·선정·조립·실차 시험은 수행하지 않았습니다.</p><p><b>조사 기준 승인:</b> 400V급 120S 우선·모터 최대50kW·조건부 연속 최소약31kW·120Nm로 실제 후보를 비교했습니다. 선정/구매 승인은 별도입니다. 96S·45kW는 비용 비교 대안으로 남깁니다. 확정 전에 셀 출력 가능 여부를 확인합니다.</p></section></main></html>'
 return page,r
