"""Read-only projection of the proposed vehicle and service connections."""
from html import escape
import json


def render(d, q, table):
    baseline = json.loads((d / 'platform-baseline.json').read_text())
    product = baseline['lite_product']
    nodes = {n['id']: n for n in q['nodes']}
    edges = {e['id']: e for e in q['connections']}
    if len(edges) != len(q['connections']):
        raise ValueError('Duplicate connection')
    cards = []
    for key, title, detail, link in q['flow']:
        node = nodes[key]
        cards.append(f'<article class="{node["kind"]}"><b>{escape(title)}</b>'
                     f'<p>{escape(detail)}</p><strong>{escape(link)}</strong></article>')
    matrix = table(['연결', '설계 방향', '통합 책임', '허용 범위와 예외'],
                   [[k, e['path'], e['owner'], e['limit']] for k, e in edges.items()])
    checks = table(['시험 조건', '합격 기준 초안', '검증 담당'], q['checks'])
    return f"""
    <section id="boundary">
    <h2>차량에서 앱까지 · 1차 조회 경로</h2>
    <p>{product['seats']}인승 · 최고 {product['max_speed_kmh']}km/h · 도심·혼합 {product['range_target_km']}km 목표 ·
    {escape(product['charging'])} · €{baseline['approved']['lite_retail_target_eur']:,} 목표</p>
    <p>{escape(product['battery_capacity_basis'])}</p>
    <div class="flow">{''.join(cards)}</div>
    <p>화살표는 상태 데이터의 전달 방향이다. 앱은 클라우드에 조회를 요청하며 차량망에 직접 접속하지 않는다.
    외부 완속 충전기는 차량 밖에 두고 충전 허용과 팩 보호는 순정 충전기와 BMS에 맡긴다.</p>
    <p><b>독립 안전 경로</b>　판매국·차량 분류별 의무 기능만 적용한다. 센서 입력과 차량 제어 중재는 E06·E10에서 처리하고 E08은 상태만 전달한다.
    순정 지원이 부족하면 공급사 통합·시험 근거를 확보할 때까지 채택을 보류한다. 자율주행과 편의 주행보조는 제외한다.</p>
    <p><b>후속 설계</b>　로컬 키, 진단 세션, 자체 소프트웨어 업데이트는 별도 권한과 실패 복구 절차를 검토한다. 아래 상세도의 양방향 연결은 후보 범위다.</p>
    <details open><summary>연결별 책임과 권한 · E01–E12</summary>{matrix}</details>
    <h3>벤치 검증 계획 · 실차 검증 전</h3>{checks}
    <p><a href="./lite-interface-register.html">신호·진단 대장</a> · <a href="./lite-adapter-mapping.html">어댑터 매핑</a> ·
    <a href="./lite-kr-cl-safety-gap.html">안전 사양 차이</a> · <a href="./lite-sdv-allocation.json">설계 원본</a></p>
    </section>"""


STYLE = """
.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.flow article{padding:18px;background:#edf4ff;border-top:5px solid #2563eb;display:flex;flex-direction:column}
.flow .joint{background:#fff8e6;border-color:#b9800b}.flow .existing{background:#f1f5f9;border-color:#65758b}
.flow strong:not(:empty)::after{content:" →"}.flow strong{margin-top:auto;color:#164b71}#boundary summary{cursor:pointer;font-weight:bold}
@media(max-width:950px){.flow{grid-template-columns:1fr}.flow strong:not(:empty)::after{content:" ↓"}
#boundary{padding:16px}#boundary .scroll{overflow:auto}}
"""
