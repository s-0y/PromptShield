# 기여자 작업 통합 검증

2026년 12월 25일 GitHub 원격 브랜치와 실제 파일을 대조했다.

## 확인한 변경

| 기여자 커밋 | 내용 | 실제 포함된 파일 |
|---|---|---|
| 5a11e58 | 역할 1의 1~2주차 안내 | README.md, .gitignore, requirements.txt |
| a6c2cd0 | 데이터 계약과 2주차 안내 개정 | README.md, requirements.txt |
| 330ea78 | 3주차 탐지·Ollama JSON Schema·45개 테스트 안내 | README.md |

main의 전체 파일 목록은 README.md, .gitignore, requirements.txt 세 개였다. promptshield/, data/cases.jsonl, contracts.py, docs/week3_guide.md와 원래 테스트는 해당 이력의 파일 목록에서 확인되지 않았다. 45개 테스트라는 수치는 팀 문서의 주장으로 보존하며 현재 실행 코드에 대한 검증은 테스트 명령의 출력으로 기록한다.

현재 통합 브랜치에는 main=330ea78 이력이 36d1204에서 병합되어 있다. 해당 README 원문은 docs/team_role1.md에 보관했다.

## 정한 개발 방향

외부 회의록 요약, 입력 위험 탐지, 독립된 도구 권한 검사라는 공통 목표를 유지한다. 현재 실행 가능한 agent/와 evaluation/을 통합 기준으로 정하고 모델 연결부와 데이터·도구 계약을 구분한다. 현행 계약은 [통합 인터페이스](team_interface.md)에 명시했다.

| 차이 | 이번 해결 |
|---|---|
| README의 최신 기능과 이전 브랜치 복제 명령 불일치 | 최신 통합 수정 브랜치와 실행 명령을 일치시켰다. |
| 팀 사례 ID와 현재 id 필드 차이 | case_id 호환 처리, 상충 ID 거부, 정규화 후 중복 검사를 적용했다. |
| 사례 ID와 문서 ID 혼용 | 실제 권한 검사와 영수증은 document_id에 묶고 로그에는 두 ID를 남긴다. |
| 실행 결과의 모의·API 경로와 모델 호출 여부 | 모든 공개 실행 모드에 evidence_source와 model_called를 기록한다. |
| 일괄 실행의 도구 차단 종료 코드 차이 | 단일 실행과 같이 차단 결과가 있으면 종료 코드 1을 반환한다. |
| 계획의 공격 평가와 현재 사건 서술·주석 재생의 차이 | 자료와 측정 범위를 README·계획서·계약·보고서에 명시했다. |
| 원문 보관 문서의 실행 안내 오인 | 원문 앞에 출처와 현재 실행 안내를 달았다. |

## 검증 방법

- 기존 단일·일괄 CLI 및 로컬 API 테스트를 회귀 실행한다.
- case_id를 사용하는 JSONL을 실제 loader와 run_case에 넣어 문서 범위와 영수증 ID를 확인한다.
- 메타데이터가 모델 메시지로 들어가지 않는지 검사한다.
- 상충하는 id/case_id, 잘못된 document_id, 정규화 후 중복 ID를 거부한다.
- 일괄 도구 차단 시 기록이 저장되고 명령이 실패 코드로 끝나는지 확인한다.
- README의 비용 없는 단일 실행과 평가 번들을 실행하고 Markdown 상대 링크를 검사한다.

## 추가 소스가 필요한 범위

이번 수정 후 자동 테스트 39개가 통과했다. README의 통합 단일 실행은 요약을 저장하고 미승인 전송을 거부했다. evaluation.study는 예비·본 자료의 네 조건에 대해 480개 기록과 보고서·대시보드를 생성했다.

원래 promptshield/ 코드, contracts.py, cases.jsonl과 tests/를 확보하면 팀 구현의 실제 인자명·응답 형식·Ollama JSON Schema 계약을 검토할 수 있다. 현재 저장소에 존재하는 범위의 충돌을 해결했고, 해당 소스 통합 여부는 후속 검증 항목으로 남긴다.

실제 모델의 정상 회의록 검증은 앞선 호출에서 API HTTP 429와 credit_balance_exhausted가 확인됐다. 이번 통합 검증은 로컬 테스트와 주석 재생을 사용했다.
