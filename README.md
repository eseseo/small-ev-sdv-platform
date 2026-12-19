# Small EV SDV Platform

소형 EV SDV 플랫폼: Lite / Standard 설계 및 개발 기록.

## SSOT

승인 기준 원본: dist/platform-baseline.json. 부하·전원 상태·인터페이스 원본은 sources에 지정된 JSON입니다. HTML/SVG는 표현 뷰이며 기존 중복 수치는 단계적 이관 대상입니다. 승인·추정·미정 상태를 구분하고 변경 시 원본과 관련 뷰를 함께 검토합니다.

## 현재 상태

시스템·전력망·전원 상태 초안, 가정 기반 전력 예산, DC/DC 후보 비교·요구서, AC 충전 기준안 작성. KUKSA 벤치 및 모의 검증 포함. 실차·양산 검증 완료 아님.

## 구성

- dist/: HTML 문서와 설계 데이터
- models/: SysML 및 PlantUML 모델
- integration/: KUKSA·다이어그램 통합 코드
- contracts/, tests/: 조회 계약 및 검증

## 공개 범위

라이선스는 아직 결정되지 않았습니다. 외부 라이브러리의 라이선스는 해당 패키지에 따릅니다. 원문 첨부자료나 인증정보는 포함하지 않습니다.

## SSOT 자동 반영

`dist/platform-baseline.json`의 승인 AC 기준과 `dist/lite-power-budget.json`의 loads/assumptions를 수정한 뒤 다음을 실행합니다.

```sh
python3 scripts/build_ssot.py
python3 scripts/build_ssot.py --check
```

HTML 5개는 `templates/`를 원본으로 생성합니다. 생성된 dist HTML의 직접 수정은 다음 생성 시 사라집니다. 전력 합계·DC/DC 계산값·주차 배터리 계산값·부하 CSV도 재계산합니다. GitHub Actions가 생성 누락을 검사합니다.

아키텍처 SVG, 전원 상태표 및 과거 참고 문서는 아직 자동 생성 범위 밖입니다. 공급사 제품 사양과 비교 예시 값은 플랫폼 승인값과 구분합니다. 현재는 전 문서의 완전한 SSOT 전환이 아니라 승인 AC와 전력 예산의 자동 반영 단계입니다.

전원 모드·ECU 상태 매트릭스·전원/통신 매핑 SVG는 `scripts/power_views.py`가 JSON에서 생성합니다. `build_ssot.py --check`에서 모드 ID와 상태 코드 일관성을 검사합니다. 초기 HPC 참고도 및 일반 물리 아키텍처 SVG는 이관 범위 밖의 역사/설명 뷰로 유지합니다.

## 약어 풀네임

`dist/abbreviations.json`이 영문 전체 이름·한글 설명의 단일 원본입니다. `scripts/abbreviations.py`가 모든 HTML(하위 디렉터리 포함)의 본문·인라인 도면에서 사용한 용어를 찾아 페이지별 설명표와 전체 사전을 생성합니다. 생성 후 `build_ssot.py --check`로 누락·변경을 검사합니다. URL·코드·신호 식별자는 확장하지 않습니다. PM/IP처럼 여러 뜻이 있는 단어는 사전에 문맥을 명시합니다.
