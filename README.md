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
