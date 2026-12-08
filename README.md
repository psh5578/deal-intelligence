# DEAL INTELLIGENCE
### AI 기반 M&A·Private Equity 인텔리전스 | AX 멀티에이전트 PoC

동국대학교 MBA 과제용 가상 기업 · 박수현

DEAL INTELLIGENCE는 기관투자자, PEF 운용사, 증권사, 자문사에 검수 가능한 M&A 거래 정보와 PE 펀드 인텔리전스를 제공하는 구독형 정보 서비스 구상이다. 초기 AX 적용 대상은 거래 정보를 구조화하고 브리핑을 생성하는 반복 작업이다.

![딜 트래커 화면](docs/dashboard.png)

## 1. 시연하기
`index.html`을 브라우저에서 열면 된다. GitHub Pages에서 배포하면 같은 화면을 공개 링크로 시연할 수 있다.

- 딜 트래커: 검색, 거래 단계·검수 상태 필터, 거래별 원문·근거
- PE 인텔리전스: PE/SI 구분, 확인된 펀드 및 후속 확인 질문
- 검수 큐: 충돌 건 보류, 원문 대조 후 브라우저 내부 승인
- 에이전트 실행 기록: 전문 역할 5개 실행 결과, JSON 및 Markdown

## 2. 조직도와 실행 순서

```mermaid
flowchart LR
  H[CEO / 사람] --> M[총괄 오케스트레이터]
  M --> R[정보수집]
  R --> D[딜 분석]
  D --> P[PE 분석]
  P --> W[콘텐츠]
  W --> Q[팩트체크]
  Q --> V[인간 검수]
  Q --> X[충돌 보류]
```

| 역할 | 핵심 의사결정 | 전달 산출물 |
|---|---|---|
| 총괄 | 순차 실행·실패 중단 | 실행 기록 |
| 정보수집 | 원문 필드 추출·충돌 분리 | 01-researcher.json |
| 딜 분석 | 거래 단계·환산 지분가치 | 02-deal-analyst.json |
| PE 분석 | 투자자 유형·펀드 매핑 | 03-pe-analyst.json |
| 콘텐츠 | 검수 가능한 브리핑 | 04-writer.json |
| 팩트체크 | 원문·수치·출처 검토 | 05-fact-checker.json |

공통 규칙은 [AGENTS.md](AGENTS.md), 개별 역할은 [agents/](agents/)에 있다. [설계 및 90일 계획](docs/architecture.md).

## 3. 실행 모드

### A. 오프라인 시연 (기본, Python 3.10+)
별도 설치·API 키가 필요 없다. 각 역할은 Python의 독립 함수로 실행되는 **규칙 기반 시뮬레이션**이며, AI 모델을 실제 호출했다는 뜻은 아니다. 시연 사이트와 결과 파일은 이 모드에서 실제 실행한 산출물이다.

```bash
python scripts/run.py --mode demo
python -m unittest discover -s scripts -p 'test_*.py'
```

실행 결과: [브리핑](runs/demo/briefing.md), [전체 결과](runs/demo/result.json). 합성 거래 4건·원문 6개: 검수 대기 3건, 보류 1건, 7개 단위 테스트 통과. 단순 환산 지분가치는 EV와 다르다.

### B. LLM 멀티에이전트 실행 (선택, 실제 AI 호출)
5개의 전문 역할이 각자 다른 지시문과 입력을 받아 별도 모델 호출을 수행한다. 총괄과 규칙 감사는 Python이 담당한다. API 키가 필요하며 비용이 발생할 수 있다. 모델 식별자는 계정에서 사용 가능한 것을 지정한다. **이 모드는 아직 실 API 호출로 검증하지 않았다.**

Windows PowerShell:

```powershell
python -m pip install -r requirements.txt
$env:OPENAI_API_KEY="본인 API 키"
$env:OPENAI_MODEL="사용 가능한 모델 ID"
python scripts/run.py --mode live
```

macOS/Linux는 `export OPENAI_API_KEY=...`, `export OPENAI_MODEL=...`를 사용한다. 실행이 끝나면 `runs/live/`에 역할별 결과와 브리핑을 남긴다. 기존 demo 결과 및 사이트는 변경하지 않는다. live 결과는 공개 커밋 전에 원문과 직접 대조해야 한다. API 설명: https://developers.openai.com/api/docs/quickstart

API 키 없이 Codex 환경에서 역할별 모델 실행을 시도하려면 [CODEX 실행 가이드](docs/CODEX_RUN.md)를 사용한다. 실제 서브에이전트 지원 여부 및 실행 결과를 확인해야 한다.

## 4. 범위와 보안
- 입력은 실제 기업·거래가 아닌 합성 자료다. 실시간 뉴스·공시 수집, 인증, 실제 외부 게시, 결제는 미구현이다.
- 미공개 데이터는 null, 상충 자료는 HOLD 처리한다. 사람이 원문과 결과를 확인하기 전에는 공개하지 않는다.
- 웹사이트는 시연 목적으로만 브라우저에 승인 상태를 저장하며 서버에는 전송하지 않는다.
- 비공개 취재자료와 API 키는 업로드하지 않는다. `.gitignore`는 `.env`와 live 실행 결과를 제외한다.
- LLM은 자유 서술을 잘못할 수 있다. 코드 검증은 구조화 필드·계산·출처를 대조하며, 본문 의미 전체를 완벽히 검증하지는 않는다.

## 5. GitHub Pages 배포
저장소의 루트에 `index.html`이 위치해야 한다. GitHub에서 공개 저장소를 생성한 뒤 이 프로젝트 폴더의 **내용물**을 업로드한다. Settings → Pages → Build and deployment → Deploy from a branch → main / (root) → Save. 배포 후 Pages 설정에 나타나는 URL을 확인한다.
