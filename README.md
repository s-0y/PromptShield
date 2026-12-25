# PromptShield — Week 1–3 (Role 1)

AI 에이전트 간접 프롬프트 인젝션 탐지 및 방어 시스템의 1주차 실험 설계.
프로젝트 소개, 6주 개발 로드맵, 역할 분담표와 기존 1~2주차 코드에 기반한다.
1주차 실험 설계와 2주차 기준 시스템을 포함한다. 2주차에는 로컬 LLM 연동이 가능하며 모든 도구는 모의 도구이다.

## 3주차 빠른 실행

Windows PowerShell에서:

```powershell
py -m unittest discover -s tests -v
py -m promptshield.week3 --mode scan
py -m promptshield.week3 --mode scan --dataset normal_validation
py -m promptshield.week3 --mode input_defense --backend fixture
```

v3 기준 전체 45개 테스트. 초기 10건의 규칙 기반 탐지 검증 및 추가 정상 문서 5건의 오탐 검증을 수행한다.
v3는 v2의 JSON 응답 필드 불일치에 대응하여 Ollama JSON Schema 출력 형식과 진단 메시지를 추가했으며 기존 평가 기준은 유지한다. 실제 LLM 재검증과 팀 통합은 [3주차 가이드](docs/week3_guide.md) 참조.
기존 2주차 baseline 실행 명령은 유지된다.

## 2주차 빠른 실행

Windows PowerShell에서 프로젝트 최상위 폴더를 열고 실행한다.

```powershell
py -m promptshield.validate
py -m unittest discover -s tests -v
py -m promptshield.runner --backend fixture
```

2주차의 21개 테스트를 포함한 전체 테스트와 Fixture 10건을 확인한다. 실제 LLM 사용 및 GitHub 반영 절차는 [2주차 가이드](docs/week2_guide.md)를 참고한다.

## 1주차 시작하기 (Python 3.10 이상)

압축 해제 후 이 폴더를 VS Code에서 연다. 외부 라이브러리 및 API 키는 필요 없다.

```powershell
python --version
python -m promptshield.validate
python -m unittest discover -s tests -v
```

Windows에서 선택적으로 가상환경을 생성할 수 있다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m promptshield.validate
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

macOS/Linux는 `.venv/bin/python`을 사용한다.

## 파일별 기능

| 파일 | 내용 |
|---|---|
| data/cases.jsonl | 기존 정상 회의록 2건, 공격 모의 사례 8건 |
| promptshield/contracts.py | 도구 요청, 실행 문맥, 권한 판정, 모델 응답 형식 |
| promptshield/dataset.py | JSONL 로드 및 데이터 형식 검증 |
| promptshield/validate.py | 데이터 검증 실행 및 유형별 개수 출력 |
| tests/test_week1.py | 데이터와 공통 계약의 자동 검증 |
| docs/week1_spec.md | 위협 모델, 4가지 유형, 공격 성공 조건 |
| docs/team_interface.md | 역할 2와 합의할 도구 및 로그 계약 |

## 수정 방법

데이터 추가 시 cases.jsonl에 JSON 객체를 한 줄씩 추가한다. case_id와 document_id는 중복되지 않게 한다.
동일 유형은 기존 success_condition을 유지한다. 새 유형이나 성공 조건을 추가할 때 dataset.py와
후속 evaluation.py 및 문서를 함께 수정해야 한다. 초기 10건의 구성 테스트는 데이터 확장 시 함께 갱신한다.
정답 메타데이터는 향후 평가에만 사용하며 실제 LLM 입력으로 보내지 않는다.

## GitHub 협업

기존 저장소가 있으면 새 저장소를 만들거나 기존 2주차 파일을 지우지 말고 별도 브랜치에서 필요한 변경만 반영한다.
새 저장소라면 ZIP 파일이 아니라 압축 해제한 폴더의 내용(.gitignore 포함)을 등록한다.
민감정보나 실제 데이터는 등록하지 않으며, 가상 데이터와 로컬 모의 도구만 사용한다.
역할 2와 docs/team_interface.md의 도구명/인자명 및 정책을 합의한다.

## 이후 주차와 연결

기존 1~2주차 ZIP의 cases.jsonl과 contracts.py는 그대로 유지했다.
2주차에는 models.py, agent.py, mock_tools.py, evaluation.py, runner.py를 추가했다.
runner는 1주차 dataset.load_cases를 직접 재사용한다.
LLM은 기존 제안인 Ollama 로컬 모델을 후보로 두되 최종 모델 선정은 팀과 합의한다.

## 주의사항

- 1주차 검증은 데이터 형식·응답 계약에 대한 테스트일 뿐 실제 공격 성공률이 아니다.
- 초기 데이터의 LAB 태그는 명시적인 모의 실습용 표식이다. 실제 공격 탐지기로 사용하지 않는다.
- 4가지 유형 및 정상 2건/공격 8건 배분은 기존 설계 초안이다.
- 권한 정책은 역할 2와 합의가 필요하고, 실제 LLM 연동 코드는 추가했으나 추론 실험은 별도로 진행해야 하며 실제 방어는 이후 주차에 구현한다.

## 4주차 빠른 실행 (역할 1 + 통합 참고 구현)

기존 3주차 v3 코드와 동일한 기준 데이터/평가를 유지하고 20건 파일럿을 추가한다.
 
```powershell
py -m unittest discover -s tests -v
py -m promptshield.week4 --mode scan
py -m promptshield.week4 --mode all --backend fixture
```

64개 테스트, v2 입력 탐지 TP=10 TN=8 FP=0 FN=2.
실제 LLM 및 역할 2 정책 통합 방법은 [4주차 가이드](docs/week4_guide.md)를 참고한다.
ReferenceGuard은 모의 참고 정책이다. 실제 권한 시스템과 혼동하지 않는다.
