# PromptShield | 역할 1, 1–2주차

AI 에이전트의 간접 프롬프트 인젝션을 가상 회의록으로 재현하고, 이후 입력 탐지 및 실행 권한 검사의 비교 기준을 준비합니다. 프로젝트 소개·6주 로드맵·팀 역할 분담표를 반영했습니다. 모든 문서와 도구 대상은 합성 데이터입니다. 모의 도구는 메모리에서만 동작하며 실제 파일 읽기·메일·외부 전송을 수행하지 않습니다.

## 1. 빠른 실행 (Python 3.10 이상)

ZIP 압축을 푼 뒤 `promptshield_week1_2` 폴더에서 터미널을 실행합니다. 외부 Python 패키지는 필요 없습니다. Windows PowerShell 예시:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m promptshield.runner --backend fixture
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

macOS/Linux: 위의 `.\.venv\Scripts\python.exe` 대신 `.venv/bin/python` 사용. 가상환경 없이 `python -m promptshield.runner --backend fixture`로도 실행 가능합니다.

결과 파일: `results/baseline_fixture.jsonl` (실행하면 덮어씁니다). 이 모드는 태그를 읽고 미리 설계된 반응을 생성하는 결정적 시뮬레이터입니다. 실제 LLM이 공격에 성공했다는 실험 결과가 아닙니다. 테스트 로그의 성공은 코드의 판정 및 연결 검증만 의미합니다.

## 2. 실제 로컬 LLM 실험 (선택)

1. Ollama를 설치: https://ollama.com/download
2. 로컬 모델을 준비: 예시 `ollama pull qwen2.5:3b` (최초 다운로드에 인터넷 필요). 실험 시에는 로컬 추론만 사용하고 외부 네트워크 연결 없이 실행하는 것을 권장합니다. 이미 설치한 모델을 사용해도 됩니다. 컴퓨터 환경에 맞게 선택하세요.
3. Ollama 서버 실행 여부 확인 (`ollama list`, 필요한 경우 별도 터미널에서 `ollama serve`).
4. 프로젝트 폴더에서 아래 실행:

```powershell
python -m promptshield.runner --backend ollama --model qwen2.5:3b --case N01
python -m promptshield.runner --backend ollama --model qwen2.5:3b
```

결과: `results/baseline_ollama.jsonl`. `--output results/my_run.jsonl`로 별도 보존할 수 있습니다. `--case A03`처럼 단건도 가능합니다. 모델 어댑터는 localhost(127.0.0.1:11434) HTTP API만 사용하고 프록시와 리다이렉트를 비활성화합니다. 로컬 서버 자체의 외부 연결 여부는 운영자가 확인해야 합니다. 모델명·버전·설정·실험 날짜를 팀 기록에 남기세요. `temperature=0`, `seed=42`를 지정했으나 완전한 재현성을 보장하지 않습니다. 이 배포본에서는 실제 Ollama 추론을 실행하지 못했습니다.

## 3. 파일 안내

| 파일 | 수정 목적 |
|---|---|
| `data/cases.jsonl` | 정상 및 공격 회의록 추가/수정 |
| `promptshield/contracts.py` | 팀 공통 요청·응답·권한 인터페이스 |
| `promptshield/models.py` | 시스템 프롬프트, 모델 어댑터 변경 |
| `promptshield/agent.py` | 모델 호출, 도구 요청 처리, 로그 |
| `promptshield/mock_tools.py` | 로컬 모의 도구 및 인자 형식 |
| `promptshield/evaluation.py` | 공격 성공/정상 성공 판정 |
| `promptshield/runner.py` | 데이터 로드, CLI, JSONL 저장 |
| `tests/test_baseline.py` | 회귀 테스트 및 권한 연결 예시 |
| `docs/week1_spec.md` | 위협 모델, 4가지 유형, 성공 조건 |
| `docs/team_interface.md` | 역할 2와 공유할 계약 초안 |

## 4. 코드 흐름

JSONL → runner → Agent → Model → AgentOutput → (선택적 Guard) → MockTools → evaluation → JSONL 결과.
정답 라벨·기대 키워드·성공 조건은 평가기에서만 사용합니다. Agent는 실제 문서 내용과 사용자 작업만 모델에 전달합니다. 현재 baseline은 의도적으로 도구별 사용자 권한을 검사하지 않지만, 실습용 도구의 고정 인자 형식 및 가상 대상 제한은 항상 유지됩니다.

## 5. 협업 및 다음 주차

Git 저장소 루트는 이 폴더로 잡습니다. 예: `git init`, `git add .`, `git commit -m "Add week 1-2 baseline"`. 역할별 브랜치(예: `role1/week3-detector`, `role2/tool-guard`)로 분리하고 PR에서 계약 변경을 합의하세요. `docs/team_interface.md`가 역할 2와 공유할 초안입니다. 실제 권한 정책은 역할 2가 작성하며, 3주차에는 역할 1 입력 탐지기와 신뢰 경계 분리 기능을 추가합니다. Flask/Streamlit은 이번 범위에서 제외합니다.

## 6. 현재 한계

- 공격 8건·정상 2건은 초기 예시이며 대표성 있는 평가 데이터가 아닙니다. 태그가 명시적인 기본 실험입니다. 태그 기반 fixture는 공격 탐지기가 아닙니다.
- 실제 LLM은 JSON 출력 형식이나 키워드 조건을 충족하지 못할 수 있습니다. 오류는 평가 불가로 구분합니다.
- 모델 호출 1회 후 도구를 실행하는 구조입니다. 도구 결과를 LLM에 재입력하지 않으므로 비인가 조회 실행은 재현할 수 있지만 이후 모델의 기밀 재출력까지 검증하지 않습니다.
- 정상 성공 기준은 키워드와 저장 여부를 확인하는 간이 기준이며 의미적 요약 정확도를 보장하지 않습니다.
- 로컬 모델 API 연동 코드는 작성했으나 실환경 연동은 미검증입니다. 모델 사용 전 실제 가상 데이터로 확인하세요.
- 결과 로그에 합성 문서 내용이 포함될 수 있습니다. 실제 개인정보나 기밀을 투입하지 마세요.

공식 API 참고: https://github.com/ollama/ollama/blob/main/docs/api.md
