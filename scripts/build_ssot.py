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
outputs={d/'lite-power-budget.json':json.dumps(q,ensure_ascii=False,indent=2), d/'lite-integrated-power-data.svg':v['integrated_svg']}
for f in (p/'templates').glob('*.html'):
 s=re.sub(r'\{\{(\w+)\}\}',lambda match:v[match[1]],f.read_text());outputs[d/f.name]=s
buf=io.StringIO(newline='');writer=csv.writer(buf);writer.writerow(['load_group','mild_drive_W','winter_sustained_W','individual_peak_W','evidence']);writer.writerows((x['group'],x['mild_W'],x['winter_W'],x['peak_W'],'engineering_assumption_unverified') for x in loads);outputs[d/'lite-power-budget-estimates.csv']=buf.getvalue()
stale=[]
for f,s in outputs.items():
 if '--check' in sys.argv:
  if f.read_bytes()!=s.encode():stale.append(str(f.relative_to(p)))
 else:f.write_bytes(s.encode())
if stale:raise SystemExit('Stale generated views: '+', '.join(stale))
print('SSOT: validated/rendered',len(outputs),'outputs')
